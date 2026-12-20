"""Three separate Stock Watch estimates. Offline, aggregate reporting only."""
from nil_v51 import features,fit,box,load,sys,Path,np,pd,gain,games
from nil_v56 import snapshots
from nil_v57 import price
from nil_roles import previous,season
from profile_v4 import profile
from scipy.stats import rankdata,zscore

BASE=list(box([[0]*25],1))+['strength','schedule']
DETAIL=BASE+['oppO','oppD','hardShare','hardLift']

def forecast(train,test,v,cols):
    a=train.loc[train.index.isin(v)].copy()
    a['label']=np.log(a.index.map(v).astype(float))
    out=pd.Series(index=test.index,dtype=float)
    for j in range(5):
        tr=a[a.index.astype(int)%5!=j]
        b=test[test.index.astype(int)%5==j]
        assert not len(tr.index.intersection(b.index))
        out.loc[b.index]=np.exp(fit(tr,b,cols,'label'))
    assert np.isfinite(out).all()
    return out

def historical(past,v):
    seasons=[features(past,y,f'{y}-05-01')[0] for y in [2026,2025,2024]]
    allrows=[]
    for j,frame in enumerate(seasons):
        f=frame[frame.minutes>=100].copy()
        f['price']=forecast(seasons[0],f,v,DETAIL)
        f['weight']=.65**j*f.minutes/(f.minutes+300)
        allrows.append(f[['price','weight']])
    a=pd.concat(allrows)
    hist=(np.log(a.price)*a.weight).groupby(level=0).sum()/a.weight.groupby(level=0).sum()
    return pd.DataFrame(dict(history=np.exp(hist),reliability=a.weight.groupby(level=0).sum().clip(upper=1)))

def regress(f):
    # Recompute shooting-derived box features with a season-wide prior of 50 threes.
    a=f.copy()
    n=a.gp/a.availability
    rate=(a.three*n).sum()/(a.att*n).sum()
    post=(a.three*n+50*rate)/(a.att*n+50)
    diff=a.att*post-a.three
    a['three']+=diff
    a['pts']+=3*diff
    a['fg']+=diff
    a['production']+=3.4*diff
    a['ts']=(a.pts*n+11)/(2*((a.fga+.44*a.fta)*n+10))
    a['per40']=40*a.production*n/(a.minutes+80)
    a['posterior']=post
    return a

def signals(x,d,past,v,h,train=None):
    folder=d/'public/portal_game_logs_2027'
    day=load(folder/'manifest.json')['latestGameDate']
    if train is None:
        train=features(past,2026,'2025-12-'+day[-2:])[0]
    now=features(folder,2027,day)[0]
    reg=regress(now)
    a=x.join(h)
    a['basic']=forecast(train,now,v,BASE)
    a['match']=forecast(train,now,v,DETAIL)
    a['regressed']=forecast(regress(train),reg,v,BASE)
    a['posterior']=reg.posterior
    a['current']=np.sqrt(a.basic*a.match)
    a['shoot']=np.sqrt(a.basic*a.regressed)
    a['att40']=now.att40
    p=load(d/'nil.json')['byESPNId']
    a['opening']=[p[i]['preseason'] or p[i]['value'] for i in a.index]
    return a

def positions(d):
    roster=load(d/'roster.json')
    roles=load(d/'roles12.json')
    out={}
    for row in roster['players']:
        i,_,t,*_=row
        r=roles.get(i+':'+t)
        if r and r['min']>0:
            out[i]=profile(row,r)['position']
    return pd.Series(out)

def normalize(x,valid):
    # Preserve the live pool for participants. Never reverse the proposed direction.
    delta=(x.market-x.stock).where(valid,0)
    side=int(np.sign(delta.sum()))
    room=(delta*side).clip(lower=0).sort_index()
    if side:
        parts=[divmod(int(n)*abs(int(delta.sum())),int(room.sum())) for n in room]
        trim=pd.Series([q for q,r in parts],index=room.index)
        order=sorted(range(len(parts)),key=lambda j:-parts[j][1])
        trim.iloc[order[:int(abs(delta.sum())-trim.sum())]]+=1
        delta-=side*trim
    out=x.stock+delta
    assert out.sum()==x.stock.sum() and out.between(np.minimum(x.market,x.stock),np.maximum(x.market,x.stock)).all()
    return out

