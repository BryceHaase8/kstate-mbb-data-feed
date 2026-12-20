"""Offline role persistence checks. No dollar labels required."""
from nil_v56 import games,box,Path,pd,np,sys
from collections import Counter

def season(folder,lo,hi):
    rows,teams=games(folder,lo,hi)
    counts=Counter(i for i,t in rows)
    data=[]
    for (i,t),r in rows.items():
        if counts[i]!=1:continue
        a=box(r,len(teams[t]))
        recent=sorted(r,key=lambda v:(v[2],v[1]))[-5:]
        data.append(dict(id=i,school=t,total=sum(v[9] for v in r),
                         last=np.mean([v[9] for v in recent]),
                         regular=sum(v[9]>=18 for v in recent),**a))
    return pd.DataFrame(data).set_index('id')

def classify(a):
    # Strength of previous production is relative to all single-team players.
    up=(a.old_mpg<=10)&(a.mpg-a.old_mpg>=8)&(a.mpg>=18)&(a['last']>=18)&(a.regular>=3)&(a.total>=180)
    down=(a.old_mpg-a.mpg>=6)&(a['last']<=a.old_mpg-4)&(a.gp>=6)&(a.availability>=.75)
    return pd.Series(np.select([up,down & (a.old_pct>=.75),down],['up','proven','decline'],default='other'),index=a.index)

def previous(folder,y):
    b=season(folder,f'{y-2}-10-01',f'{y-1}-05-01')
    b['pct']=b.production.rank(pct=True)
    return b.add_prefix('old_')

def historical(past):
    out=[]
    for y in (2024,2025,2026):
        a=season(past,f'{y-1}-10-01',f'{y-1}-12-19').join(previous(past,y),how='inner')
        a['role']=classify(a)
        rs,ts=games(past,f'{y-1}-12-19',f'{y}-05-01')
        a=a[(a.role!='other')&a.school.isin(ts)].copy()
        b=pd.DataFrame([box(rs[i,t],len(ts[t])) for i,t in a.school.items()],index=a.index)
        a['future']=b.mpg
        a['futureGS']=b.production
        a['recover']=b.mpg>=a.mpg+5
        a['sustain']=b.mpg>=18
        a['year']=y
        out.append(a)
    z=pd.concat(out)
    print(z.groupby(['year','role']).size())
    for k,g in z.groupby('role'):
        print(k,len(g),g[['old_mpg','mpg','future','old_production','production','futureGS']].median().round(2).to_dict(),g.recover.mean(),g.sustain.mean())
    # Compare declines in similar current minutes and production tiers.
    z=z[z.role!='up'].copy()
    z['tier']=z.mpg//4
    z['score']=z.production//3
    counts=z.groupby(['year','tier','score','role']).size().unstack().dropna()
    keys=counts.index
    means=z.groupby(['year','tier','score','role'])[['future','futureGS','recover']].mean().unstack().loc[keys]
    w=counts.min(axis=1)
    print('overlap counts',counts.sum().to_dict())
    for key in ['future','futureGS','recover']:
        print(key,means[key].mul(w,axis=0).sum()/w.sum())
if __name__=='__main__':historical(Path(sys.argv[1]))
