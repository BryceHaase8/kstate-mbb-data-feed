"""Private replay. Evaluate incremental reach without altering frozen V5.5."""
from nil_stage import (load,Path,sys,prepare,predict,panel,adjust,pd,np,games,box,
                       rankdata,zscore,gain)
from nil_v51 import features,fit,balance
from nil_replay import bounded

def compare(d,v,methods,model,prev):
    ref,prior,cols=model
    day,base=predict(d,v,*model)
    x=panel(d,prior,methods,base)
    x['candidate']=adjust(x,prev)
    prices=load(d/'nil.json')['byESPNId']
    def group(i):
        a=prices[i].get('anchorType')
        if a=='LEGACY_MODEL_PRESEASON_PRESERVED':return 'legacy'
        if a=='FRESHMAN_HS':return 'school' if methods.get(i,'').startswith('UNRANKED') else 'ranked'
        if a=='SITE_UNMODELED_PROVISIONAL_50000':return 'provisional'
        return 'protected'
    x['type']=[group(i) for i in x.index]
    x['changed']=x.candidate!=x.stock
    print(day,'active counts, V55 changes')
    print(x[x.active].groupby('type').changed.agg(['size','sum']))
    logs=d/'public/portal_game_logs_2027'
    f=features(logs,2027,load(logs/'manifest.json')['latestGameDate'])[0].join(prior)
    # Freeze existing V5.5 coverage. Separate pools for previously missed sources.
    extra=x.active & ~x.changed & ~x.index.isin(base.index) & (x.type!='protected')
    g=f.loc[x.index[extra]].copy()
    g['active']=True
    g['stock']=np.log(x.loc[g.index,'stock'])
    g['band']=x.loc[g.index,'type']+np.select([g.mpg<10,g.mpg<20],['-low','-mid'],default='-high')
    raw=pd.Series(index=g.index,dtype=float)
    for fold in range(5):
        test=g[g.index.astype(int)%5==fold]
        train=ref[ref.index.astype(int)%5!=fold]
        raw.loc[test.index]=fit(train,test,cols,'target')
    g['balanced']=balance(g,raw)
    x['broad']=x.candidate
    x.loc[g.index,'broad']=np.rint(np.exp(bounded(g))).astype(int)
    x['expanded']=x.broad.where(x.type!='provisional',x.candidate)
    for k in ['expanded','broad']:
        assert x[k].sum()==x.stock.sum() and (x.loc[~extra,k]==x.loc[~extra,'candidate']).all()
        print(k,'extra changed',sum(x[k]!=x.candidate),'below 20k',sum(x[k]<20000))
    return day,x

def evaluate(x,latest,start,end):
    rs,ts=games(latest,start,end)
    a=x[x.team.isin(ts)].copy()
    y=pd.DataFrame([box(rs[i,t],len(ts[t])) for i,t in a.team.items()],index=a.index)
    for label,b in [('all',a),*a[a.active].groupby('type')]:
        if label=='protected':continue
        for k in ['production','mpg']:
            outcome=zscore(rankdata(y.loc[b.index,k]))
            s=[outcome*zscore(rankdata(b[c])) for c in ['stock','candidate','expanded','broad']]
            print(label,len(b),k,np.round([z.mean() for z in s],5),gain(b,s[3],s[1]),gain(b,s[2],s[1]))

if __name__=='__main__':
    past,stock,latest,*dirs=map(Path,sys.argv[1:])
    v=load(stock/'v4_preseason_2027_candidate.json')['byESPNId']
    methods=load(stock/'freshman_preseason_2027_candidate.json')['methodByESPNId']
    model=prepare(past,v)
    prev=None
    for d in dirs:
        day,x=compare(d,v,methods,model,prev if d==dirs[1] else None)
        if day in ['2026-12-07','2026-12-13']:
            evaluate(x,latest,day,(pd.Timestamp(day)+pd.Timedelta(days=5)).date().isoformat())
            prev=x
