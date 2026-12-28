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
out=[]
for y in (2025,2026):
 f=fit(D.index[D.year<y])
 C=read('now60/public/research_team_context.json')['teams'][str(y)]
 r=pd.read_csv(f'rosterV2/rank{y}.csv')
 names={C[str(i.t)]['name']:[float(i.po),float(i.pd)] for i in r.itertuples()}
 ranking=sorted(names,key=lambda k:-sum(names[k]))
 bid=set(read('tournaments/'+str(y)))
 assert len(bid)==68
 league=[v['name'] for v in C.values() if v['conference']=='Big 12' and v['name'] in names]
 assert len(league)==16
 for v in C.values():
  t=v['name']
  if t not in names or v['conference'] not in ['Big 12','SEC','ACC','Big East','Big Ten']:continue
  slate=[[u,site] for u,site,_ in games[y,t].values() if u in names]
  out.append(dict(y=y,r=ranking.index(t)+1,bid=int(t in bid),b12=t in league,opp=[sum(names[j]) for j in league if j!=t],team=names[t],bubble=names[ranking[50]],games=[[names[u],site] for u,site in slate],coefs=[[m.intercept_[0],m.coef_[0,0]] for m in f[1:4]],game=f[0][0]))
json.dump(out,open('odds/local.json','w'))
