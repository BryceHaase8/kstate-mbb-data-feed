"""Research comparison only. Same inputs as nil_v56.py."""
from nil_v56 import (Path,sys,np,pd,load,snapshots,proposals,adjust,games,box,
                     zscore,rankdata,gain)
from nil_roles import previous,season,classify

def price(x,prev):
    x=proposals(x)
    x['role']=classify(x)
    x['jump']=x.active & (x.group=='jump') & x.eligible
    x['strong']=x.jump & (x.role=='up') & (x.production>x.old_production) & (x.target>x.stock) & (x.raw>np.log(x.stock))
    x['down']=x.active & x.source.isin(['legacy','v4']) & (x.old_mpg-x.mpg>=5) & (x['last']<=x.old_mpg-4)
    x['proven']=x.down & (x.old_pct>=.75)
    safe=~x.active | (x.source=='protected')
    current=x.hybrid_proposed.copy()
    current.loc[x.jump]=x.loc[x.jump,'select']
    # Both basketball estimates must support upside. Move toward the lower one.
    target=np.minimum(np.exp(x.raw),x.target)
    move=(target-x.stock).clip(0,500000)*x.minutes/(x.minutes+100)
    faster=current.copy()
    faster.loc[x.strong]=np.maximum(current,x.stock+move.round())[x.strong]
    # Compare extra markdown, partial protection and no extra cut for proven players.
    cut=(x.stock-faster).clip(lower=0)
    history=(x.old_pct.fillna(0)-.5).clip(0,.4)/.4
    loss=((x.old_mpg-x.mpg)/x.old_mpg.replace(0,np.nan)).clip(0,1).fillna(0)
    confirmed=x.down & (x.gp>=6) & (x.availability>=.75) & (x.target>0) & (x.target<x.stock) & (x.raw<np.log(x.stock))
    harsh=faster.copy()
    penalty=np.minimum(x.stock*.15*loss,150000)
    harsh.loc[confirmed]=np.maximum(20000,faster-penalty.round())[confirmed]
    soft=faster.copy()
    soft.loc[x.down]=(faster+(.75*cut*history).round())[x.down]
    for k,proposal in [('v55',x['select']),('hybrid',x.hybrid_proposed),('restore',current),
                       ('fast57',faster),('harsh',harsh),('soft',soft)]:
        a=x.copy()
        a['select']=proposal.astype(int)
        prior=None if prev is None else prev.assign(candidate=prev[k])
        if k!='v55':
            a['group']='src-'+a.source
            if prior is not None:prior['group']='src-'+prior.source
        x[k]=adjust(a,prior)
        assert x[k].sum()==x.stock.sum() and (x.loc[safe,k]==x.loc[safe,'stock']).all()
        assert x[k].between(20000,20000000).all()
    # Sensitivity only. Keep the balanced universal base, add only supported
    # incremental upside and prior-production protection. No offset to peers.
    for k,s in [('premium',faster),('premiumSoft',soft)]:
        uplift=(s-current).clip(lower=0).astype(int)
        x[k]=x.restore+uplift
        if prev is not None:
            ix=prev.index.intersection(x.index)
            same=ix[(prev.loc[ix,'events']==x.loc[ix,'events']) &
                    (prev.loc[ix,'stock']==x.loc[ix,'stock']) &
                    (prev.loc[ix,'source']==x.loc[ix,'source']) &
                    (prev.loc[ix,'team']==x.loc[ix,'team']) &
                    prev.loc[ix,'active'] & x.loc[ix,'active']]
            x.loc[same,k]=prev.loc[same,k]
        assert (x.loc[safe,k]==x.loc[safe,'stock']).all() and x[k].between(20000,20000000).all()
    print('pool change %',*[round(100*(x[k].sum()/x.stock.sum()-1),4) for k in ['premium','premiumSoft']])
    return x

keys=['v55','hybrid','restore','fast57','harsh','soft','premium','premiumSoft']
def evaluate(x,folder,start,end):
    rs,ts=games(folder,start,end)
    g=x[x.team.isin(ts)]
    y=pd.DataFrame([box(rs[i,t],len(ts[t])) for i,t in g.team.items()],index=g.index)
    for label,b in [('all',g),('jump',g[g.jump]),('strong',g[g.strong]),('down',g[g.down]),('proven',g[g.proven])]:
        if len(b)<10:continue
        for k in ['production','mpg']:
            s=[zscore(rankdata(y.loc[b.index,k]))*zscore(rankdata(b[col])) for col in keys]
            print(start,label,len(b),k,np.round([i.mean() for i in s],4),
                  'premium-restore',gain(b,s[6],s[2]),'premiumSoft-restore',gain(b,s[7],s[2]))

def run(past,folder,dirs,frames):
    old=previous(past,2027)
    prev=None
    daily={k:[] for k in keys}
    print(keys)
    for d,(day,x) in zip(dirs,frames,strict=True):
        logs=d/'public/portal_game_logs_2027'
        a=season(logs,'2026-10-01',load(logs/'manifest.json')['latestGameDate'])
        x=x.join(a[['last','regular','total','production','gp','availability']]).join(old)
        assert x.total.eq(x.minutes).all()
        if day in ['2026-12-07','2026-12-16']:prev=None
        b=price(x.copy(),prev)
        if day in ['2026-12-07','2026-12-13']:
            evaluate(b,folder,day,(pd.Timestamp(day)+pd.Timedelta(days=5)).date().isoformat())
        elif prev is not None:
            ix=b.index.intersection(prev.index)
            for k in keys:daily[k].extend(abs(b.loc[ix,k]-prev.loc[ix,k]))
        prev=b
    for k,v in daily.items():print('daily',k,len(v),round(np.percentile(v,99)),sum(np.array(v)>100000))
    b=price(x.copy(),None)
    for k in ['strong','down','proven']:
        g=b[b[k]]
        print(k,len(g),g[keys].median().round().to_dict())
    return b

if __name__=='__main__':
    past,stock,folder,*dirs=map(Path,sys.argv[1:])
    run(past,folder,dirs,snapshots(past,stock,dirs))
