"""Chronological pilot. Never pass untrusted pickle files. No publishing."""
import sys,pickle,csv
from pathlib import Path
import numpy as np
from scipy.sparse import csr_matrix,hstack
from scipy.sparse.linalg import lsqr
from scipy.stats import norm

def historical(path,keys):
    by_id={k.split(':')[0]:i for i,k in enumerate(keys)}
    assert len(by_id)==len(keys)
    a=np.zeros((len(keys),11))
    with open(path) as f:
        for r in csv.DictReader(f):
            i=by_id.get(r['athlete_id'])
            if i is None or r['season']!='2026':continue
            a[i]+=[float(r[k]) for k in 'minutes pts fga fta oreb dreb tov ast stl blk pf'.split()]
    return a

def features(day,logs,history):
    a=np.zeros_like(history)
    s=logs[logs[:,0]<=day]
    np.add.at(a,s[:,1].astype(int),s[:,2:])
    # Limit old-season weight to 150 minutes. No source program credit for transfers.
    a+=history*np.minimum(.35,150/np.maximum(1,history[:,0]))[:,None]
    m,p,f,ft,o,d,t,ast,st,b,pf=a.T
    tsa=f+.44*ft
    z=np.column_stack([tsa,p-2*tsa*.55,o,d,t,ast,st,b,pf,ft])
    mean=z.sum(0)/m.sum()
    return 40*(z-m[:,None]*mean)/(m[:,None]+160)

