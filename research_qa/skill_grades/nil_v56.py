"""Research-only universal forecasts. No publisher writes."""
from nil_stage import Path,sys,load,pd,np,prepare,panel,adjust,games,box,gain,rankdata,zscore
from nil_v51 import features,balance,HistGradientBoostingRegressor
from nil_replay import bounded

def snapshots(past,stock,dirs):
    v=load(stock/'v4_preseason_2027_candidate.json')['byESPNId']
    methods=load(stock/'freshman_preseason_2027_candidate.json')['methodByESPNId']
    ref,prior,cols=prepare(past,v)
    models=[]
    for j in range(5):
        train=ref[ref.index.astype(int)%5!=j]
        model=HistGradientBoostingRegressor(max_iter=120,max_leaf_nodes=9,min_samples_leaf=25,
            l2_regularization=5,random_state=7,early_stopping=False)
        models.append(model.fit(train[cols],train.target))
    for d in dirs:
        folder=d/'public/portal_game_logs_2027'
        day=load(folder/'manifest.json')['latestGameDate']
        data=load(d/'nil.json')
        issued=data['factualGeneratedAt'][:10]
        assert day<=issued and 'calibrated-v55' not in data['release']
        p=data['byESPNId']
        f=features(folder,2027,day)[0].join(prior)
        f=f.loc[[i for i in f.index if p.get(i,{}).get('value')]].copy()
        f['raw']=np.nan
        for j,model in enumerate(models):
            ix=f.index[f.index.astype(int)%5==j]
            f.loc[ix,'raw']=model.predict(f.loc[ix,cols])
        assert np.isfinite(f.raw).all()
        f['stock']=np.log([p[i]['value'] for i in f.index])
        f['active']=[p[i]['status']=='UPDATED' for i in f.index]
        f['band']=np.select([f.mpg<10,f.mpg<20],['low','bench'],default='starter')
        b=f.loc[[i for i in f.index if i in v and p[i].get('preseason')==v[i]]].copy()
        b['balanced']=balance(b,b.raw)
        b['bounded']=bounded(b)
        x=panel(d,prior,methods,b).join(f[['raw','minutes','mpg','band']])
        def source(i):
            if i in b.index:return 'v4'
            a=p[i].get('anchorType')
            if a=='LEGACY_MODEL_PRESEASON_PRESERVED':return 'legacy'
            if a=='FRESHMAN_HS':return 'school' if methods.get(i,'').startswith('UNRANKED') else 'ranked'
            if a=='SITE_UNMODELED_PROVISIONAL_50000':return 'provisional'
            return 'protected'
        x['source']=[source(i) for i in x.index]
        assert set(x.index[x.active])=={i for i,a in p.items() if a['status']=='UPDATED'}
        x['target']=[p[i].get('currentOnly') or 0 for i in x.index]
        rs,_=games(folder,'2026-10-01',day)
        x['recent']=[np.mean([r[9] for r in sorted(rs[i,t],key=lambda r:(r[2],r[1]))[-5:]]) for i,t in x.team.items()]
        print('scored',issued,x.active.sum(),'of',sum(a['status']=='UPDATED' for a in p.values()))
        yield issued,x