def project(a,pos):
    x=a.copy()
    x['position']=x.index.map(pos)
    valid=x.active & (x.source!='protected')
    # Evidence is continuous. Fast weight requires a sustained role and production jump
    # independent of the upstream dollar estimate.
    rise=(x.role=='up') & (x.production>x.old_production) & (x.current>x.opening)
    oldweight=.35*x.reliability.fillna(0)
    anchor=x.opening*(x.history.fillna(x.opening)/x.opening)**oldweight
    prior=np.where(rise,45,np.where(x.proven,400,np.where(x.source.isin(['school','provisional']),100,225)))
    w=x.minutes/(x.minutes+prior)
    x['weight58']=w
    def blend(source,weight,base=anchor):
        return (base*(source/base)**weight).round().clip(20000,20000000).where(valid,x.stock).astype(int)
    x['regular']=blend(x.current,x.minutes/(x.minutes+225))
    x['nohistory']=blend(x.current,w,x.opening)
    x['market']=blend(x.current,w)
    x['stabilized']=blend(x.shoot,w)
    # Test a hypothetical, capped scarcity adjustment based on the supply of bigs
    # with meaningful 3PA volume. No transaction data to fit a demand premium.
    big=(x.position=='Big') & (x.minutes>=150)
    spacing=big & (x.att40>=4) & (x.posterior>=.35)
    x['spacing']=spacing
    x['scarcity']=x.market.where(~(spacing & valid),(x.market*1.10).round().clip(upper=20000000))
    print('coverage',len(x),x.active.sum(),x.history.count(),valid.sum(),'position known',x.position.count(),
          'spacing',spacing.sum(),big.sum())
    # Limit impact of extrapolation in the alternative overlay.
    x['capped']=blend(x.market.clip(x.stock*.75,x.stock*1.50),np.minimum(1,x.minutes/200),x.stock)
    x['neutral']=normalize(x,valid)
    limit=np.minimum(250000,x.stock*(.10+.10*x.minutes/(x.minutes+200)))
    limit=limit.where(~rise,np.minimum(500000,1.25*x.stock))
    delta=(x.market-x.stock).clip(-limit,limit).round().astype(int)
    x['guarded']=normalize(x.assign(market=x.stock+delta),valid)
    print('guarded shifts',abs(x.guarded-x.stock).max())
    print('neutral shifts p50/p95/max',np.percentile(abs(x.neutral-x.stock),[50,95,100]))
    for k in ['regular','nohistory','market','stabilized','scarcity','capped','neutral','guarded']:
        assert x[k].between(20000,20000000).all() and x.loc[~valid,k].equals(x.loc[~valid,'stock'])
    print('national change %', {k:round(100*(x[k].sum()/x.stock.sum()-1),2) for k in ['regular','market','stabilized','capped']})
    return x

def test(x,folder,start,end):
    rs,ts=games(folder,start,end)
    b=x[x.team.isin(ts)].copy()
    y=pd.DataFrame([box(rs[i,t],len(ts[t])) for i,t in b.team.items()],index=b.index)
    cols=['stock','v55','restore','basic','match','current','regressed','regular','nohistory','market','stabilized','scarcity','capped','neutral','guarded']
    print(cols)
    for name,g in [('all',b),('up',b[b.role=='up']),('proven',b[b.proven]),('big',b[b.position=='Big']),('low',b[b.minutes<80]),('noDI',b[b.history.isna()])]:
        if len(g)<20:continue
        for k in ['production','mpg']:
            z=zscore(rankdata(y.loc[g.index,k]))
            r=[z*zscore(rankdata(g[c])) for c in cols]
            print(start,name,len(g),k,np.round([s.mean() for s in r],4),'market-v55',gain(g,r[9],r[1]),
                  'market-regular',gain(g,r[9],r[7]),'scarcity-market',gain(g,r[11],r[9]),'guarded-v55',gain(g,r[14],r[1]))

def run(past,stock,folder,profiles,*dirs):
    v=load(stock/'v4_preseason_2027_candidate.json')['byESPNId']
    h=historical(past,v)
    old=previous(past,2027)
    prev=None
    for d,(day,x) in zip(dirs,snapshots(past,stock,dirs),strict=True):
        logs=d/'public/portal_game_logs_2027'
        a=season(logs,'2026-10-01',load(logs/'manifest.json')['latestGameDate'])
        x=x.join(a[['last','regular','total','production','gp','availability']]).join(old)
        b=price(x,prev if day=='2026-12-13' else None)
        prev=b
        s=signals(b,d,past,v,h)
        if day in ['2026-12-07','2026-12-13']:
            out=project(s,positions(d))
            test(out,folder,day,(pd.Timestamp(day)+pd.Timedelta(days=5)).date().isoformat())
        else:
            doc=load(profiles)
            assert doc['through']<=day
            pos={i.split(':')[0]:r['position'] for i,r in doc['players'].items()}
            out=project(s,pos)
    return out

if __name__=='__main__':run(*map(Path,sys.argv[1:]))
