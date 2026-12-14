"""Check sensitivity to teammate overlap and the shot selection outcome."""
from pathlib import Path
import sys
import numpy as np
from scipy.stats import rankdata
from bayes_review import panel, prior, update, tune, correlation, SKILLS


def within(test,est,group):
    ok=test[:,1]>0
    _,ids=np.unique(group[ok],return_inverse=True)
    def residual(v):
        ranks=rankdata(v)
        return ranks-(np.bincount(ids,ranks)/np.bincount(ids))[ids]
    y,n=test[ok].T
    return np.corrcoef(residual(y/n),residual(est[ok]))[0,1]


def run(folder,old,new):
    a,g,_,role,inputs,_=panel(folder,old,new)
    teams=np.array([k.split(':')[1] for k in inputs])
    for j in (2,4,6,8,9,15,16,17,19):
        x,z,test=a[:,:,j].transpose(1,0,2)
        h,k=tune(x,z,role)
        train=x+z
        if j==9:
            train=np.array([p['decision'] for p in inputs.values()],float)
        if j==15:
            train=np.array([p['series'][3][3] or [0,0] for p in inputs.values()],float)
        pred=update(train,prior(train,role,h),k)
        methods=[g[:,j],pred]
        print(SKILLS[j],*(round(within(test,v,c),3) for c in (teams,role) for v in methods))
        if j==15:
            import json
            post=json.loads((folder/'posttest.json').read_text())
            idx=np.array([i for i,key in enumerate(inputs) if key in post])
            n,bad,forecast,pts=np.array([post[key] for key in inputs if key in post],float).T
            assert np.allclose(n,test[idx,1]) and np.allclose(1-bad,test[idx,0]/n)
            valid=np.isfinite(pts)
            active=test[idx]
            ppc=np.column_stack([-pts[valid],n[valid]])
            print('strict post sample',len(idx),int(n.sum()),'points sample',valid.sum())
            print('post ranks and negative points ranks',
                  *(round(correlation(active,v[idx]),4) for v in methods),
                  *(round(correlation(ppc,v[idx][valid]),4) for v in methods))
            for label,p in [('current',forecast),('candidate',1-pred[idx]),
                            ('blend',.8*forecast+.2*(1-pred[idx]))]:
                assert np.all((p>=0)&(p<=1))
                print(label,'Brier, predicted, actual',*(round(np.average(t,weights=n),5)
                      for t in (bad*(1-p)**2+(1-bad)*p**2,p,bad)))
        if j==8:
            points=test.copy()
            assert np.array_equal(points[:,1],a[:,2,4,1])
            points[:,0]+=a[:,2,4,0]
            assert np.allclose(points[:,0],points[:,0].round())
            points[:,0]=points[:,0].round()
            blend=.8*rankdata(methods[0])+.2*rankdata(pred)
            print('realized points/FGA',*(round(correlation(points,v),4) for v in methods+[blend]))


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