POLICIES=['v55','fixed','percent','flex','open','full','hybrid']
def proposals(x):
    # Each player gets an out-of-fold log price. Never substitute a V4 label
    # for an actual preseason price. The provisional group has sparse priors.
    raw=x.raw-np.log(x.stock)
    weight=x.minutes/(x.minutes+200)
    delta=pd.Series(0.,index=x.index)
    for _,g in x[x.active].groupby(['source','band']):
        ix=g.index
        logdiff=raw.loc[ix].clip(-np.log(2),np.log(2)).to_numpy()
        w=weight.loc[ix].to_numpy()/2
        base=g.stock.to_numpy()
        lo,hi=-1.,1.
        for _ in range(45):
            mid=(lo+hi)/2
            diff=base*np.expm1(w*(logdiff-mid))
            if diff.sum()>0:lo=mid
            else:hi=mid
        delta.loc[ix]=diff
    # Preserve evidence rules for sustained role jumps and unranked freshmen.
    # Bound the final adjustment, including the accelerated component.
    fast=x.eligible & x.group.isin(['jump','unranked'])
    school=fast & (x.group=='unranked')
    delta.loc[school]=x.loc[school,'fast']-x.loc[school,'stock']
    jump=fast & (x.group=='jump')
    lift=(x['select']-x.base).clip(lower=0)
    delta.loc[jump]=np.maximum(delta[jump],lift[jump])
    x['signal']=delta
    pct=.10+.10*x.minutes/(x.minutes+200)
    flexible=np.minimum(250000,np.floor(pct*x.stock))
    for name in POLICIES[1:]:
        limit={'fixed':np.minimum(100000,x.stock//10),'percent':x.stock//10,
               'flex':np.minimum(250000,np.floor(pct*x.stock)),
               'hybrid':flexible.where(~fast,np.minimum(500000,x.stock*.75).astype(int)),
               'open':x.stock,'full':np.minimum(250000,np.floor(pct*x.stock))}[name]
        change=delta.copy()
        if name!='full':change.loc[x.source=='provisional']*=.25
        change.loc[(~x.active)|(x.source=='protected')]=0
        x[name+'_hit']=change.abs()>=limit
        x[name+'_proposed']=(x.stock+change.clip(-limit,limit).round().astype(int)).clip(20000,20000000)
    return x

def apply(x,prev=None):
    x=x.copy()
    protected=~x.active | (x.source=='protected')
    for name in POLICIES:
        frame=x.copy()
        prior=None if prev is None else prev.assign(candidate=prev[name])
        if name!='v55':
            frame['select']=frame[name+'_proposed']
            frame['group']='pool-'+frame.source
            if prior is not None:prior['group']='pool-'+prior.source
        x[name]=adjust(frame,prior)
        assert (x.loc[protected,name]==x.loc[protected,'stock']).all()
        assert x[name].sum()==x.stock.sum() and x[name].between(20000,20000000).all()
    return x

def report(x,folder,start,end):
    rs,ts=games(folder,start,end)
    b=x[x.team.isin(ts)].copy()
    y=pd.DataFrame([box(rs[i,t],len(ts[t])) for i,t in b.team.items()],index=b.index)
    for name,g in [('all',b),('jump',b[(b.group=='jump') & b.eligible]),('million',b[b.stock>=1000000]),('low',b[b.minutes<80]),
                   *b[b.active].groupby('source')]:
        if name=='protected' or len(g)<20:continue
        for k in ['production','mpg']:
            a=zscore(rankdata(y.loc[g.index,k]))
            r=[a*zscore(rankdata(g[c])) for c in ['stock']+POLICIES]
            print(start,name,len(g),k,np.round([i.mean() for i in r],5),
                  'hybrid-v55',gain(g,r[-1],r[1]),'hybrid-flex',gain(g,r[-1],r[4]))

def study(frames,folder):
    prev=None
    moves={n:[] for n in POLICIES}
    for day,x in frames:
        if day in ['2026-12-07','2026-12-16']:prev=None
        frame=proposals(x)
        scored=apply(frame,prev)
        if day in ['2026-12-07','2026-12-13']:
            report(scored,folder,day,(pd.Timestamp(day)+pd.Timedelta(days=5)).date().isoformat())
        elif prev is not None:
            ix=prev.index.intersection(scored.index)
            same=ix[(prev.loc[ix,'events']==scored.loc[ix,'events']) & (prev.loc[ix,'stock']==scored.loc[ix,'stock'])
                    & prev.loc[ix,'active'] & scored.loc[ix,'active'] & (prev.loc[ix,'source']==scored.loc[ix,'source'])]
            for n in POLICIES:
                if n!='v55':assert (scored.loc[same,n]==prev.loc[same,n]).all()
                moves[n].extend(abs(scored.loc[ix,n]-prev.loc[ix,n]))
            print('daily',day,len(ix),len(same))
        prev=scored
    preview=apply(frame)
    for n in POLICIES:
        a=np.array(moves[n])
        print('daily moves',n,len(a),np.percentile(a,[95,99,100]).round(),sum(a>100000))
        diff=abs(preview[n]-preview.stock)
        print('launch',n,sum(diff>0),sum(preview[n+'_hit']) if n!='v55' else '-',diff.max(),sum(diff>100000))
    print('active sources',preview[preview.active].source.value_counts().to_dict())
    return preview

if __name__=='__main__':
    past,stock,folder,*dirs=map(Path,sys.argv[1:])
    study(snapshots(past,stock,dirs),folder)
