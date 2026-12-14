"""Run from private replay directory after bids.py. Only conference names used from confold."""
import json,glob,numpy as np,pandas as pd
from sklearn.linear_model import LogisticRegression
from scipy.special import expit
from scipy.optimize import brentq
read=lambda f:json.load(open(f))
power=['Big 12','Big East','Big Ten','ACC','SEC','Pac-12']
conf={(int(y),t['name']):t['conference'] for y,s in read('confold')['teams'].items() for t in s.values()}
def major(y,t):return conf.get((y,t)) in power[:6 if y<2025 else 5]
auto=set()
edge=[]
for folder in ['finals','tournaments']:
 for f in sorted(glob.glob(folder+'/????????')):
  y=int(f.split('/')[-1][:4])
  for e in read(f)['events']:
   c=e['competitions'][0]
   note=' '.join(n['headline'] for n in c.get('notes',[]))
   for t in c['competitors']:
    name=t['team']['displayName']
    if folder=='finals' and note.endswith(' - Final') and t.get('winner') and major(y,name):auto.add((y,name))
    if 'First Four' in note and 'Basketball Championship' in note and t['curatedRank']['current']<16:
     assert (y,name) in conf
     edge.append(major(y,name))
print(len(auto),len(edge),sum(edge))
assert len(auto)==22 and len(edge)==16
d=pd.read_json('team-replay.json').merge(pd.read_json('defense.json')[['year','team','offense','candidate']],on=['year','team'],validate='1:1')
d=d[[major(y,t) for y,t in zip(d.year,d.team)]].copy()
d['aq']=[int((y,t) in auto) for y,t in zip(d.year,d.team)]
assert (d.aq<=d.bid).all()
d['margin']=d.offense-d.candidate
print(d.groupby('year')[['aq','bid']].agg(['size','sum']))
db=read('replay.json')
games={}
for f in glob.glob('past/games_*.json'):
 for rows in read(f)['players'].values():
  for y,g,date,t,u,site,*_ in rows:
   if 2023<=y<=2026 and date<=str(y)+'-03-01':
    games.setdefault((y,t),{})[g]=(u,site)
def wab(r):
 s=db[str(r.year-1)+'full']['teams']
 b=next(t for t in s.values() if t['rank']==51)
 vals=[]
 for u,site in games[r.year,r.team].values():
  if u not in s:continue
  v=s[u];h={'home':1.014,'away':.986}.get(site,1)
  p=lambda o,d:1/(1+(v['adjO']*d*(2-h)**2/(v['adjD']*o*h*h))**10.25)
  vals.append(p(r.offense,r.candidate)-p(b['adjO'],b['adjD']))
 assert len(vals)==r.n
 return np.mean(vals)*32
d['wab']=d.apply(wab,axis=1)
def fit(a,x,k):
 m=LogisticRegression(C=1).fit(a[[x]],a[k])
 return np.array([m.intercept_[0],m.coef_[0,0]])
for x in ['priorE','margin','wab']:
 for y in [2024,2025,2026,2027]:
  a=d[d.year<y];b=d[d.year==y]
  aq=fit(a,'margin','aq');al=fit(a[a.aq==0],x,'bid')
  if y==2027:
   print(x,aq,al)
   continue
  p=expit(aq[0]+aq[1]*b.margin);p=p+(1-p)*expit(al[0]+al[1]*b[x])
  mid=(p>=.2)&(p<=.8)
  print(x,y,len(b),b.bid.sum(),round(p.sum(),2),round(((p-b.bid)**2).mean(),4),mid.sum(),round(p[mid].sum(),2),b.bid[mid].sum())
al=fit(d[d.aq==0],'margin','bid')
zz=al[0]+al[1]*d.margin
weights=1-expit(aq[0]+aq[1]*d.margin)
eligible=sum(major(int(y),t['name']) for y,s in read('confold')['teams'].items() for t in s.values())
for share in (0,np.mean(edge),1):
 gain=(44-36.5)*share*len(d)/eligible
 shift=brentq(lambda k:(weights*(expit(zz+k)-expit(zz))).sum()/4-gain,-2,2)
 print('teams',eligible,'extra',gain,'logit',shift)
for y in (2024,2025,2026):
 a=d[d.year<y];b=d[(d.year==y)&d.team.map(lambda t:conf.get((y,t))=='Big 12')]
 q=fit(a,'margin','aq');r=fit(a[a.aq==0],'margin','bid')
 p=expit(q[0]+q[1]*b.margin);p=p+(1-p)*expit(r[0]+r[1]*b.margin)
 print('Big12',y,len(b),b.bid.sum(),p.sum())
