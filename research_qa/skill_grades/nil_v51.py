"""Research only. Run with the same four directory arguments as nil_pilot.py."""
from nil_pilot import (Path,sys,load,games,box,context,Counter,np,pd,GroupKFold,
                       HistGradientBoostingRegressor,spearmanr,profile,sy)
from scipy.stats import rankdata

def features(folder,year,end):
    rs,ts=games(folder,f'{year-1}-10-01',end)
    ctx=context(ts)
    count=Counter(i for i,t in rs)
    # Paired teams only. Remove the direct series from opponent scoring splits.
    scores={(r[3],r[1]):(r[6],r[7]) for rows in rs.values() for r in rows}
    games_by_team={t:{g:o for g,(o,m) in q.items() if g in ts.get(o,{})} for t,q in ts.items()}
    avg=np.mean([scores[t,g][0] for t,q in games_by_team.items() for g in q if (t,g) in scores])
    match={}
    for t,q in games_by_team.items():
        for o in set(q.values()):
            vals=[scores[o,g] for g,s in games_by_team[o].items() if s!=t and (o,g) in scores]
            match[t,o]=sum((np.array(v)-avg for v in vals),np.zeros(2))/(len(vals)+5)
    data=[]
    for (i,t),rows in rs.items():
        if count[i]!=1:continue
        b=box(rows,len(ts[t]))
        mins=sum(r[9] for r in rows)
        opp=sum((r[9]*match.get((t,r[4]),np.zeros(2)) for r in rows),np.zeros(2))/mins
        hard=[r for r in rows if (t,r[4]) in match and np.subtract(*match[t,r[4]])>=5]
        h=box(hard,1)
        d=dict(id=i,team=t,minutes=mins,**b,**ctx[t],oppO=opp[0],oppD=-opp[1],
               hardShare=h['mpg']/mins,hardLift=(h['production']-b['production']/b['mpg']*h['mpg'])*40/(160+h['mpg']))
        for k in 'att ast to orb drb stl blk fta fga three'.split():
            d[k+'40']=40*b[k]/b['mpg']
        data.append(d)
    return pd.DataFrame(data).set_index('id'),ctx

def fit(a,b,cols,y):
    model=HistGradientBoostingRegressor(max_iter=120,max_leaf_nodes=9,min_samples_leaf=25,
        l2_regularization=5,random_state=7,early_stopping=False)
    return model.fit(a[cols],a[y]).predict(b[cols])

def report(y,p):
    return round(spearmanr(y,p).statistic,4),round(np.mean(abs(y-p)),4)

def gain(df,a,b):
    tab=pd.DataFrame({'diff':a-b,'n':1},index=df.index).groupby(df.team).sum().values
    draws=tab[np.random.default_rng(73).integers(len(tab),size=(2000,len(tab)))].sum(axis=1)
    return np.round(np.percentile(draws[:,0]/draws[:,1],[2.5,97.5]),4)

def transfer(full,spec):
    samples=[]
    for year in range(2023,2026):
        a,ctx=full[year]
        b=full[year+1][0].add_prefix('next_')
        m=a.join(b,how='inner')
        m=m[(m.minutes>=300)&(m.team!=m.next_team)&m.next_team.isin(ctx)].copy()
        m['destination']=m.next_team.map({k:v['strength'] for k,v in ctx.items()})
        m['gap']=m.destination-m.strength
        samples.append(m)
    test=samples[-1]
    train=pd.concat(samples[:-1])
    train=train[~train.index.isin(test.index)]
    up=test.gap>=5
    print('transfer train, test, up',len(train),len(test),up.sum())
    for y in ['next_mpg','next_production']:
        for name,c in {**spec,'destination':spec['match']+['destination','gap'],
                       'noMatch':spec['schedule']+['destination','gap']}.items():
            p=fit(train,test,c,y)
            print(y,name,report(test[y],p),report(test[y][up],p[up]))
            if name=='destination':err=abs(test[y]-p)
            if name=='noMatch':print('match MAE delta',gain(test,err,abs(test[y]-p)))
    stable=test[up&(test.next_minutes>=300)]
    for k in ['mpg','production','att40','ast40','orb40','blk40','ts']:
        g=test[up] if k in ['mpg','production'] else stable
        print(k,'medians',round(g[k].median(),3),round(g['next_'+k].median(),3))
    print('stability',len(stable),{k:round(float(spearmanr(stable[k],stable['next_'+k]).statistic),3)
        for k in test if k.endswith('40') and not k.startswith('next_') or k=='ts'})

def balance(df,raw):
    # One pool per playing-time band. Freeze all non-updated prices.
    delta=pd.Series(0.,index=df.index)
    w=df.minutes/(df.minutes+200)
    for _,g in df[df.active].groupby('band'):
        ix=g.index
        lo,hi=-np.log(2),np.log(2)
        for _ in range(45):
            mid=(lo+hi)/2
            shift=w[ix]*(np.clip(raw[ix]-g.stock,-np.log(2),np.log(2))-mid)/2
            if np.exp(g.stock+shift).sum()>np.exp(g.stock).sum():lo=mid
            else:hi=mid
        assert np.isclose(np.exp(g.stock+shift).sum(),np.exp(g.stock).sum(),rtol=1e-10)
        delta.loc[ix]=shift
    return df.stock+delta

