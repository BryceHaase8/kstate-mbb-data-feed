"""Current impact only. Validate on dated rotations and stage separate candidate."""
import json,sys
from pathlib import Path
import numpy as np
import pandas as pd
from impact_player import verified,design
from impact_rapm import center
from impact_stage import current_scores,SCALE,stage,load


def stabilize(raw,m,prior,k=120,power=1):
    # Information-weighted blend. Qualified historical signal discounted for role change.
    if not np.isfinite(raw).all() or np.any(m<0) or not np.isfinite(prior).all():
        raise ValueError('Invalid impact inputs')
    w = (m/k)**power
    w = w/(1+w)
    return center(raw*w+.25*prior*(1-w),m)


def pooled(raw,m,k=120,power=2):
    # Cross-player prior conditional on exposure. Leave self out of the group average.
    label = np.searchsorted([25,50,100,150,200,300],m,side='right')
    counts = np.bincount(label)[label]-1
    prior = np.array([(np.bincount(label,weights=x)[label]-x)/np.maximum(1,counts) for x in raw])
    odds = (m/k)**power
    return center((raw*odds+prior)/(1+odds),m)


def smooth(raw,m,k=100,band=0):
    # Exponential kernel in minutes, evaluated by two running sums.
    order = np.argsort(m)
    vals = np.vstack([raw,np.ones(len(m))])[:,order]
    distance = np.exp(-np.diff(m[order])/40)
    accum = np.zeros_like(vals)
    for seq in [range(1,len(m)),range(len(m)-2,-1,-1)]:
        prev = np.zeros(3)
        for j in seq:
            other = j-seq.step
            prev = (prev+vals[:,other])*distance[min(j,other)]
            accum[:,j] += prev
    peer = (accum[:2]/np.maximum(accum[2],1))[:,np.argsort(order)]
    odds = (m/k)**2
    diff = raw-peer
    excess = np.sign(diff)*np.maximum(np.abs(diff)-band,0)
    return center(raw-excess/(1+odds),m)


def historical(root):
    return pd.Series({str(i):v for i,v,q in json.loads((root/'prior.json').read_text())['players'] if q})


def audit(root,inputs):
    data = verified(root)
    prior = historical(root)
    groups = {}
    for day,lo,hi in [(7,'2026-12-09','2026-12-13'),(13,'2026-12-14','2026-12-22')]:
        table = inputs[day][0]
        m = table.minutes.values
        old = prior.reindex(table.index).fillna(0).values
        test = data[data.date.between(lo,hi)]
        a,b,y,w = design(test,table.index)
        raw = table[['contextO','contextD']].values.T*SCALE
        models = {'raw':raw,'site':table[['siteO','siteD']].values.T}
        for k in [60,120,200]:
            for power in [1,2]:
                models[f's{k}p{power}'] = stabilize(raw,m,old,k,power)
        models['neutral'] = stabilize(raw,m,old*0,120,2)
        for k in [60,120,180]:
            models['pool'+str(k)] = pooled(raw,m,k)
        for k in [60,100,140]:
            models['smooth'+str(k)] = smooth(raw,m,k)
        for k in [80,120]:
            for band in [1,2]:
                models[f'tail{k}_{band}'] = smooth(raw,m,k,band)
        base = a@raw[0]-b@raw[1]
        d = dict(null=w*y*y)
        for name,z in models.items():
            pred = a@z[0]-b@z[1]
            d[name] = w*(2*y*pred-pred**2)
            for label,mask in [('low',m<100),('mid',(m>=100)&(m<200)),('high',m>=200)]:
                diff = (z-raw)*mask
                p = base+a@diff[0]-b@diff[1]
                d[name+label] = w*((y-base)**2-(y-p)**2)
        groups[day] = pd.DataFrame(d).groupby(test.gameId.values).sum()
    t = pd.concat(groups.values())
    assert t.index.is_unique
    ix = np.random.default_rng(42).integers(len(t),size=(3000,len(t)))
    for name in models:
        boot = 100*(t[name]-t.raw).values[ix].sum(1)/t.null.values[ix].sum(1)
        print(name,np.round([*[100*x[name].sum()/x.null.sum() for x in [*groups.values(),t]],
              *[100*t[name+k].sum()/t.null.sum() for k in ['low','mid','high']],
              *np.quantile(boot,[.025,.975])],5))


