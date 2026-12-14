"""Paired sensitivity checks, using the original Bayesian review inputs."""
import json
from pathlib import Path
import sys
import numpy as np
from scipy.stats import rankdata
from bayes_review import panel, tune, prior, update, correlation, SKILLS


def bootstrap(test,current,pred,teams):
    # Resample whole teams with replacement. Recompute tied ranks within each draw.
    ok=test[:,1]>0
    y,n=test[ok].T
    a=np.array([y/n,current[ok],pred[ok]])
    groups=[np.flatnonzero(teams[ok]==t) for t in np.unique(teams[ok])]
    rng=np.random.default_rng(1214)
    draws=[]
    for _ in range(2000):
        idx=np.concatenate([groups[i] for i in rng.integers(len(groups),size=len(groups))])
        r=np.corrcoef(rankdata(a[:,idx],axis=1))
        draws.append(r[0,2]-r[0,1])
    assert np.isfinite(draws).all()
    return np.quantile(draws,[.025,.975])


def later(root,old,inputs):
    roster=json.loads((old/'data/roster_2027_advanced.json').read_text())
    ids={(k.split(':')[0],roster['teams'][k.split(':')[1]]):i for i,k in enumerate(inputs)}
    b=np.zeros((len(inputs),20,2))
    seen=set()
    games=set()
    for f in (root/'public/portal_game_logs_2027').glob('games_*.json'):
        for pid,rows in json.loads(f.read_text())['players'].items():
            for r in rows:
                if r[2]!='2026-12-13' or not r[9] or (pid,r[3]) not in ids:
                    continue
                i=ids[pid,r[3]]
                assert (i,r[1]) not in seen
                seen.add((i,r[1]))
                games.add(r[1])
                m,ast,to=r[9],r[12],r[15]
                b[i,0]+=[r[19],r[20]]
                b[i,1]+=[r[19],m]
                b[i,7]+=[ast,m]
                b[i,10]+=[-to,r[18]+.44*r[22]+ast+to]
                for j,col in enumerate([14,13,23,24],16):
                    b[i,j]+=[r[col],m]
    print('Dec13 games, rows',len(games),len(seen))
    return b


def run(folder,old,new,latest):
    a,g,group,role,inputs,_=panel(folder,old,new)
    teams=np.array([k.split(':')[1] for k in inputs])
    b=later(latest,old,inputs)
    for j,name in enumerate(SKILLS):
        x,z,test=a[:,:,j].transpose(1,0,2)
        h,k=tune(x,z,role)
        train=x+z
        if j==9:
            train=np.array([p['decision'] for p in inputs.values()],float)
        if 12<=j<16:
            train=np.array([p['series'][j-12][3] or [0,0] for p in inputs.values()],float)
        pred=update(train,prior(train,role,h),k)
        current=g[:,j]
        blend=.8*rankdata(current)+.2*rankdata(pred)
        # Compare an illustrative partial adjustment on the full DI reference.
        gap=correlation(test,pred)-correlation(test,current)
        bounds=bootstrap(test,current,pred,teams)
        print(name,*np.round([gap,*bounds,correlation(test,blend)-correlation(test,current)],4),flush=True)
        if b[:,j,1].sum():
            print('later',name,sum(b[:,j,1]>0),*(round(correlation(b[:,j],v),3)
                  for v in [current,pred,blend]))


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
