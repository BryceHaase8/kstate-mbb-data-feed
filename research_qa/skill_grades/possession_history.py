"""Build team and individual historical transfer tests from archived DI box logs."""
import sys,json,pickle
from collections import defaultdict
from pathlib import Path
import numpy as np
from scipy.optimize import nnls

def source(root):
    players=defaultdict(lambda:np.zeros(8))
    games=defaultdict(lambda:defaultdict(list))
    teams=defaultdict(set)
    for f in sorted(root.glob('games_*.json')):
        for i,rows in json.loads(f.read_text())['players'].items():
            for r in rows:
                y,g,_,t,u,h,s,o=r[:8]
                if y<2023:continue
                a=np.array([r[j] for j in (9,18,22,23,24,15,12,13)],float)
                players[y,i]+=a
                teams[y,i].add(t)
                games[y,g][t].append((i,r[9],r[10],s,h,a))
    return dict(players),dict(teams),{k:dict(v) for k,v in games.items()}

def make(x):
    m,f,ft,o,d,t,ast,s=x.T
    return np.c_[m/40,f+.44*ft,ast]

def train(x):
    a=make(x)
    w=1/np.sqrt(x[:,0].clip(10))
    coef=nnls(a*w[:,None],x[:,5]*w)[0]
    total=x.sum(0)
    return coef,total/total[0]

def components(x,model,reg=160,chances=None):
    # Counts per 40 above expected. Historically player-credited rebounds
    # per minute approximate chances when stints are unavailable.
    b,avg=model
    m,f,ft,o,d,t,ast,s=x.T
    exp=make(x)@b
    denom=m+reg
    if chances is None: chances=np.c_[m,m]
    rebound=(x[:,3:5]-chances*avg[3:5])*40/(chances+reg)
    # Stabilize the loss rate against comparable responsibility.
    return np.c_[rebound,40*(exp-t)/denom,40*(s-m*avg[7])/denom]

def fit(src):
    players,teams,games=src
    model=train(np.array([a for (y,i),a in players.items() if y<=2024]))
    pp=list(players)
    scores=dict(zip(pp,components(np.array(list(players.values())),model)))
    design=[]; outcome=[]; year=[]
    for (y,g),sides in games.items():
        if y<2024 or len(sides)!=2:continue
        rows=[];usage=[];tsa=[];poss=[];venue=[]
        for t,items in sorted(sides.items()):
            m=sum(v[1] for v in items)
            if m<190 or sum(v[2] for v in items)!=items[0][3]:break
            x=sum(v[5] for v in items)
            a=x[1]+.44*x[2]
            tsa.append(a);poss.append(a+x[5]-x[3])
            rows.append(sum(scores.get((y-1,v[0]),np.zeros(4))*v[1] for v in items)*5/m)
            venue.append({'home':1,'away':-1}.get(items[0][4],0))
        if len(rows)!=2 or min(poss)<35:continue
        design.append([*(rows[0]-rows[1]),(venue[0]-venue[1])/2])
        outcome.append(200*(tsa[0]-tsa[1])/sum(poss));year.append(y)
    a,z,y=map(np.asarray,(design,outcome,year))
    tr=y<=2025; test=y==2026
    # Weak ridge toward equal positive contributions to stabilize collinearity.
    beta=nnls(np.vstack([a[tr],10*np.eye(5)]),np.r_[z[tr],10*np.ones(5)])[0]
    if __name__=='__main__':
        print('train/test games',tr.sum(),test.sum())
        for name,v in [('venue',a[:,-1]*a[tr,-1].dot(z[tr])/sum(a[tr,-1]**2)),('four',a@beta)]:
            print(name,'RMSE',np.mean((z[test]-v[test])**2)**.5)
        for transfer in (False,True):
            sample=[i for (y,i),x in players.items() if y==2026 and x[0]>=300 and (2025,i) in players and players[2025,i][0]>=300 and len(teams[2025,i])==len(teams[2026,i])==1 and (teams[2025,i]!=teams[2026,i])==transfer]
            p,q=[np.array([scores[y,i] for i in sample]) for y in [2025,2026]]
            print('transfer',transfer,len(p),np.corrcoef(p@beta[:4],q@beta[:4])[0,1],np.diag(np.corrcoef(p.T,q.T)[:4,4:]))
    return model,beta

if __name__=='__main__':
    src=source(Path(sys.argv[1]))
    model=fit(src)
    with open(sys.argv[2],'xb') as f:pickle.dump(model,f)
