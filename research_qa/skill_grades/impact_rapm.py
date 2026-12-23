"""Offline rotation RAPM and scale diagnostics. No writes."""
from impact_roles import extension, rates, load, panel, verified, design, Ridge
from impact_defense import signals, regular
from scipy import sparse
import sys,json
import numpy as np
import pandas as pd
from pathlib import Path


def posterior(x,y,w,prior,penalty):
    # Gaussian MAP with observation precision proportional to possessions.
    model = Ridge(alpha=penalty,fit_intercept=False,solver='lsqr',tol=1e-7)
    return prior + model.fit(x,y-x@prior,sample_weight=w).coef_


def center(x,m):
    return x-np.average(x,axis=1,weights=m)[:,None]


def interior(train,ids):
    # Conditional rates use their own exposure, skipping zero denominators.
    located = train.rimA+train.paintA+train.midA+train.threeA
    pairs = dict(access=(train.rimA,located),finish=(train.rimM,train.rimA),
                 foul=(train.fta,train.poss),second=(train.oreb,train.poss))
    result = {}
    for name,(num,den) in pairs.items():
        g = train.assign(pts=num,poss=den.astype(float))
        g = g[g.poss>0]
        a,b,y,w = design(g,ids)
        x = sparse.hstack([a,-b],format='csr')
        result[name] = posterior(x,y,w,np.zeros(x.shape[1]),500)[len(ids):]
    return pd.DataFrame(result,index=ids)


def run(root,archive):
    zones = pd.read_json(root/'zones.jsonl',lines=True,dtype={'gameId':str,'teamId':str})
    data = verified(root)
    for x in (zones,data):
        x['key'] = (x.o.str.join(',')+'|'+x.d.str.join(','))
    data = data.merge(zones.drop(columns=['o','d','pts','poss','chances']),
                      on=['gameId','teamId','key'],how='left',validate='1:1')
    assert data.rimA.notna().all() and (data.rimM<=data.rimA).all()
    print('located',1-(data.fga-data.threeA-data.rimA-data.paintA-data.midA).sum()/data.fga.sum())
    past = load(archive)
    prior = past[past.season==2026]
    hist = rates(prior)
    hist['minutes'] = np.log1p(prior.groupby('id').minutes.sum())
    previous = extension(root,None,prior,hist,False)
    slopes = {}
    def add(day,box,train,ids,f,scores):
        snap = min(day,21)
        previous(snap,box,train,ids,f,scores)
        a,b,y,w = design(train,ids)
        x = sparse.hstack([a,-b],format='csr')
        base = scores['context']
        split = scores["split"]
        scores.clear()
        scores["split"] = split
        scores["context"] = base
        for k in [2000,8000,32000]:
            scores['map'+str(k)] = posterior(x,y,w,base.ravel(),k).reshape(2,-1)
        m = box.groupby('id').minutes.sum().reindex(ids)
        rim = interior(train,ids)
        sig = signals(root,snap,ids,m)
        rim['screen'] = sig['actions'].screen_ppc
        rim['variety'] = sig['usage'][['guard','wing','big']].min(axis=1)
        rim['boards'] = f.dreb
        for key in list(rim)+['paint']:
            z = regular(rim if key=='paint' else rim[[key]])
            d = posterior(-(b@z),y-x@base.ravel(),w,np.zeros(z.shape[1]),20000*z.shape[1])
            scores[key] = base + np.stack([np.zeros(len(ids)),.25*z@d])
        scores['both'] = posterior(x,y,w,scores['paint'].ravel(),8000).reshape(2,-1)
        if day==7:
            test = data[data.date.between('2026-12-09','2026-12-13')]
            A,B,Y,W = design(test,ids)
            for key in ['context','map8000','both']:
                pred = A@scores[key][0]-B@scores[key][1]
                slopes[key] = (W*Y)@pred/((W*pred)@pred)
            print('slopes',slopes)
        elif day==13:
            for key,slope in slopes.items():
                scores[key+'_scaled'] = scores[key]*slope
        else:
            info = json.loads((root/'current.json').read_text())['players']
            z = center(base,m.values)*slopes['context']
            p = pd.DataFrame(dict(minutes=m,off=z[0],defense=z[1],total=z.sum(axis=0)))
            p['name'] = [info.get(i,{}).get('latest',{}).get('name') for i in ids]
            p['team'] = box.groupby('id').team.last()
            pool = p[p.minutes>=200].sort_values('total',ascending=False)
            print('pool',len(pool),pool.total.quantile([.1,.25,.5,.75,.9,.95,.99]).round(2).to_dict())
            print(pool.head(5).round(2).to_string(index=False))
            print(pool[pool.team.str.startswith('Kansas State')].head(5).round(2).to_string(index=False))
    out = [panel(root,d,data,add) for d in [7,13]]
    t = pd.concat([v[0] for v in out])
    p = out[1][1]
    c = p[(p.position=='C')&(p.oexp>=10)&(p.dexp>=10)&p.total.notna()]
    ix = np.random.default_rng(42).integers(len(t),size=(3000,len(t)))
    for k in 'context map2000 map8000 map32000 access finish foul second screen variety boards paint both'.split():
        diff = t[k+'_net']-t.context_net
        boot = 100*diff.values[ix].sum(1)/t.null.values[ix].sum(1)
        print(k,np.round([*[100*g[k+'_net'].sum()/g.null.sum() for g in [out[0][0],out[1][0],t]],
              c[k+'d'].corr(c.dobs),*np.quantile(boot,[.025,.975])],5))
    g = out[1][0]
    for k in slopes:
        print('scaled',k,100*g[k+'_scaled_net'].sum()/g.null.sum())
    panel(root,22,data,add)


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
