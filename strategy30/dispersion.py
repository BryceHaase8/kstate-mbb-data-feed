import json,sys,numpy as np,collections
d=json.load(open(sys.argv[1]));power=set(open(sys.argv[2]).read().split())
def unique(s):
 a=collections.defaultdict(list)
 for k,v in s['people'].items():
  i,t=k.split(':');a[i].append((t,v))
 return {k:v[0] for k,v in a.items() if len(v)==1}
rows=[];n=0
for y in [2024,2025,2026]:
 a,b=d[str(y-1)],d[str(y)];later=unique(b)
 for i,(t,p) in unique(a).items():
  if p['min']<int(sys.argv[3]):continue
  n+=1
  if i not in later:continue
  u,q=later[i]
  if u not in a['teams']:continue
  prior=p['o']+p['d']
  rows.append([y,q['o']+q['d'],t!=u,u in power,t in power,prior,p['mpg'],p['min'],p['soloO'],p['soloD'],a['teams'][t]['adjO'],a['teams'][t]['adjD'],a['teams'][u]['adjO'],a['teams'][u]['adjD']])
r=np.array(rows);X=np.c_[np.ones(len(r)),r[:,2:]];out=dict(eligible=n,matched=len(r))
for y in [2025,2026]:
 tr=r[:,0]<y;z=r[:,0]==y
 pred=X[z]@np.linalg.lstsq(X[tr],r[tr,1],rcond=None)[0]
 err=r[z,1]-pred
 group,high,src,prior,mpg=r[z,2:7].T
 def stats(i):
  e=err[i]
  if len(e)<2:return dict(n=len(e))
  return dict(n=len(e),sd=round(float(e.std(ddof=1)),3),bias=round(float(e.mean()),3),mad=round(float(np.median(abs(e))),3))
 out[y]={}
 for name,i in [('all',group>=0),('power',high==1),('15to25',(mpg>=15)&(mpg<25)),('30plus',mpg>=30),('topPrior',prior>=np.quantile(prior,.9))]:
  out[y][name]=[stats(i&(group==k)) for k in (0,1)]
 out[y]['up']=stats((high==1)&(src==0))
 out[y]['lateral']=stats((high==1)&(src==1)&(group==1))
 out[y]['topForecast']=stats(pred>=np.quantile(pred,.9))
print(json.dumps(out,indent=2,allow_nan=False))
