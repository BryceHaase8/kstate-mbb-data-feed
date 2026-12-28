import numpy as np,pandas as pd,json,glob
from scipy.special import expit,logsumexp
from scipy.optimize import minimize,brentq
from sklearn.linear_model import LogisticRegression
read=lambda f:json.load(open(f))
D=pd.read_csv('bidAudit/private.csv')
db=read('replay.json')
games={}
for f in glob.glob('past/games_*.json'):
 for rows in read(f)['players'].values():
  for y,g,date,t,u,site,a,b,*_ in rows:
   if 2023<=y<=2026 and date<=str(y)+'-03-01' and a!=b:
    games.setdefault((y,t),{})[g]=(u,{'home':1,'away':-1}.get(site,0),a>b)
def slate(m,opp,rank,venue,bubble,w):
 q=rank<=np.select([venue==1,venue==-1],[30,75],50)
 bad=rank>np.select([venue==1,venue==-1],[75,135],100)
 return np.array([m-opp,venue,bubble-opp,q,bad,w],float)
S=[]
for r in D.itertuples():
 t=db[str(r.year-1)+'full']['teams']
 b=next(x['adjEM'] for x in t.values() if x['rank']==51)
 o,v,w=zip(*[(t[u],v,w) for u,v,w in games[r.year,r.team].values() if u in t])
 S.append(slate(r.margin,np.array([i['adjEM'] for i in o]),np.array([i['rank'] for i in o]),np.array(v),b,w))
assert all(len(s[0])==n for s,n in zip(S,D.n))
nodes,weights=np.polynomial.hermite.hermgauss(15)
nodes*=np.sqrt(2);weights/=np.sqrt(np.pi)
def train(ix):
 X=np.zeros((len(ix),6,40));mask=np.zeros((len(ix),40))
 for i,j in enumerate(ix):
  n=S[j].shape[1];X[i,:,:n]=S[j];mask[i,:n]=1
 def loss(par):
  a,h,s=par
  z=(a*X[:,0]+h*X[:,1])[:,None,:]+nodes[None,:,None]*s
  ll=((X[:,5,None,:]*z-np.logaddexp(0,z))*mask[:,None,:]).sum(2)
  return -logsumexp(ll+np.log(weights),axis=1).sum()
 res=minimize(loss,[.12,.4,.6],bounds=[(.01,.5),(0,2),(0,2)])
 assert res.success
 return res.x
def features(g,par):
 a,h,s=par
 return np.array([g[5].sum()-(weights@expit(a*g[2]+h*g[1]+nodes[:,None]*s)).sum(),g[5]@g[3],(1-g[5])@g[4]])
def simulate(g,par,seed,anchor=None):
 a,h,s=par
 rng=np.random.default_rng(seed)
 z=a*g[0]+h*g[1]
 if anchor is not None:
  z=z+brentq(lambda c:(weights@expit(z+c+nodes[:,None]*s)).sum()-anchor[0],-10,10)
 p=expit(z+nodes[:,None]*s)
 b=features(g,par)[0]-g[5].sum() if anchor is None else anchor[1]-anchor[0]
 n=8192
 u=rng.random((n,len(z)))
 for probs in (weights@p,expit(z+rng.normal(size=(n,1))*s)):
  win=u<probs
  yield np.c_[win.sum(1)+b,(win*g[3]).sum(1),((~win)*g[4]).sum(1)]
def fit(ix):
 par=train(ix)
 trainset=D.loc[ix]
 aq=LogisticRegression().fit(trainset[['margin']].values,trainset.aq)
 X=np.array([features(S[j],par) for j in ix])
 y=trainset.bid.values;ok=trainset.aq.values==0
 def model(x):return LogisticRegression().fit(x[ok],y[ok])
 return par,aq,model(trainset[['margin']].values),model(X[:,:1]),model(X)
def est(m,g,f,j,anchor=None):
 par,aq,old,wab,res=f
 p=aq.predict_proba([[m]])[0,1]
 def score(model,x):return expit((x*model.coef_[0]).sum(1)+model.intercept_[0]).mean()
 u,v=simulate(g,par,j,anchor)
 return p+(1-p)*np.array([score(old,np.array([[m]])),score(wab,u[:,:1]),score(wab,v[:,:1]),score(res,v)])
for year in range(2024,2027):
 f=fit(D.index[D.year<year]);print(year,f[0])
 for j in D.index[D.year==year]:
  D.loc[j,['old','independent','shared','resume']]=est(D.loc[j,'margin'],S[j],f,j)
