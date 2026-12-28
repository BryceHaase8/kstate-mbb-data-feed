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
d['gap']=d.apply(lambda r:r.margin-next(t['adjO']-t['adjD'] for t in db[str(r.year-1)+'full']['teams'].values() if t['rank']==51),axis=1)
assert len(d)==294
d.to_csv('bidAudit/private.csv',index=False)
