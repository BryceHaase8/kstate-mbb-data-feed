"""Offline V5.3. Same arguments as nil_replay. No player outputs or feed writes."""
from nil_replay import prepare,predict,load,games,box,Path,sys,pd,np,gain,rankdata,zscore
from collections import Counter

def panel(d, prior, methods, base):
    folder=d/'public/portal_game_logs_2027'
    rs,ts=games(folder,'2026-10-01',load(folder/'manifest.json')['latestGameDate'])
    price=load(d/'nil.json')['byESPNId']
    count=Counter(i for i,t in rs)
    out=[]
    for (i,t),rows in rs.items():
        p=price.get(i,{})
        if count[i]!=1 or not p.get('value'):continue
        rows=sorted(rows,key=lambda r:(r[2],r[1]))
        minutes=sum(r[9] for r in rows)
        mpg=minutes/len(ts[t])
        anchor=p.get('anchorType')
        active=p['status']=='UPDATED'
        group='other'
        if anchor=='FRESHMAN_HS' and methods.get(i)=='UNRANKED_SCHOOL_PRIOR_2026':
            group='unranked'
        elif anchor=='SITE_UNMODELED_PROVISIONAL_50000' and i not in prior.index:
            group='provisional'
        elif (anchor in ('LEGACY_MODEL_PRESEASON_PRESERVED','V4_OR_ARCHIVED_ESPN')
              and i in prior.index and prior.at[i,'prior_mpg']<=10
              and mpg-prior.at[i,'prior_mpg']>=8):
            group='jump'
        stock=p['value']
        start=round(np.exp(base.at[i,'bounded'])) if i in base.index else stock
        target=p.get('currentOnly') or 0
        eligible=(active and group!='other' and target>0 and len(rows)>=6
                  and minutes>=100 and mpg>=12 and sum(r[9]>=12 for r in rows[-5:])>=3)
        fast=start
        if eligible:
            weight=minutes/(minutes+160)
            fast=round(start*np.exp(weight*np.clip(np.log(target/start),-np.log(2),np.log(2))))
        # For uncertain non-freshman groups require a sustained larger role for upside.
        role=min(mpg,np.mean([r[9] for r in rows[-5:]]))
        select=fast if group=='unranked' else round(start+max(0,fast-start)*np.clip((role-15)/10,0,1))
        out.append(dict(select=select,id=i,team=t,stock=stock,base=start,fast=fast,
                        full=target if eligible else start,group=group,active=active,
                        eligible=eligible,events=frozenset(r[1] for r in rows)))
    return pd.DataFrame(out).set_index('id')

def carry(x,prev):
    x['stable']=x.fast
    x['choice']=x['select']
    if prev is not None:
        common=x.index.intersection(prev.index)
        keep=[i for i in common if x.at[i,'active'] and prev.at[i,'active']
              and x.at[i,'team']==prev.at[i,'team'] and x.at[i,'events']==prev.at[i,'events']
              and x.at[i,'stock']==prev.at[i,'stock']]
        x.loc[keep,'stable']=prev.loc[keep,'stable']
        x.loc[keep,'choice']=prev.loc[keep,'choice']
        assert x.loc[keep,'choice'].equals(prev.loc[keep,'choice'])
        assert x.loc[keep,'stable'].equals(prev.loc[keep,'stable'])
        print('carry',len(keep),'pre max',abs(x.loc[keep,'fast']-prev.loc[keep,'stable']).max(),
              'net',sum(x.stable-x.fast))
    assert (x.loc[~x.active,'stable']==x.loc[~x.active,'stock']).all()
    assert (x.loc[~x.active,'choice']==x.loc[~x.active,'stock']).all()
    print('select net',sum(x.choice-x.stock),'pct',round(100*(x.choice.sum()/x.stock.sum()-1),3))
    print('pool',len(x),'net',sum(x.stable-x.stock),'pct',round(100*(x.stable.sum()/x.stock.sum()-1),3))
    print(x[x.eligible].groupby('group').agg(n=('fast','size'),live=('stock','median'),candidate=('fast','median')).to_string())

def evaluate(x,folder,start,end):
    rs,ts=games(folder,start,end)
    b=x[x.team.isin(ts)].copy()
    b['outcome']=[box(rs[i,t],len(ts[t]))['production'] for i,t in b.team.items()]
    b['minutes']=[box(rs[i,t],len(ts[t]))['mpg'] for i,t in b.team.items()]
    for name,g in [('all',b),('eligible',b[b.eligible]),*b[b.eligible].groupby('group')]:
        if len(g)<10:continue
        for k in ['outcome','minutes']:
            y=zscore(rankdata(g[k]))
            a=[y*zscore(rankdata(g[c])) for c in ['stock','base','stable','full','choice']]
            print(name,k,len(g),np.round([r.mean() for r in a],3),gain(g,a[2],a[1]),gain(g,a[4],a[1]))

if __name__=='__main__':
    past,stock,outcomes,*dirs=map(Path,sys.argv[1:])
    v=load(stock/'v4_preseason_2027_candidate.json')['byESPNId']
    methods=load(stock/'freshman_preseason_2027_candidate.json')['methodByESPNId']
    model=prepare(past,v)
    prev=None
    for d in dirs:
        day,base=predict(d,v,*model)
        x=panel(d,model[1],methods,base)
        carry(x,prev)
        end=(pd.Timestamp(day)+pd.Timedelta(days=5)).date().isoformat()
        if end<=load(outcomes/'manifest.json')['latestGameDate']:evaluate(x,outcomes,day,end)
        else:print('pending',end)
        prev=x
