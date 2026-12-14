"""Historical field membership benchmark only. Run after defense.cjs and team.cjs."""
import pandas as pd
from sklearn.linear_model import LogisticRegression
d=pd.read_json('team-replay.json').merge(pd.read_json('defense.json')[['team','year','offense','candidate']],on=['team','year'],validate='1:1')
d['margin']=d.offense-d.candidate
for year in (2024,2025,2026):
 a=d[d.year<year]
 b=d[d.year==year]
 for col in ['priorE','margin','wabFreq']:
  if col=='wabFreq' and year!=2026: continue
  p=b[col] if col=='wabFreq' else LogisticRegression().fit(a[[col]],a.bid).predict_proba(b[[col]])[:,1]
  assert min(p)>=0 and max(p)<=1
  print(year,col,len(b),b.bid.sum(),round(sum(p),1),round(((p-b.bid)**2).mean(),4))
  if col=='margin':
   for lo,hi in [(0,.2),(.2,.5),(.5,.8),(.8,1)]:
    m=(p>=lo)&(p<hi)
    if m.any(): print(lo,m.sum(),round(p[m].mean(),2),round(b.bid[m].mean(),2))