def main(past,stock,inputs,latest):
    v=load(stock/'v4_preseason_2027_candidate.json')['byESPNId']
    full={y:features(past,y,f'{y}-05-01') for y in range(2023,2027)}
    base=list(box([[0]*25],1))
    spec={'box':base,'team':base+['strength'],'schedule':base+['strength','schedule']}
    spec['match']=spec['schedule']+['oppO','oppD','hardShare','hardLift']
    transfer(full,spec)
    def frame(folder,y):
        x=features(folder,y,f'{y-1}-12-12')[0]
        return x[x.index.isin(v)].join(full[y-1][0].add_prefix('prior_'))
    ref=frame(past,2026)
    ref['target']=np.log(ref.index.map(v).astype(float))
    prior=['prior_'+k for k in spec['schedule']]
    spec['prior']=spec['schedule']+prior
    spec['detail']=spec['match']+prior
    print('V4',len(ref))
    for name,c in spec.items():
        p=np.zeros(len(ref))
        for tr,te in GroupKFold(5).split(ref,groups=ref.team):
            p[te]=fit(ref.iloc[tr],ref.iloc[te],c,'target')
        print(name,report(np.exp(ref.target),np.exp(p)))
    d=inputs/'test'
    x=frame(d/'public/portal_game_logs_2027',2027)
    prices=load(d/'nil.json')['byESPNId']
    roster=load(d/'roster.json')
    roles=load(d/'roles12.json')
    info={}
    for r in roster['players']:
        i,_,t,*_=r
        if i not in x.index or roster['teams'][t]!=x.at[i,'team']:continue
        q=prices.get(i,{})
        if not q.get('value') or q.get('preseason')!=v[i]:continue
        stats=roles[i+':'+t]
        assert abs(stats['min']-x.at[i,'minutes'])<.01
        info[i]=dict(stock=np.log(q['value']),opening=np.log(v[i]),active=q['status']=='UPDATED',
                     role=profile(r,stats)['position'],**{'s_'+k:40*stats.get(k,0)/(stats['min']+80) for k in sy})
    x=x.join(pd.DataFrame(info).T,how='inner').infer_objects()
    x['band']=pd.cut(x.mpg,[0,10,20,np.inf],labels=['limited','bench','regular'],right=False).astype(str)
    x['tier']=np.select([x.opening<np.log(100000),x.opening<np.log(500000)],['low','mid'],default='high')
    for key in ['prior','detail']:
        raw=pd.Series(index=x.index,dtype=float)
        for _,te in GroupKFold(5).split(x,groups=x.team):
            held=x.iloc[te]
            raw.loc[held.index]=fit(ref[~ref.index.isin(held.index)],held,spec[key],'target')
        x[key]=balance(x,raw)
    print('priced, active, total ratio',len(x),x.active.sum(),np.exp(x.detail).sum()/np.exp(x.stock).sum())
    for day,end in [('2026-12-13','2026-12-15'),('2026-12-15','2026-12-18'),('2026-12-13','2026-12-18')]:
        future,ft=games(latest,day,end)
        b=x[x.team.isin(ft)].copy()
        y=pd.Series({i:box(future[i,t],len(ft[t]))['production'] for i,t in b.team.items()})
        def scores(g):
            return [round(float(spearmanr(y[g.index],g[k]).statistic),3) for k in ['opening','stock','prior','detail']]
        print(day,end,len(b),scores(b))
        if day!='2026-12-13' or end!='2026-12-18':continue
        from scipy.stats import zscore
        z=lambda v:zscore(rankdata(v))
        print('rank gain',gain(b,z(y)*z(b.detail),z(y)*z(b.stock)))
        print('extra detail gain',gain(b,z(y)*z(b.detail),z(y)*z(b.prior)))
        for key in ['band','tier','role']:
            for name,g in b.groupby(key):
                if len(g)>30:print(name,len(g),scores(g),round(np.exp(g.stock).median()),round(np.exp(g.detail).median()))
        # Exploratory held-school test of incremental contemporary action data.
        b['future']=y
        b['handlerPassing']=b.s_handlerPass*b.ast
        b['movementVolume']=b.s_offScreen*b.att
        b['rollPressure']=b.s_roll*b.fta
        b['creation']=b.s_iso+b.s_drive+b.s_handler
        targeted=['handlerPassing','movementVolume','rollPressure','creation']
        for cols in [spec['prior']+['stock','opening'],spec['detail']+['stock','opening'],
                     spec['detail']+['stock','opening']+targeted,
                     spec['detail']+['stock','opening']+['s_'+k for k in sy]]:
            pred=np.zeros(len(b))
            for tr,te in GroupKFold(5).split(b,groups=b.team):
                pred[te]=fit(b.iloc[tr],b.iloc[te],cols,'future')
            print('production',len(cols),report(y,pred))
            for key in ['tier','role','band']:
                print(key,abs(y-pred).groupby(b[key]).mean().round(3).to_dict())
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
