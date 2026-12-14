"""Forward-only team replay with a matched additive comparison."""
import pandas as pd
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
x=pd.read_json('defense.json')
x['O']=x.D+x.E
assert x[['spacing','handlers','cover','glass']].apply(lambda s:s.between(0,40)).all().all()
for endpoint,base,counts,pairs in [('O','offense',['pass','shoot'],['spacing','handlers']),('D','candidate',['block','board','steal'],['cover','glass'])]:
 x['error']=x[endpoint]-x[base]
 controls=['offense','candidate','prior','share','known']
 out=[]
 for year in range(2024,2028):
  train=x[x.year<year]
  test=x[x.year==year].copy()
  test['original']=test.error.abs()
  for k,features in [('control',controls),('add',controls+counts),('both',controls+counts+pairs)]:
   m=make_pipeline(StandardScaler(),Ridge(alpha=100)).fit(train[features],train.error)
   test[k]=abs(test.error-m.predict(test[features]))
  out.append(test)
 z=pd.concat(out)
 print(endpoint,z.groupby('year')[['original','control','add','both']].mean().round(4))
 for name,r in [('full',z[z.year<2027]),('transfer',z[(z.year<2027)&(z.share>=.5)]),('partial',z[z.year==2027])]:
  g=(r['add']-r['both']).groupby(r.team).agg(['sum','size']).to_numpy()
  rng=np.random.default_rng(1729)
  boot=g[rng.integers(len(g),size=(3000,len(g)))].sum(axis=1)
  print(name,len(r),r[['original','add','both']].mean().values.round(4),np.quantile(boot[:,0]/boot[:,1],[.025,.975]).round(4))
