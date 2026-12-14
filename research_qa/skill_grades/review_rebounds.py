"""Private input. Print only aggregate follow-up counts for early extreme grades."""
import sys
import importlib
import numpy as np


def review(data,model,name):
    fit=model.fit(data)
    def snapshot(day):
        rows=model.score(data,fit,day)
        return np.array([[r[k] for r in rows] for k in ['grade','minutes','boards','chances','wins']])
    g,m,b,n,w=snapshot(20261211)
    mask=(m<60)&(g>=90)
    print(name,'under60 high, box only, median verified, median total boards',
          mask.sum(),sum(mask&(n==0)),np.median(n[mask]),np.median(b[mask]))
    g,m,b,n,w=snapshot(20261130)
    future,_,_,chances,wins=snapshot(20261212)
    assert (chances>=n).all() and (wins>=w).all()
    for label,group in [('low',m<60),('regular',m>=60)]:
        mask=group&(g>=90)&(chances>n)
        y=(wins-w)[mask].sum()
        total=(chances-n)[mask].sum()
        print(label,'earlier high with later chances, still high, down 15+, wins and chances',
              mask.sum(),sum(mask&(future>=90)),sum(mask&(future<=g-15)),y,total)


if __name__=='__main__':
    for name in ['offensive_rebounding','defensive_rebounding']:
        model=importlib.import_module(name+'_v01')
        review(model.load(sys.argv[1]),model,name)
