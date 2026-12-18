"""Private sensitivity check. Refit with positive takeaway credit capped."""
import csv,json,sys
from pathlib import Path
import numpy as np
from possession_model import load
from possession_test import score_from

def review(b,scale,info):
    teams=np.unique([k.split(':')[1] for k in b.keys],return_inverse=True)[1]
    for lo,hi in [(20261207,20261213),(20261213,20261216),(20261216,20261217),(20261217,None)]:
        p=b.train(lo)['stabilized'][0]
        c=b.components.copy()
        q=b.train(lo,1.5)['stabilized'][0]
        if hi:
            m=(b.days[b.idx]>lo)&(b.days[b.idx]<=hi)
            n=abs(b.X[m]).T@b.w[m]
            ok=n>.5
            t=teams[ok]
            def center(z):return z-(np.bincount(t,z)/np.bincount(t).clip(1))[t]
            a=center((b.X[m].T@b.target[m])[ok]/n[ok])
            print(lo,hi,len(set(b.idx[m])),ok.sum(),*[round(np.corrcoef(center(z[ok]),a)[0,1],5) for z in (p,q)])
    g,h=[score_from(z,scale) for z in (p,q)]
    print('affected',sum(c[:,3]>1.5),sum(abs(g-h)>=10))
    for group in ('All','Big 12'):
        ids=[i for i,k in enumerate(b.keys) if b.minutes[i]>=200 and k in info and (group=='All' or info[k][3]==group)]
        ids.sort(key=p.__getitem__)
        print(group,len(ids),sum(c[ids[-20:],3]>1.5))
        for i in dict.fromkeys(ids[-2:]+ids[:2]+[max(ids,key=lambda i:c[i,3])]):
            print(info[b.keys[i]][1],g[i],h[i],c[i].round(2),round(p[i],2))
if __name__=='__main__':
    root,cache,fit,ctx,extra,scale,conf,roster=map(Path,sys.argv[1:])
    b=load(root,cache,fit,ctx)
    b.ctx.update(json.loads(extra.read_text()))
    info={r[0]:r for r in csv.reader(conf.open())}
    for i,name,t,*_ in json.loads(roster.read_text())['players']:
        info.setdefault(i+':'+t,['',name,t,''])
    review(b,json.loads(scale.read_text())['scale'],info)
