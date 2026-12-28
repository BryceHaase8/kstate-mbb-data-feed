import pandas as pd,numpy as np
d=pd.read_json('scored.json')
assert len(d)==158 and d.bid.sum()==76
print('group n bids old new Brier_old Brier_new paired95')
for label,r in [('all',d),('Big12',d[d.b12]),('rank40-120',d[d.r.between(40,120)]),('WAB-4:-1',d[d.wab.between(-4,-1)]),*d.groupby('y'),*d.groupby(pd.qcut(d.sos,2,labels=['lighter','stronger']),observed=True)]:
 a=(r.old-r.bid)**2;b=(r.next-r.bid)**2
 print(label,len(r),r.bid.sum(),round(r.old.sum(),1),round(r.next.sum(),1),round(a.mean(),4),round(b.mean(),4),np.round(np.percentile(np.random.default_rng(12).choice(b-a,(5000,len(r))).mean(1),[2.5,97.5]),4))
