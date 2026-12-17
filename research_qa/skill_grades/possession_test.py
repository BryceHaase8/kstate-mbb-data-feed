"""Check the locked player-only forecast, excluding any team or venue coefficient."""
import sys,json
from pathlib import Path
import numpy as np
from possession_model import load,team_metrics,synergy
from possession_release import score,anchor

def check(b):
    scale=anchor(b)
    old=b.train(20261207)
    final,grades=score(b,20261216,scale)
    assert len(grades)==5595 and len(set(b.keys))==len(grades)
    assert np.array_equal(grades,score(b,20261216,scale)[1])
    assert np.all(grades[b.minutes==0]==50)
    assert np.all(np.diff(grades[final.argsort()])>=0)
    assert np.allclose(synergy(b.keys,{}),0)
    assert not np.any(np.isnan(final))
    assert abs(final@b.minutes)<1e-6
    assert len(list(team_metrics(b.games)))==363
    # Perturb later player logs, context and events, then verify forecast invariance.
    b.logs[b.logs[:,0]>20261207,2:]=0
    b.ctx.pop('20261216')
    b.y[b.days[b.idx]>20261207]+=100
    new=b.train(20261207)
    assert np.allclose(new['stabilized'][0],old['stabilized'][0])
    print('PASS coverage, ranking, fallback, determinism, time isolation')
    # Only this test instance is modified. Later outcomes use immutable target.
    w,ix,X=b.w,b.idx,b.X
    test=b.days[ix]>20261207
    n=abs(X[test]).T@w[test]
    eligible=n>.5
    def measure(z):
        return (X[test].T@z[test])[eligible]/n[eligible]
    actual=measure(b.target)
    # Test how the single player's grade ranks the player's own later
    # on-court deviation, after centering both inside their team.
    team=np.unique([k.split(':')[1] for k in b.keys],return_inverse=True)[1][eligible]
    def centered(z):
        return z-(np.bincount(team,z)/np.bincount(team).clip(1))[team]
    for mode in ('box','lineup','syn','stabilized'):
        p=old[mode][0]
        print(mode,'individual',np.corrcoef(centered(p[eligible]),centered(actual))[0,1])
        forecast=X@p
        z=measure(w*(forecast-np.bincount(ix,w*forecast)[ix]))
        print('rotation',np.corrcoef(z,actual)[0,1])
        if mode=='stabilized':
            ids=np.unique(team)
            rng=np.random.default_rng(1601)
            u,v=centered(p[eligible]),centered(actual)
            sums=np.array([np.bincount(team,a) for a in [u*v,u*u,v*v]]).T
            x,y,z=sums[rng.choice(ids,(2000,len(ids)))].sum(1).T
            print('team bootstrap',np.percentile(x/(y*z)**.5,[2.5,97.5]))
            print('graded',np.corrcoef(centered(score_from(p,scale)[eligible]),v)[0,1])
            print('top-bottom',np.mean(v[u>=np.quantile(u,.8)]),np.mean(v[u<=np.quantile(u,.2)]))

def score_from(p,scale):
    from scipy.stats import norm
    return np.rint(100*norm.cdf(p/scale))

if __name__=='__main__':check(load(*map(Path,sys.argv[1:5])))
