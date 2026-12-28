import json,glob,numpy as np,pandas as pd
from sklearn.linear_model import LogisticRegression
from scipy.special import expit
C=json.load(open('now60/public/research_team_context.json'))['teams']
teams={int(y):{v['name']:int(i) for i,v in m.items()} for y,m in C.items()}
games={}
for f in glob.glob('past/games*.json'):
 for rows in json.load(open(f))['players'].values():
  for r in rows:
   y,g,date,t,u,site,sc,ag=r[:8]
   if y not in (2025,2026) or date>str(y)+'-02-28' or t not in teams[y] or u not in teams[y] or sc==ag:continue
   games[g,t]=[y,g,teams[y][t],teams[y][u],{'home':1,'away':-1}.get(site,0),int(sc>ag)]
G=pd.DataFrame(games.values(),columns=['yr','game','t','u','site','win'])
data=[]
from test import h,report
for y in (2025,2026):
 b=h[h.year==y].copy()
 b.index=pd.read_csv(f'rosterV2/rank{y}.csv').t
 m=b.margin
 g=G[G.yr==y].copy()
 g['gap']=g.t.map(m)-g.u.map(m);g=g.dropna()
 if y==2025:game=LogisticRegression(fit_intercept=False).fit(g[['gap','site']].values,g.win)
 g['p']=game.predict_proba(g[['gap','site']].values)[:,1]
 g['bubble']=game.predict_proba(np.c_[m.nlargest(51).min()-g.u.map(m),g.site])[:,1]
 s=g.groupby('t')[['p','bubble','win']].sum()
 assert abs(s.p-s.bubble-b.wab).max()<.0001
 b['real']=s.win-s.bubble
 if y==2025:
  fit=LogisticRegression().fit(b[['real','power']].values,b.bid)
  direct=LogisticRegression().fit(b[['wab','power']],b.bid)
  margin=LogisticRegression().fit(b[['margin','power']],b.bid)
 else:
  def prob(r):
   pmf=np.array([1.])
   for p in g[g.t==r.name].p:pmf=np.convolve(pmf,[1-p,p])
   return pmf@expit(fit.intercept_[0]+fit.coef_[0,0]*(np.arange(len(pmf))-s.loc[r.name,'bubble'])+fit.coef_[0,1]*r.power)
  b['pgap']=b.apply(prob,axis=1)
  b['pwab']=direct.predict_proba(b[['wab','power']])[:,1]
  b['pmargin']=margin.predict_proba(b[['margin','power']])[:,1]
  q=b[b.power==1];print('gap below = distribution');report(q);report(q[q['rank'].between(40,120)])