def role_change(h,field='clean'):
    # Same gate for all counterfactuals, so only the evidence path changes.
    weight = h.provisional.astype(float)*((18-h.mpg)/8).clip(0,1)
    eligible = (h.old.fillna(0)>0)&(h.clean<h.val)
    return (weight*eligible*(h[field]-h.val)).values*SCALE/2


def release(root,archive,syn):
    logs = load(root/'public/portal_game_logs_2027')
    data = verified(root)
    meta = json.loads((root/'public/portal_game_logs_2027/manifest.json').read_text())
    through = logs.date.max()
    lag = (pd.Timestamp(through)-pd.Timestamp(syn)).days
    if (through!=meta['latestGameDate'] or logs.id.nunique()!=meta['playersWithGames']
            or data.date.max()!=through or not 0<=lag<=3):
        raise ValueError('Freshness or coverage failure')
    for key in ['off','def']:
        reports = json.loads((root/f'{key}00.json').read_text())
        if len({r[0] for r in reports}&set(logs.id))<.85*logs.id.nunique():
            raise ValueError('Incomplete Synergy')
    x = current_scores(root,data,logs,load(archive))
    raw = x[['off','defense']].values.T
    h = pd.read_json(root/'history00.json',dtype={'id':str}).set_index('id').loc[x.index]
    baseline = pd.read_json(root/'v300.json',dtype={'id':str}).set_index('id')
    if not h.minutes.eq(x.minutes).all() or not np.allclose(h.val,baseline.loc[x.index,'val']):
        raise ValueError('Stale historical evidence')
    prev = smooth(raw,x.minutes.values,120,1)
    z = smooth(center(raw+role_change(h),x.minutes.values),x.minutes.values,120,1)
    for mask in [h.mpg<18,(h.mpg<18)&(h.pos=='C'),role_change(h)!=0]:
        print('group',mask.sum(),[(v.sum(0)[mask]>=3).sum().item() for v in [prev,z]])
    if not np.isfinite(z).all() or not np.allclose(z@x.minutes.values,0,atol=1e-6):
        raise ValueError('Invalid scale')
    info = json.loads((root/'f00.json').read_text())['players']
    rows = {}
    for i,(o,d) in zip(x.index,z.T):
        t = info[i]['latest']
        if t['team']!=x.team[i] or t['season']!=2027:
            raise ValueError('Team mismatch')
        a,b = round(float(o),2),round(float(d),2)
        rows[i+':'+str(t['teamId'])] = [a,b,round(a+b,2)]
    doc = dict(schema=1,model='current-v4-rc2',season=2027,status='research-only',
               through=through,synergySnapshot=syn,components=['offense','defense','total'],players=rows)
    stage(root/'impact-current-rc2.json',doc)
    x['previous'] = prev.sum(0)
    x[['off','defense','total']] = list(rows.values())
    x['name'] = [info[i]['latest']['name'] for i in x.index]
    x['v3'] = pd.read_json(root/'v300.json',dtype={'id':str}).set_index('id').val
    print(x[x.team=='Kansas State Wildcats'].sort_values('total',ascending=False).drop(columns='team').round(2).to_string(index=False))
    for g in [x,x[x.minutes<100],x[x.minutes>=200]]:
        print(len(g),'extremes',[(g[k].abs()>=5).sum().item() for k in ['previous','total']],
              'percentiles',g.total.quantile([0,.1,.5,.9,.99,1]).round(2).tolist())
        for k in ['off','defense']:
            print(k,g[k].min(),g[k].max())
    for k in ['off','defense','total']:
        for i in [x[k].idxmin(),x[k].idxmax()]:
            print(k,x.loc[i,['name','minutes','off','defense','total','previous','v3']].tolist())


if __name__=='__main__':
    if sys.argv[1]=='audit':
        from impact_teams import snapshots
        root,archive = map(Path,sys.argv[2:])
        audit(root,snapshots(root,archive))
    else:
        release(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
