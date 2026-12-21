"""Stock Watch V5.5. Frozen from stock-valuation-pilot 40319ba. Runner temp only."""
import json
import sys
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor


def load(path):return json.loads(path.read_text())

def games(folder,lo,hi):
    rows=defaultdict(list)
    teams=defaultdict(dict)
    files=sorted(folder.glob('games_*.json'))
    assert len(files)==128
    for file in files:
        for i,rs in load(file)['players'].items():
            for r in rs:
                if lo<r[2]<=hi:
                    teams[r[3]][r[1]]=(r[4],r[6]-r[7])
                    if r[9]>0:rows[i,r[3]].append(r)
    return rows,teams

def box(rows,n):
    if not rows:return dict(mpg=0,production=0)
    a=np.array([r[8:25] for r in rows],float).sum(0)
    start,m,pts,reb,ast,stl,blk,to,pf,fg,fga,three,att,ft,fta,orb,drb=a
    # Hollinger Game Score per TEAM game. Includes zeros for missed games.
    gs=pts+.4*fg-.7*fga-.4*(fta-ft)+.7*orb+.3*drb+stl+.7*ast+.7*blk-.4*pf-to
    features=dict(zip('start min pts reb ast stl blk to pf fg fga three att ft fta orb drb'.split(),a/n))
    features.update(mpg=m/n,production=gs/n,gp=len(rows),ts=(pts+11)/(2*(fga+.44*fta+10)),
                    per40=40*gs/(m+80),availability=len(rows)/n)
    return features

def context(teams):
    rating=Counter()
    for _ in range(12):
        rating=Counter({t:sum(np.clip(m,-25,25)+rating[o] for o,m in q.values())/(len(q)+4) for t,q in teams.items()})
    return {t:dict(strength=rating[t],schedule=np.mean([rating[o] for o,_ in q.values()])) for t,q in teams.items()}

def features(folder,year,end):
    rs,ts=games(folder,f'{year-1}-10-01',end)
    ctx=context(ts)
    count=Counter(i for i,t in rs)
    # Paired teams only. Remove the direct series from opponent scoring splits.
    scores={(r[3],r[1]):(r[6],r[7]) for rows in rs.values() for r in rows}
    games_by_team={t:{g:o for g,(o,m) in q.items() if g in ts.get(o,{})} for t,q in ts.items()}
    avg=np.mean([scores[t,g][0] for t,q in games_by_team.items() for g in q if (t,g) in scores])
    match={}
    for t,q in games_by_team.items():
        for o in set(q.values()):
            vals=[scores[o,g] for g,s in games_by_team[o].items() if s!=t and (o,g) in scores]
            match[t,o]=sum((np.array(v)-avg for v in vals),np.zeros(2))/(len(vals)+5)
    data=[]
    for (i,t),rows in rs.items():
        if count[i]!=1:continue
        b=box(rows,len(ts[t]))
        mins=sum(r[9] for r in rows)
        opp=sum((r[9]*match.get((t,r[4]),np.zeros(2)) for r in rows),np.zeros(2))/mins
        hard=[r for r in rows if (t,r[4]) in match and np.subtract(*match[t,r[4]])>=5]
        h=box(hard,1)
        d=dict(id=i,team=t,minutes=mins,**b,**ctx[t],oppO=opp[0],oppD=-opp[1],
               hardShare=h['mpg']/mins,hardLift=(h['production']-b['production']/b['mpg']*h['mpg'])*40/(160+h['mpg']))
        for k in 'att ast to orb drb stl blk fta fga three'.split():
            d[k+'40']=40*b[k]/b['mpg']
        data.append(d)
    return pd.DataFrame(data).set_index('id'),ctx

def fit(a,b,cols,y):
    model=HistGradientBoostingRegressor(max_iter=120,max_leaf_nodes=9,min_samples_leaf=25,
        l2_regularization=5,random_state=7,early_stopping=False)
    return model.fit(a[cols],a[y]).predict(b[cols])

def balance(df,raw):
    # One pool per playing-time band. Freeze all non-updated prices.
    delta=pd.Series(0.,index=df.index)
    w=df.minutes/(df.minutes+200)
    for _,g in df[df.active].groupby('band'):
        ix=g.index
        lo,hi=-np.log(2),np.log(2)
        for _ in range(45):
            mid=(lo+hi)/2
            shift=w[ix]*(np.clip(raw[ix]-g.stock,-np.log(2),np.log(2))-mid)/2
            if np.exp(g.stock+shift).sum()>np.exp(g.stock).sum():lo=mid
            else:hi=mid
        assert np.isclose(np.exp(g.stock+shift).sum(),np.exp(g.stock).sum(),rtol=1e-10)
        delta.loc[ix]=shift
    return df.stock+delta

def prepare(past, v):
    base = list(box([[0]*25],1)) + ['strength','schedule']
    cols = base + ['prior_'+k for k in base]
    ref = features(past,2026,'2025-12-12')[0]
    ref = ref[ref.index.isin(v)].join(features(past,2025,'2025-05-01')[0].add_prefix('prior_'))
    ref['target'] = np.log(ref.index.map(v).astype(float))
    return ref, features(past,2026,'2026-05-01')[0].add_prefix('prior_'), cols

