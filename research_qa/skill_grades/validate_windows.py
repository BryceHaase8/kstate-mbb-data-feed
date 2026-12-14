"""Aggregate-only research replay. Run with the December 12 verified archive."""
import importlib
import json
from pathlib import Path
import sys
import numpy as np
from bayes_review import tune, prior, update, correlation


def counts(data, j, lo, hi):
    keys, _, _, events, _ = data
    a = events[(events[:,0]>lo)&(events[:,0]<=hi)]
    def count(ids):
        return np.bincount(ids,minlength=len(keys))
    n = count(a[:,2:7].ravel())
    if j>=2:
        y = count(a[a[:,-2]==1,-1])
    elif j==0:
        y = count(a[(a[:,-2]*a[:,-1])==0,2:7].ravel())
    else:
        y = count(a[a[:,-2]==1,2:7].ravel())
    assert np.all(y<=n)
    return np.column_stack([y,n])


def run(root):
    roster=json.loads((root/'data/roster_2027_advanced.json').read_text())
    pos={str(i)+':'+str(t):p[-1:] or '?' for i,_,t,p,*rest in roster['players']}
    for j,name in enumerate(['rim_defense','disruption','offensive_rebounding','defensive_rebounding']):
        model=importlib.import_module(name+'_v01')
        data=model.load(root)
        fit=model.fit(data)
        role=np.array([pos[key] for key in data[0]])
        h,k=tune(counts(data,j,0,20261120),counts(data,j,20261120,20261130),role)
        dates=[20261130,20261204,20261208,20261212]
        def grade(day):
            rows=model.score(data,fit,day)
            assert [r['key'] for r in rows]==list(data[0])
            g=np.array([r['grade'] for r in rows])
            assert len(g)==5587 and np.all((g>=0)&(g<=100))
            return g
        g=grade(dates[0])
        for lo,hi in zip(dates,dates[1:]):
            train=counts(data,j,0,lo)
            test=counts(data,j,lo,hi)
            pred=update(train,prior(train,role,h),k)
            after=grade(hi)
            valid=test[:,1]>0
            delta=np.abs(g-after)
            sparse=train[:,1]<=np.quantile(train[train[:,1]>0,1],.25)
            bands=[g<45,(g>=45)&(g<65),g>=65]
            def rate(mask):
                y,n=test[mask].sum(axis=0)
                return round(100*y/n,2)
            print(name,hi,valid.sum(),*(round(correlation(test,v),3) for v in (g,pred)),
                  *(rate(b) for b in bands),
                  *(round(delta[valid&m].mean(),2) for m in (sparse,~sparse)),flush=True)
            g=after


if __name__=='__main__':
    run(Path(sys.argv[1]))