def design(games,n):
    # Each matchup has ten signed player indicators. Allocate each game's
    # exposure equally between clock and observed TSA for dead-ball subs.
    teams=sorted({t for g in games for t in g[2]})
    tid={t:i for i,t in enumerate(teams)}
    row=[]; team=[]; weights=[]; totals=[]; home=[]; idx=[]
    for i,(day,g,sides,venue,box,ids,frac,y,target,pace,att) in enumerate(games):
        q=(frac+att.sum(1)/att.sum())/2
        assert np.all(q>0) and np.isclose(q.sum(),1)
        row.extend(ids);weights.extend(q);totals.extend(y)
        team.extend([[tid[t] for t in sides]]*len(q))
        home.extend([venue]*len(q));idx.extend([i]*len(q))
    def matrix(a,n):
        a=np.asarray(a);r,c=a.shape
        return csr_matrix((np.tile(np.repeat([1.,-1.],c//2),r),a.ravel(),np.arange(0,r*c+1,c)),shape=(r,n))
    return matrix(row,n),matrix(team,len(teams)),np.array(home),np.array(weights),np.array(totals),np.array(idx)

def fit(x,w,y,penalty):
    scale=np.broadcast_to(np.asarray(penalty,float),(x.shape[1],))**-.5
    a=x.multiply(scale).multiply(np.sqrt(w)[:,None]).tocsr()
    return scale[:,None]*np.column_stack([lsqr(a,v/np.sqrt(w),damp=1,atol=1e-8,btol=1e-8)[0] for v in y.T])

def pilot(keys,logs,games,hist):
    X,T,h,w,y,idx=design(games,len(keys))
    day=np.array([g[0] for g in games])
    H=csr_matrix(h[:,None])
    # Fit prior coefficients only on subsequent lineups after early box features.
    early=features(20261120,logs,hist)
    m=(day[idx]>20261120)&(day[idx]<=20261201)
    A=hstack([X@early,H],format='csr')
    beta=fit(A[m],w[m],y[m],[1000]*early.shape[1]+[5])
    def train(end):
        m=day[idx]<=end
        B=features(end,logs,hist)@beta[:-1]
        base=X@B+h[:,None]*beta[-1]
        result={'venue':(h[:,None]*beta[-1],np.zeros_like(B)),'box':(base,B)}
        for label,M in [('team',T),('lineup',X),('combined',X)]:
            A=hstack([M,H],format='csr')
            prior=base if label=='combined' else np.zeros_like(base)
            for k in ([4,12,40] if label=='team' else [10,40,160]):
                b=fit(A[m],w[m],y[m]-prior[m]*w[m,None],[k]*M.shape[1]+[5])
                values=B+b[:-1] if label=='combined' else b[:-1] if label=='lineup' else np.zeros_like(B)
                result[label+str(k)]=(prior+A@b,values)
        # Exploratory second specification after seeing the initial holdout.
        A=hstack([X,T,H],format='csr')
        for k in (10,40,160):
            b=fit(A[m],w[m],y[m]-base[m]*w[m,None],[k]*X.shape[1]+[12]*T.shape[1]+[5])
            result['separate'+str(k)]=(base+A@b,B+b[:X.shape[1]])
        return result
    def evaluate(pred,lo,hi):
        ids=np.where((day>lo)&(day<=hi))[0]
        diff=np.array([np.bincount(idx,weights=w*v) for v in pred.T]).T[ids]-np.array([games[i][8] for i in ids])
        return np.mean(abs(diff),axis=0),np.mean(diff**2,axis=0)**.5
    dev=train(20261201)
    choices={}
    for family in ['venue','team','box','lineup','combined','separate']:
        c=[k for k in dev if k.startswith(family)]
        score=np.array([evaluate(dev[k][0],20261201,20261207)[1] for k in c])
        choices[family]=[c[i] for i in score.argmin(0)]
    def pick(result,family,i):
        return np.column_stack([result[key][i][:,j] for j,key in enumerate(choices[family])])
    test=train(20261207)
    final=train(day.max())
    print('Game counts',np.histogram(day,[0,20261121,20261202,20261208,day.max()+1])[0])
    print('MAE then RMSE, TS percentage points and net TSA/100')
    for family,choice in choices.items():
        pred=pick(test,family,0)
        print(family,choice,np.round(evaluate(pred,20261207,day.max()),3).tolist())
    # Fixed held-out game bootstrap. Repeated teams make these descriptive.
    rng=np.random.default_rng(23)
    mask=day>20261207
    sample=rng.integers(mask.sum(),size=(2000,mask.sum()))
    def errors(family):
        v=pick(test,family,0)
        return (np.column_stack([np.bincount(idx,weights=w*z) for z in v.T])[mask]-np.array([g[8] for g in games])[mask])**2
    for f in ('team','separate'):
        diff=errors(f)[sample].mean(1)**.5-errors('combined')[sample].mean(1)**.5
        print(f,'minus combined RMSE bootstrap',np.round(np.percentile(diff,[2.5,97.5],axis=0),3))
    # A within-game comparison removes the common team and opponent effect.
    # Collapse repeated players before correlating later deviations.
    ok=day[idx]>20261207
    av=np.column_stack([np.bincount(idx,weights=v) for v in y.T])[idx]
    delta=y-w[:,None]*av
    exposure=abs(X[ok]).T@w[ok]
    keep=exposure>.5
    print('Within-game players',keep.sum())
    for family in ('box','lineup','combined','separate'):
        v=pick(test,family,0)
        center=np.column_stack([np.bincount(idx,weights=w*a) for a in v.T])[idx]
        def aggregate(z):return (X[ok].T@z[ok])[keep]/exposure[keep,None]
        obs=aggregate(delta)
        est=aggregate((v-center)*w[:,None])
        print(family,'within correlation',np.round([np.corrcoef(a,b)[0,1] for a,b in zip(obs.T,est.T)],4))
    p=pick(final,'combined',1)
    support=abs(X).T@w
    anchors=np.std(p[support>=2],axis=0)
    grades=np.rint(100*norm.cdf(p/anchors)).astype(int)
    assert grades.shape==(len(keys),2) and np.isfinite(p).all() and (grades>=0).all() and (grades<=100).all()
    print('coverage',len(keys),sum(support>0),sum((features(day.max(),logs,hist)!=0).any(1)&(support==0)))
    print('grade quantiles',np.percentile(grades,[10,50,90],axis=0))
    return p,grades,support

if __name__=='__main__':
    keys,logs,games=pickle.load(open(sys.argv[1],'rb'))
    p,g,s=pilot(keys,logs,games,historical(sys.argv[2],keys))
    if len(sys.argv)>3:
        with open(sys.argv[3],'x') as f:
            out=csv.writer(f)
            out.writerow(['key','eff_pp','tsa100','eff_grade','pos_grade','exposure'])
            out.writerows((k,*a,*b,c) for k,a,b,c in zip(keys,p,g,s))