def bounded(x):
    """Project active adjustments to whole dollars with a zero sum in each band."""
    result = x.stock.copy()
    for _,g in x[x.active].groupby('band'):
        base = np.rint(np.exp(g.stock)).astype('int64')
        cap = np.minimum(base//10,100000)
        diff = np.exp(g.balanced)-base
        lo,hi = -1.,1.
        for _ in range(60):
            mid = (lo+hi)/2
            delta = (diff-mid*base).clip(-cap,cap)
            if delta.sum()>0:lo=mid
            else:hi=mid
        whole = np.floor(delta).astype('int64')
        remainder = -int(whole.sum())
        candidates = (delta-whole)[whole<cap].sort_index().nlargest(remainder)
        whole.loc[candidates.index] += 1
        assert whole.sum()==0 and (whole.abs()<=cap).all()
        result.loc[g.index] = np.log(base+whole)
    return result

def predict(d, v, ref, prior, cols):
    folder = d/'logs'
    day = load(folder/'manifest.json')['latestGameDate']
    data = load(d/MODEL)
    published = data['factualGeneratedAt'][:10]
    assert day <= published
    x = features(folder,2027,day)[0]
    p = data['byESPNId']
    x = x.loc[[i for i in x.index if i in v and p.get(i,{}).get('preseason')==v[i] and p[i].get('value')]].join(prior)
    x['stock'] = np.log([p[i]['value'] for i in x.index])
    x['opening'] = np.log(x.index.map(v).astype(float))
    x['active'] = [p[i]['status']=='UPDATED' for i in x.index]
    x['band'] = np.select([x.mpg<10,x.mpg<20],['limited','bench'],default='regular')
    raw = pd.Series(index=x.index,dtype=float)
    # Stable folds keep unrelated roster changes from reshuffling player fits.
    for fold in range(5):
        held = x[x.index.astype(int)%5 == fold]
        tr = ref[ref.index.astype(int)%5 != fold]
        assert held.index.intersection(tr.index).empty
        if len(held):raw.loc[held.index] = fit(tr,held,cols,'target')
    x['bounded'] = bounded(x.assign(balanced=balance(x,raw)))
    assert x.index.is_unique
    return x

def panel(d, prior, methods, base):
    folder=d/'logs'
    rs,ts=games(folder,'2026-10-01',load(folder/'manifest.json')['latestGameDate'])
    price=load(d/MODEL)['byESPNId']
    count=Counter(i for i,t in rs)
    out=[]
    for (i,t),rows in rs.items():
        p=price.get(i,{})
        if count[i]!=1 or not p.get('value'):continue
        rows=sorted(rows,key=lambda r:(r[2],r[1]))
        minutes=sum(r[9] for r in rows)
        mpg=minutes/len(ts[t])
        anchor=p.get('anchorType')
        active=p['status']=='UPDATED'
        group='other'
        if anchor=='FRESHMAN_HS' and methods.get(i)=='UNRANKED_SCHOOL_PRIOR_2026':
            group='unranked'
        elif anchor=='SITE_UNMODELED_PROVISIONAL_50000' and i not in prior.index:
            group='provisional'
        elif (anchor in ('LEGACY_MODEL_PRESEASON_PRESERVED','V4_OR_ARCHIVED_ESPN')
              and i in prior.index and prior.at[i,'prior_mpg']<=10
              and mpg-prior.at[i,'prior_mpg']>=8):
            group='jump'
        stock=p['value']
        start=round(np.exp(base.at[i,'bounded'])) if i in base.index else stock
        target=p.get('currentOnly') or 0
        eligible=(active and group!='other' and target>0 and len(rows)>=6
                  and minutes>=100 and mpg>=12 and sum(r[9]>=12 for r in rows[-5:])>=3)
        fast=start
        if eligible:
            weight=minutes/(minutes+160)
            fast=round(start*np.exp(weight*np.clip(np.log(target/start),-np.log(2),np.log(2))))
        # For uncertain non-freshman groups require a sustained larger role for upside.
        role=min(mpg,np.mean([r[9] for r in rows[-5:]]))
        select=fast if group=='unranked' else round(start+max(0,fast-start)*np.clip((role-15)/10,0,1))
        out.append(dict(select=select,id=i,team=t,stock=stock,base=start,fast=fast,
                        full=target if eligible else start,group=group,active=active,
                        eligible=eligible,events=frozenset(r[1] for r in rows)))
    return pd.DataFrame(out).set_index('id')

def check(ok,msg):
    if not ok:raise ValueError(msg)

def adjust(x,prev):
    protected=~x.active | (x.group=='provisional')
    result=x['select'].where(~protected,x.stock).copy()
    locked=[]
    if prev is not None:
        locked=[i for i in x.index.intersection(prev.index) if not protected[i]
                and prev.at[i,'active'] and x.at[i,'events']==prev.at[i,'events']
                and x.at[i,'team']==prev.at[i,'team'] and x.at[i,'stock']==prev.at[i,'stock']
                and x.at[i,'group']==prev.at[i,'group']]
        result.loc[locked]=prev.loc[locked,'candidate']
    delta=result-x.stock
    excess=int(delta.sum())
    if excess:
        direction=1 if excess>0 else -1
        room=(delta*direction).drop(index=locked).clip(lower=0)
        room=room[room>0].sort_index()
        total=int(room.sum())
        check(total>=abs(excess),'Defer snapshot: insufficient unlocked dollars')
        # Exact integer apportionment. Reduce only the larger side of the pool.
        parts=[divmod(int(v)*abs(excess),total) for v in room]
        trim=pd.Series([q for q,r in parts],index=room.index,dtype='int64')
        order=sorted(range(len(parts)),key=lambda j:-parts[j][1])
        trim.iloc[order[:abs(excess)-int(trim.sum())]]+=1
        result.loc[room.index]-=direction*trim
    check(result.sum()==x.stock.sum() and result.between(5000,20000000).all(),'Invalid pool')
    check(result[protected].equals(x.stock[protected]),'Protected valuation changed')
    check(result.between(np.minimum(x.stock,x['select']),np.maximum(x.stock,x['select'])).drop(index=locked).all(),'Direction')
    return result

MODEL='nil_estimation_model_2027.json'
BASE='nil-v4-relative-v3-adaptive-guard-d1-verified-v1-2026-12-06'
RELEASE=BASE+'-calibrated-v55'
ALLOWED={'FRESHMAN_HS','V4_OR_ARCHIVED_ESPN','LEGACY_MODEL_PRESEASON_PRESERVED'}


def evidence(i,r):
    # Equality token only. The raw input and per-game state stay in runner temp.
    payload=[i,r.team,r.group,int(r.stock),sorted(r.events)]
    return sha256(json.dumps(payload,separators=(',',':')).encode()).hexdigest()[:24]


def overlay(x,model,old):
    rows=model['byESPNId']
    prior=old['byESPNId']
    locked=[]
    for i,r in x[x.active].iterrows():
        raw=rows[i]
        check(raw['value']==r.stock and raw['status']=='UPDATED','Source mismatch')
        if r.group=='provisional':continue
        if raw['anchorType'] not in ALLOWED:
            check(r['select']==r.stock,'Protected source price')
            continue
        token=evidence(i,r)
        raw['v55Evidence']=token
        previous=prior.get(i,{})
        if (old['release']==RELEASE and previous.get('status')=='UPDATED'
                and previous.get('v55Evidence')==token):
            locked.append(i)
    prev=x.loc[locked].copy()
    prev['candidate']=[prior[i]['value'] for i in locked]
    values=adjust(x,prev)
    check(values.between(20000,20000000).all(),'Outside publisher bounds')
    for i,val in values[values!=x.stock].items():
        row=rows[i]
        check(row['anchorType'] in ALLOWED and row['status']=='UPDATED'
              and x.at[i,'group']!='provisional','Protected price')
        row.update(value=int(val),calibration='V5.5')
    model['release']=RELEASE
    print('V5.5 covered, locked, adjusted, net dollars',len(x),len(locked),
          sum(values!=x.stock),int((values-x.stock).sum()))
    return values


def run(d,public,past):
    check(__debug__,'Assertions required')
    path=d/MODEL
    audit_path=d/(MODEL+'.manifest.json')
    model,old,audit=load(path),load(public/MODEL),load(audit_path)
    stock=public/'stock_watch'
    history=load(stock/'manifest_2027.json')
    day=model['generatedAt'][:10]
    check(model['release']==audit['release']==BASE and old['release'] in (BASE,RELEASE,BASE+'-calibrated-v60'),'Release mismatch')
    check(day==audit['asOf'] and day>=history['latestDate']==old['generatedAt'][:10],'Invalid dates')
    if old['release'].endswith('-calibrated-v60'):
        check(day>history['latestDate'],'Rollback needs new UTC date')
    if old['release']==BASE and day==history['latestDate']:
        print('V5.5 armed for next new UTC snapshot. Keeping existing release today.')
        return
    logs=load(d/'logs/manifest.json')
    check(logs['season']==2027 and logs['shards']==128 and logs['latestGameDate']<=day,'Wrong logs')
    v=load(stock/'v4_preseason_2027_candidate.json')['byESPNId']
    check(len(v)==3052,'V4 coverage changed')
    methods=load(stock/'freshman_preseason_2027_candidate.json')['methodByESPNId']
    args=prepare(past,v)
    x=panel(d,args[1],methods,predict(d,v,*args))
    check(x.index.is_unique and len(x)>=max(1000,.95*logs['playersWithGames']),'Panel loss')
    overlay(x,model,old)
    audit['release']=RELEASE
    audit['sha256']['upstreamFeed']=sha256(path.read_bytes()).hexdigest()
    encoded=json.dumps(model,separators=(',',':'),allow_nan=False).encode()
    check(len(encoded)<5000000,'Netlify proxy size')
    audit['sha256']['candidateFeed']=sha256(encoded).hexdigest()
    path.write_bytes(encoded)
    audit_path.write_text(json.dumps(audit,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':run(*map(Path,sys.argv[1:]))
