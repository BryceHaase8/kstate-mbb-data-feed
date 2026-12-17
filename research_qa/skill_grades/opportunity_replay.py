"""Compare the published batch with private candidates on subsequent events."""
import csv,sys,json
from pathlib import Path
import numpy as np
from scipy.stats import spearmanr
from opportunity import propose,read,SKILLS
from bayes_review import box

def arrays(run,feed,history,future=None,end=None):
    roster=read(run/'new/data/roster_2027_advanced.json')
    grades=feed['grades']
    keys=list(grades)
    teams={k:roster['teams'][k.split(':')[1]] for k in keys}
    g=np.array([[grades[k][s] for s in SKILLS] for k in keys])
    date=feed['through']
    assert read(run/'new/public/portal_game_logs_2027/manifest.json')['latestGameDate']==date
    data=box(run/'new',future,teams,date,end or date)
    a=data[:,:2].sum(1)
    hold=data[:,2]
    sy=read(run/'sy.json')
    events=read(run/'opps.json')
    shoot=read(run/'refresh/after.json')
    assert set(grades)==set(shoot)==set(events)
    history_counts=np.zeros_like(a)
    index={k.split(':')[0]:i for i,k in enumerate(keys)}
    with history.open() as f:
        for row in csv.DictReader(f):
            i=index.get(row['athlete_id'])
            if i is None or row['season']!='2026':continue
            m,t,ast,to,fga,fta=[float(row[v]) for v in ('minutes','three_pm','ast','tov','fga','fta')]
            history_counts[i,[1,7,10]]+=[[t,m],[ast,m],[-to,fga+.44*fta+ast+to]]
    for i,k in enumerate(keys):
        a[i,16:]=events[k]
        for j,n in sy.get(k,{}).items():a[i,int(j),1]=n
    preview=propose(g,a,history_counts,[shoot[k] for k in keys])
    assert preview.shape==g.shape and np.all((preview>=0)&(preview<=100))
    return keys,g,preview,hold,a

def test(root):
    run=root/'v2run'
    future=root/'v2future'
    feed=read(root/'currentgrades')
    keys,g,p,h,a=arrays(run,feed,root/'history.csv',future,'2026-12-16')
    sy=read(future/'follow.json')
    events=read(future/'later.json')
    for i,k in enumerate(keys):
        for j,v in sy.get(k,{}).items():h[i,int(j)]=v
        h[i,16:]=events[k]
    print('skill moved n old new delta')
    for j,name in enumerate(SKILLS):
        y,n=h[:,j].T
        m=n>0
        r,s=[spearmanr(z[m,j],y[m]/n[m]).statistic for z in [g,p]]
        print(name,sum(p[:,j]!=g[:,j]),sum(m),round(r,5),round(s,5),round(s-r,5))
    for m in [a[:,1,1]<=50,a[:,1,1]>=200,(a[:,1,1]>=200)&(40*a[:,0,1]<a[:,1,1])]:
        print('3PT',m.sum(),np.median(g[m,0]),np.median(p[m,0]),np.mean(g[m,0]-p[m,0]))
    print('zero-minute shooting movement',sum((a[:,1,1]==0)&(p[:,0]!=g[:,0])))
if __name__=='__main__':test(Path(sys.argv[1]))
