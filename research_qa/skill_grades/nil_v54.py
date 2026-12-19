"""Offline comparison. Prepend class evidence and advanced roster to V5.3 arguments."""
from nil_v53 import (Path,sys,load,prepare,predict,panel,carry,games,box,
                     pd,np,rankdata,zscore,gain)

def history(past):
    seen=set()
    for f in past.glob('games_*.json'):
        for i,rows in load(f)['players'].items():
            if any(2023<=r[0]<=2026 and r[9]>0 for r in rows):
                seen.add(i)
    return seen

def calibrate(x,prev):
    # Control group retains current live prices, not opening placeholders.
    x['hold']=x.choice.where(x.group!='provisional',x.stock)
    x['neutral']=x.hold
    free=x.active & (x.group!='provisional')
    locked=[]
    if prev is not None:
        locked=[i for i in x.index.intersection(prev.index) if free[i] and prev.at[i,'active']
                and x.at[i,'team']==prev.at[i,'team'] and x.at[i,'events']==prev.at[i,'events']
                and x.at[i,'stock']==prev.at[i,'stock'] and x.at[i,'group']==prev.at[i,'group']]
        x.loc[locked,'neutral']=prev.loc[locked,'neutral']
        free.loc[locked]=False
    ix=x.index[free & (x['neutral']!=x.stock)]
    amount=x.stock.sum()-x.neutral.sum()
    if amount:
        if not len(ix):raise ValueError('No movable estimates')
        prices=x.loc[ix,'neutral']
        scale=1+amount/prices.sum()
        if scale<=0:raise ValueError('Infeasible pool')
        ideal=prices*scale
        out=np.floor(ideal).astype('int64')
        left=int(prices.sum()+amount-out.sum())
        out.loc[(ideal-out).sort_index().nlargest(left).index]+=1
        x.loc[ix,'neutral']=out
    assert x.neutral.sum()==x.stock.sum() and (x.neutral>0).all()
    assert (x.neutral[~x.active | (x.group=='provisional')]==x.stock[~x.active | (x.group=='provisional')]).all()
    if locked:assert x.loc[locked,'neutral'].equals(prev.loc[locked,'neutral'])
    print('net',[(k,int((x[k]-x.stock).sum())) for k in ['choice','hold','neutral']],
          'locked',len(locked),'free',len(ix),'max correction pct',round(100*abs(x.neutral/x.hold-1).max(),3))

def score(x,folder,start,end):
    rs,ts=games(folder,start,end)
    b=x[x.team.isin(ts)].copy()
    assert len(b)
    b['y']=[box(rs[i,t],len(ts[t]))['production'] for i,t in b.team.items()]
    g=b[b.eligible & (b.group=='provisional')]
    for label,a in [('all',b),('eligible',b[b.eligible]),('provisional',g),*g.groupby('prior')]:
        if len(a)<20:continue
        y=zscore(rankdata(a.y))
        r=[y*zscore(rankdata(a[k])) for k in ['stock','choice','hold','neutral']]
        print(label,len(a),np.round([v.mean() for v in r],4),'hold-choice',gain(a,r[2],r[1]))

def run(classes,roster,past,stock,outcomes,*dirs):
    seen=history(past)
    c=load(classes)['players']
    teams=load(roster)['teams']
    v=load(stock/'v4_preseason_2027_candidate.json')['byESPNId']
    methods=load(stock/'freshman_preseason_2027_candidate.json')['methodByESPNId']
    model=prepare(past,v)
    prev=None
    for d in dirs:
        day,base=predict(d,v,*model)
        x=panel(d,model[1],methods,base)
        carry(x,prev)
        calibrate(x,prev)
        # Descriptive only. Class is from Dec 12 and never influences forecasts.
        def label(i):
            if i in seen:return 'previous DI'
            if i not in c or teams.get(c[i][1])!=x.at[i,'team']:return 'unknown'
            return {'FR':'FR','SO':'SO','JR':'JR/SR','SR':'JR/SR'}.get(c[i][0],'unknown')
        x['prior']=[label(i) for i in x.index]
        print('provisional mix',x.loc[(x.group=='provisional')&x.eligible,'prior'].value_counts().to_dict())
        end=(pd.Timestamp(day)+pd.Timedelta(days=5)).date().isoformat()
        if load(outcomes/'manifest.json')['latestGameDate']>=end:score(x,outcomes,day,end)
        else:print('pending',end)
        prev=x
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
