"""Private candidate generation. Inputs indexed in SKILLS order. No feed writes."""
import json,sys
from pathlib import Path
import numpy as np
from scipy.stats import spearmanr
from bayes_review import panel, SKILLS

def propose(g,a,history,shoot):
    # Predeclared sensitivity test. Use observed minutes only, and never
    # interpret absence from an event feed as a zero performance.
    out=g.astype(float).copy()
    out[:,0]=shoot
    for j in range(1,20):
        minutes=a[:,1,1].copy()
        x=a[:,j].copy()
        matched=a[:,5,1]
        if j in (2,3,4,5,6,8,11):
            minutes=matched.copy()
        if j in (1,7,10):
            x+=.35*history[:,j]
            minutes+=.35*history[:,1,1]
        y,n=x.T
        if j in (1,5,6,7,11,18,19):
            # Rate outcomes. Rebound exposure is actual available misses.
            count,exposure=y,n
        else:
            count,exposure=n,minutes
        ok=(minutes>0)&(exposure>0)
        if j in (9,12,13,14,15,16,17):
            ok &= n>0
        if j in (2,3,4,5,6,8,11):
            ok &= matched>=.9*a[:,1,1]
        if not ok.any():continue
        # Predict count given league rate and exposure. Stabilize by the
        # typical workload in 150 minutes. Add no penalty above typical use.
        rate=count[ok].sum()/exposure[ok].sum()
        pseudo=150*exposure[ok].sum()/minutes[ok].sum()
        if rate<=0:continue
        scarcity=np.clip((exposure-count/rate)/(exposure+pseudo),0,1)
        target=25
        if j in (14,15,16,17):
            # Matchup counts and lineup events reflect coverage/assignment.
            # With less direct evidence only test shrinkage toward neutral.
            target=50
        weight=.5*scarcity
        if j in (2,3,4,8,9,10,12,13,14,15):
            weight*=rate*pseudo/(rate*pseudo+n)
        diff=target-g[:,j]
        if target!=50:diff=np.minimum(diff,0)
        out[ok,j]+=np.clip(weight*diff,-12,12)[ok]
    return np.rint(out).astype(int)

def read(path):return json.loads(path.read_text())

def review(folder,run):
    a,g,group,role,inputs,past=panel(folder,folder/'rimsrc',folder/'baydata')
    pre=a[:,:2].sum(1)
    pre[:,9]=[p['decision'] for p in inputs.values()]
    for j in range(4):
        pre[:,12+j]=[p['series'][j][3] or [0,0] for p in inputs.values()]
    shooting=read(run/'refresh/before.json')
    candidate=propose(g,pre,past,[shooting[k] for k in inputs])
    print('skill moved N old candidate delta, split-half deltas')
    ids=np.array([int(k.split(':')[0])%2 for k in inputs])
    for j,name in enumerate(SKILLS):
        y,n=a[:,2,j].T
        ok=n>0
        def metric(q,m):
            return spearmanr(q[m,j],y[m]/n[m]).statistic
        def change(m):return metric(candidate,m)-metric(g,m)
        print(name,sum(candidate[:,j]!=g[:,j]),sum(ok),*['%.5f'%v for v in [metric(g,ok),metric(candidate,ok),change(ok),change(ok&(ids==0)),change(ok&(ids==1))]])
if __name__=='__main__':review(*map(Path,sys.argv[1:]))
