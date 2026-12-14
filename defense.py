"""Compare defensive candidates with minutes and offensive projections held fixed."""
import pandas as pd,numpy as np
from sklearn.linear_model import Ridge
d=pd.read_json('defense.json')
for k in ('D','target'):
 train=d[d.year.between(2023,2025)]
 cols='stay so sd destO destD stl blk dr pf prod exposure'.split()
 y=train.avg-train[k]+train.groupby('year')[k].transform('mean')-train.avg
 print(k,Ridge(30,fit_intercept=False).fit(train[cols],y).coef_.round(2))
d['combined']=d.avg-d.stay-.3*d.so-.35*d.sd-.3*d.destO-.9*d.solo-.35*d['prod']-.45*d.exposure
d['split']=d.avg-d.stay-.3*d.so-.35*d.sd-.3*d.destO-1.5*d.stl-.70*d.blk+.25*d.pf-.40*d['prod']-.5*d.exposure
d['contextOnly']=d.old-.2*d.so-.15*d.sd-.15*d.destO+.35*d.destD
d['individualOnly']=d.old+d.split-d.contextOnly
d['eventsOnly']=d.old+.7*d.solo-1.5*d.stl-.70*d.blk+.25*d.pf
d['half']=(d.raw+d.old)*.5
d['pure']=d.avg-d.stay-.55*d.sd-d.solo
assert np.allclose(d.candidate,(d.contextOnly+d.old)/2)
for year,x in d.groupby(d.year.replace({2023:2025,2024:2025})):
 for z in [x,x[x.share>=.5]]:
  print(year,len(z))
  for k in ['old','raw','pure','half','combined','split','contextOnly','individualOnly','eventsOnly','candidate']:
   print(k,*[round(v.abs().mean(),3) for v in [z[k]-z.D,z[k]-z.target,z.offense-z[k]-z.E]],round((z[k]-z.D).mean(),2))
rng=np.random.default_rng(51)
for year,x in d[~d.year.between(2023,2025)].groupby('year'):
 for z in [x,x[x.share>=.5]]:
  ids=rng.integers(len(z),size=(5000,len(z)))
  for k in ['D','target']:
   delta=((z.old-z[k]).abs()-(z.candidate-z[k]).abs()).values
   print(year,len(z),k,round(delta.mean(),3),np.quantile(delta[ids].mean(axis=1),[.025,.975]).round(3))
for z in [d[d.year<2027],d[(d.year<2027)&(d.share>=.5)]]:
 print('complete',len(z),[(k,round(abs(z.old-z[k]).mean(),4),round(abs(z.candidate-z[k]).mean(),4)) for k in ['D','target']])
print(d[d.team=='Kansas State Wildcats'][['year','known','share','D','candidate','old']])
