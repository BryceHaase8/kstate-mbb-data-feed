"""One individual Possession Battle grade and two team battle metrics."""
import csv,json,sys,pickle
from pathlib import Path
import numpy as np
from scipy.stats import norm
from scipy.sparse import hstack,csr_matrix
from battle_fit import historical,design,fit
from possession_history import components

def boards(root,keys,games):
    ids={k:i for i,k in enumerate(keys)}
    rows=[]
    for day,gid,*_ in games:
        line=json.loads((root/'data/advanced_2027_verified_games'/f'{gid}.json').read_text())['lineup']
        for p,v in line.items():
            key=p+':'+str(v['teamId'])
            if key not in ids or not v['boxMinutes']:continue
            on=v['stats']['on']
            rows.append([day,ids[key],v['boxMinutes'],*[on[s]['oreb']+on[s]['dreb'] for s in ('off','def')]])
    return np.array(rows)

def aggregate(a,n,end):
    v=a[a[:,0]<=end]
    out=np.zeros((n,a.shape[1]-2))
    np.add.at(out,v[:,1].astype(int),v[:,2:])
    return out

def synergy(keys,snapshot):
    # Shrink each report toward its peers. Overlapping actions are averaged.
    a=np.array([[snapshot.get(k,{}).get(str(j),[0,0]) for j in range(5)] for k in keys])
    n,r=a[:,:,0],a[:,:,1]
    mu=(n*r).sum(0)/n.sum(0).clip(1)
    return (((mu-r)*n/(n+30)).sum(1)/(n>0).sum(1).clip(1))

def prior(keys,logs,history,decisions,model,end,context):
    pars,beta=model
    n=len(keys)
    current=aggregate(logs,n,end)[:,[0,2,3,4,5,6,7,8]]
    hist=history[:,[0,2,3,4,5,6,7,8]]
    old=hist*np.minimum(.35,150/hist[:,0].clip(1))[:,None]
    x=current+old
    reb=aggregate(decisions,n,end)
    # Convert live rebound opportunities to equivalent average minutes.
    pace=reb[:,1:].sum(0)/reb[:,0].sum()
    chance=(x[:,0]-reb[:,0]).clip(0)[:,None]+reb[:,1:]/pace
    comp=components(x,pars,chances=chance)
    neutral=components(x,pars)
    ctx=synergy(keys,context.get(str(end),{}))
    # Incremental turnover margin per 40 on a stabilized usage estimate.
    load=current[:,1]+.44*current[:,2]+current[:,5]
    adj=ctx*40*load/(current[:,0]+160)
    return comp*beta[:4],neutral@beta[:4],adj*beta[2],x[:,0]

class Model:
    def __init__(self,keys,logs,games,hist,decisions,model,ctx):
        self.keys=keys
        self.logs=logs
        self.args=keys,logs,hist,decisions,model
        self.games=games
        self.ctx=ctx
        self.days=np.array([g[0] for g in games])
        self.X,self.T,self.home,self.w,y,self.idx=design(games,len(keys))
        self.y=y[:,1]
        self.av=np.bincount(self.idx,weights=self.y)
        self.target=self.y-self.w*self.av[self.idx]
        self.venue=model[1][-1]

    def train(self,end,steal_cap=np.inf):
        comp,naive,adj,minutes=prior(*self.args,end,self.ctx)
        comp[:,3]=np.minimum(comp[:,3],steal_cap)
        self.components=comp
        self.minutes=minutes
        X,T,w,h=self.X,self.T,self.w,self.home
        m=self.days[self.idx]<=end
        self.exposure=abs(X[m]).T@w[m]
        box=comp.sum(1)
        result={}
        for name,p,k,t in [
          ('rate',naive,0,0),('box',box,0,0),('context',box+adj,0,0),
          ('lineup',np.zeros(len(box)),40,0),('hybrid',box,40,0),
          ('team',box,40,12),('strong',box,160,12),('syn',box+adj,40,12),
          ('light',box,12,12)]:
            pred=X@p+h*self.venue
            if k:
                A=hstack([X,T if t else T[:,:0],csr_matrix(h[:,None])],format='csr')
                pen=[k]*X.shape[1]+([t]*T.shape[1] if t else [])+[5]
                b=fit(A[m],w[m],(self.y-pred*w)[m,None],pen)[:,0]
                pred+=A@b
                p=p+b[:len(p)]
            result[name]=(p,pred)
        # Normalize to an average rotation minute. Players with little evidence
        # approach neutral, including those with many events in a short stint.
        p,pred=result['syn']
        weight=minutes/(minutes+100)
        shift=np.average(p,weights=minutes*weight)
        q=weight*(p-shift)
        result['stabilized']=(q,pred+X@(q-p))
        return result

    def test(self,result,lo,hi):
        X,w,idx=self.X,self.w,self.idx
        mask=(self.days>lo)&(self.days<=hi)
        m=mask[idx]
        support=abs(X[m]).T@w[m]
        ok=support>.5
        def center(z):return np.bincount(idx,weights=z)
        def per_player(z):return (X[m].T@z[m])[ok]/support[ok]
        actual=per_player(self.target)
        print(lo,hi,'games',sum(mask),'players',len(actual))
        for name,(p,pred) in result.items():
            est=per_player(w*(pred-center(w*pred)[idx]))
            err=(center(w*pred)-self.av)[mask]
            print(name,'%.4f %.3f %.3f'%(np.corrcoef(actual,est)[0,1],np.mean(err**2)**.5,np.mean(abs(err))))

def team_metrics(games):
    totals={}
    for day,gid,sides,h,box,ids,q,z,y,pace,a in games:
        for i,t in enumerate(sides):
            r=totals.setdefault(t,np.zeros(6))
            r+=[1,box[i,0],a[:,i].sum(),box[1-i,0],a[:,1-i].sum(),pace]
    for t,(n,p,a,o,b,m) in totals.items():
        yield [t,int(n),p/(2*a),o/(2*b),50*(p/a-o/b),a-b,(a-b)/n,100*(a-b)/m]

def load(root,cache,prior_file,ctx):
    keys,logs,games=pickle.load(open(cache,'rb'))
    hist=historical(root/'data/current_player_season_stats.csv',keys)
    model=pickle.load(open(prior_file,'rb'))
    return Model(keys,logs,games,hist,boards(root,keys,games),model,json.load(open(ctx)))

if __name__=='__main__':
    root,cache,prior_file,ctx=map(Path,sys.argv[1:5])
    b=load(root,cache,prior_file,ctx)
    for lo,hi in [(20261201,20261207),(20261207,20261213),(20261213,20261216),(20261207,20261216)]:
        b.test(b.train(lo),lo,hi)
