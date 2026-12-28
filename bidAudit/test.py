import pandas as pd,numpy as np,json
from sklearn.linear_model import LogisticRegression
from scipy.special import expit
def fit(a,x,b):
 def pred(t,k):
  m=LogisticRegression().fit(t[[x]],t[k])
  return m.predict_proba(b[[x]])[:,1]
 p=pred(a,'aq')
 return p+(1-p)*pred(a[a.aq==0],'bid')
def report(b):
 print('n actual',len(b),b.bid.sum())
 for x in ['margin','gap','wab']:
  p=b['p'+x];e=(p-b.bid)**2
  diff=e-(b.pmargin-b.bid)**2
  print(x,round(p.sum(),2),round(e.mean(),4),np.round(np.percentile(np.random.default_rng(7).choice(diff,(5000,len(b))).mean(1),[2.5,97.5]),4))
d=pd.read_csv('bidAudit/private.csv')
demo=pd.DataFrame(dict(margin=[9.63],gap=[9.63-14.41153],wab=[-2.63]))
for x in ['margin','gap','wab']:
 for y in range(2024,2027):
  d.loc[d.year==y,'p'+x]=fit(d[d.year<y],x,d[d.year==y])
 print(x,fit(d,x,demo))
b=d[d.year>2023];report(b)
report(b[b.pmargin.between(.2,.8)])
report(b[b.wab.between(-4,-1)])
h=pd.read_csv('publish/scripts/roster_rc/history.csv')
h['rank']=h.groupby('year').margin.rank(ascending=False)
h['gap']=h.margin-h.groupby('year').margin.transform(lambda m:m.nlargest(51).min())
for y in (2025,2026):
 r=pd.read_csv(f'rosterV2/rank{y}.csv')
 c=json.load(open('now60/public/research_team_context.json'))['teams'][str(y)]
 assert np.allclose(h[h.year==y].margin,r.po+r.pd,atol=.000001)
 h.loc[h.year==y,'power']=[int(c[str(i)]['conference'] in ['ACC','Big Ten','Big 12','Big East','SEC']) for i in r.t]
for x in ['margin','gap','wab']:
 h['p'+x]=LogisticRegression().fit(h[h.year==2025][[x,'power']],h[h.year==2025].bid).predict_proba(h[[x,'power']])[:,1]
q=h[(h.year==2026)&(h.power==1)]
report(q)
report(q[q['rank'].between(40,120)])
for lo,hi in [(40,120),(80,100)]:
 t=h[(h.power==1)&h['rank'].between(lo,hi)]
 print(lo,len(t),t.bid.sum())
for x in ['margin','gap','wab']:
 h['p'+x]=fit(d[d.year<2026],x,h)
q=h[(h.year==2026)&(h.power==1)]
report(q);report(q[q['rank'].between(40,120)])
print('season counts',h[(h.power==1)&h['rank'].between(80,100)].groupby('year').bid.agg(['size','sum']))