t=D[D.year>2023]
for name,d in [('all',t),('mid',t[t.old.between(.2,.8)]),('similar',t[t.wab.between(-4,-1)]),*t.groupby('year')]:
 print(name,len(d),d.bid.sum())
 for k in ['old','independent','shared','resume']:
  e=(d[k]-d.bid)**2
  print(k,round(d[k].sum(),2),round(e.mean(),4))
def bracket(m,par,seed,n=8192):
 # Simulate a balanced neutral round robin to approximate seed order.
 rng=np.random.default_rng(seed)
 a,h,s=par
 rng=np.random.default_rng(seed+20000)
 shocks=rng.normal(size=(n,len(m)))*s
 rating=a*np.array(m)+shocks
 wins=rng.random(rating.shape)
 for i in range(len(m)):
  for j in range(i):
   w=rng.random(n)<expit(rating[:,i]-rating[:,j])
   wins[:,i]+=w;wins[:,j]+=~w
 order=np.argsort(-wins,axis=1)
 assert len(m)==16
 rows=np.arange(n)
 def play(i,j):
  return np.where(rng.random(n)<expit(rating[rows,i]-rating[rows,j]),i,j)
 def team(k):return order[:,k-1]
 q=[play(team(k),play(team(9-k),play(team(8+k),team(17-k)))) for k in range(1,5)]
 champ=play(play(q[0],q[3]),play(q[1],q[2]))
 assert np.isclose(np.bincount(champ,minlength=16).sum(),n)
 return champ,shocks
conf=read('confold')['teams']
for y in [2025,2026]:
 a=D[D.year==y].set_index('team')
 names=[v['name'] for v in conf[str(y)].values() if v['conference']=='Big 12']
 m=[a.loc[t,'margin'] if t in a.index else db[str(y-1)+'full']['teams'][t]['adjEM'] for t in names]
 f=fit(D.index[D.year<y])
 champ,_=bracket(m,f[0],y,32768)
 truth=np.array([int(t in a.index and a.loc[t,'aq']) for t in names])
 assert truth.sum()==1
 print('title',y,[(round(p.sum(),3),round(np.mean((p-truth)**2),4),round(p@truth,3)) for p in [f[1].predict_proba(np.array(m)[:,None])[:,1],np.bincount(champ,minlength=16)/len(champ)]])
f=fit(D.index)
teams={k:sum(v) for k,v in read('r15.json')['teams'].items()}
teams['2306']=9.63
league=['2306']+[k for k,v in conf['2026'].items() if v['conference']=='Big 12' and k!='2306']
opp,venue=zip(*[(teams[str(k)],dict(H=1,A=-1,N=0)[v]) for k,v in read('bidAudit/sched.json')])
ranks=np.array([1+sum(k>x for k in teams.values()) for x in opp])
g=slate(9.63,np.array(opp),ranks,np.array(venue),14.41153,np.zeros(32))
print('demo',est(9.63,g,f,37,(15,-2.63)))
a,h,s=f[0]
z=a*g[0]+h*g[1]
# Solve for the extra at-large slots on the new model's own probability scale.
scores=[]
for j,sl in enumerate(S):
 draws=list(simulate(sl,f[0],j))[1]
 scores.append(f[3].decision_function(draws[:,0:1]))
scores=np.array(scores)
remain=1-f[1].predict_proba(D[['margin']].values)[:,1]
def bids(shift):
 return remain@expit(scores+shift).mean(1)/4
base=bids(0)
shifts=[brentq(lambda v:bids(v)-base-7.5*share*len(D)/314,0,8) for share in (0,11/16,1)]
print('expansion shifts',shifts)
for expected in [14.5,15,15.5]:
 c=brentq(lambda c:(weights@expit(z+c+nodes[:,None]*s)).sum()-expected,-10,10)
 champ,shocks=bracket([teams[k] for k in league],f[0],37,65536)
 w=(np.random.default_rng(11).random((len(champ),32))<expit(z+c+shocks[:,0,None])).sum(1)
 wab=w-expected-2.63
 sel=f[3].decision_function(wab[:,None])
 print('demo',expected,'title',(champ==0).mean(),'wab>=0',(wab>=0).mean(),'total',[np.where(champ==0,1,expit(sel+b)).mean().item() for b in shifts])
for b in [t,t[t.old.between(.2,.8)]]:
 diff=(b.shared-b.bid)**2-(b.old-b.bid)**2
 print('CI',np.percentile(np.random.default_rng(99).choice(diff,(5000,len(diff))).mean(1),[2.5,97.5]))
