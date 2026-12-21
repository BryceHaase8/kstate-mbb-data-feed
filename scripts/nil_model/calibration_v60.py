"""V6.0 Stock Watch overlay. Only writes unpublished runner candidates."""
from calibration_v55 import (json,sys,Path,np,pd,sha256,Counter,load,games,box,features,
                             fit,check,MODEL,BASE,ALLOWED,RELEASE as V55)
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

RELEASE=BASE+'-calibrated-v60'
BOX=list(box([[0]*25],1))+['strength','schedule']
DETAIL=BOX+['oppO','oppD','hardShare','hardLift']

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
CTX=['strength','schedule','oppO','oppD','hardLift']

def design(x,prior):
    z=x['mpg start pts ast reb to fga fta att production ts per40 availability'.split()].copy()
    for c in ['blk','stl','orb','three']:
        z[c]=(x[c]*x.minutes+prior[c]*x.mpg*180)/(x.minutes+180)
    for c in ['pts','mpg','ast','reb']:
        z['log_'+c]=np.log1p(z[c])
    return z.join(x[CTX])

def predict(train,now,v):
    tr=train[train.index.isin(v)].copy()
    tr['target']=np.log(tr.index.map(v).astype(float))
    score=pd.Series(index=now.index,dtype=float)
    effect=score.copy()
    for j in range(5):
        a=tr[tr.index.astype(int)%5!=j]
        b=now[now.index.astype(int)%5==j]
        if b.empty:continue
        prior=a[['blk','stl','orb','three']].sum()/a.mpg.sum()
        scale=StandardScaler()
        model=Ridge(alpha=150).fit(scale.fit_transform(design(a,prior)),a.target)
        f=scale.transform(design(b,prior))
        # Continuous context adjustment with diminishing influence at extremes.
        ctx=f[:,-len(CTX):]@model.coef_[-len(CTX):]
        effect.loc[b.index]=1.25*np.tanh(ctx/1.5)
        # Estimate arithmetic V4 dollars by training-fold price band.
        def dollar(logp):
            return np.exp(logp)
        fitted=dollar(model.predict(scale.transform(design(a,prior))))
        high=fitted>=np.median(fitted)
        actual=dollar(a.target.values)
        low_ratio=actual[~high].sum()/fitted[~high].sum()
        high_ratio=actual[high].sum()/fitted[high].sum()
        raw=dollar(model.predict(f)-ctx+effect.loc[b.index].values)
        mix=raw/(raw+np.median(fitted))
        corrected=raw*(low_ratio+(high_ratio-low_ratio)*mix)
        # Smooth extrapolation near the top of observed historical support.
        ceiling=actual.max()
        val=ceiling*np.tanh(corrected/ceiling)
        score.loc[b.index]=np.log(val)
    if not np.isfinite(score).all():raise ValueError('Invalid score')
    return np.exp(score),effect

def project(x,current,ctx):
    x=x.copy()
    x['current']=current
    x['ctx']=ctx
    x.loc[x.source.eq('provisional') | x.group.eq('provisional'),'source']='protected'
    eligible=x.active & x.source.ne('protected')
    if x.current.isna().any():raise ValueError('Missing prediction')
    anchor=x.opening*(x.history.fillna(x.opening)/x.opening)**(.35*x.reliability.fillna(0))
    rise=(x.role=='up') & (x.production>x.old_production) & (x.current>x.opening)
    prior=np.where(rise,45,np.where(x.proven,400,np.where(x.source.isin(['school','provisional']),100,225)))
    w=x.minutes/(x.minutes+prior)
    x['weight']=w
    x['market']=(anchor*(x.current/anchor)**w).round().clip(20000,20000000).where(eligible,x.stock).astype(int)
    return x


def score(past,stock,logs,model):
    v=load(stock/'v4_preseason_2027_candidate.json')['byESPNId']
    check(len(v)==3052,'Opening coverage')
    methods=load(stock/'freshman_preseason_2027_candidate.json')['methodByESPNId']
    end=load(logs/'manifest.json')['latestGameDate']
    f=features(logs,2027,end)[0]
    rows=model['byESPNId']
    x=f.loc[[i for i in f.index if rows.get(i,{}).get('value')]].copy()
    x=x.join(season(logs,'2026-10-01',end)[['last','regular','total']])
    x=x.join(previous(past,2027)).join(historical(past,v))
    x['role']=classify(x)
    def source(i):
        r=rows[i]
        if r['anchorType'] not in ALLOWED:return 'protected'
        if i in v and r.get('preseason')==v[i]:return 'v4'
        if r['anchorType']=='LEGACY_MODEL_PRESEASON_PRESERVED':return 'legacy'
        if r['anchorType']=='FRESHMAN_HS':
            return 'school' if methods.get(i,'').startswith('UNRANKED') else 'ranked'
        return 'protected'
    x['source']=[source(i) for i in x.index]
    x['group']='other'
    x['stock']=[rows[i]['value'] for i in x.index]
    x['opening']=[rows[i].get('preseason') or rows[i]['value'] for i in x.index]
    x['active']=[rows[i]['status']=='UPDATED' for i in x.index]
    x['proven']=x.active & x.source.isin(['legacy','v4']) & (x.old_mpg-x.mpg>=5) & (x['last']<=x.old_mpg-4) & (x.old_pct>=.75)
    check(set(x.index[x.active])=={i for i,r in rows.items() if r['status']=='UPDATED'},'Missing active players')
    return project(x,*predict(features(past,2026,'2025-12-16')[0],f,v))

def appearances(folder):
    rs,_=games(folder,'2026-10-01',load(folder/'manifest.json')['latestGameDate'])
    out={}
    for (i,_),rows in rs.items():
        out.setdefault(i,set()).update(r[1] for r in rows)
    return out

def overlay(x,model,old,seen,now,*,rebase=False):
    held=played=0
    for i,r in x[x.active & x.source.ne('protected')].iterrows():
        row=model['byESPNId'][i]
        prev=old['byESPNId'].get(i,{})
        check(row['anchorType'] in ALLOWED and row['value']==r.stock and
              row['status']=='UPDATED' and now.get(i),'Invalid source')
        # A factual refresh may have succeeded while the prior NIL step failed.
        # Keep the last priced appearance count with the quote across that gap.
        prior=seen.get(i,set())
        fresh=bool(now[i]-prior) or len(now[i])>prev.get('v60GP',len(prior))
        row['v60GP']=len(now[i])
        if prev and not fresh and not rebase:
            held+=1
            value=prev['value']
            if 'calibration' in prev:row['calibration']=prev['calibration']
        else:
            played+=1
            value=int(r.market)
            row['calibration']='V6.0'
        check(20000<=value<=20000000,'Price bounds')
        row['value']=value
    model['release']=RELEASE
    print('V6.0 covered, carried, repriced',len(x),held,played)

def run(d,public,past,prior_logs):
    check(__debug__,'Assertions required')
    path=d/MODEL
    meta=d/(MODEL+'.manifest.json')
    model,old,audit=load(path),load(public/MODEL),load(meta)
    stock=public/'stock_watch'
    day=model['generatedAt'][:10]
    last=load(stock/'manifest_2027.json')['latestDate']
    check(model['release']==audit['release']==BASE and old['release'] in (V55,RELEASE),'Release mismatch')
    immediate=day==last=='2026-12-21' and (old['release']==V55 or old.get('historyPendingFrom')==V55)
    check(day==audit['asOf'] and day>=last==old['generatedAt'][:10] and
          (immediate or old['release']==RELEASE or day>last),'Invalid transition date')
    info=load(d/'logs/manifest.json')
    check(info['season']==2027 and info['shards']==128 and info['latestGameDate']<=day and
          info['generatedAt'][:10]==day==model['factualGeneratedAt'][:10],'Wrong logs')
    check(sha256((public/'portal_factual_data.json').read_bytes()).hexdigest()==audit['sha256']['factual'],'Factual mismatch')
    x=score(past,stock,d/'logs',model)
    check(x.index.is_unique and len(x)>=max(1000,.95*info['playersWithGames']),'Panel loss')
    seen=appearances(prior_logs)
    check(len(seen)>=1000,'Missing prior evidence')
    overlay(x,model,old,seen,appearances(d/'logs'),rebase=immediate and old['release']==V55)
    if immediate:
        model['historyPendingFrom']=V55
    audit['release']=RELEASE
    audit['sha256']['upstreamFeed']=sha256(path.read_bytes()).hexdigest()
    encoded=json.dumps(model,separators=(',',':'),allow_nan=False).encode()
    check(len(encoded)<5000000,'Netlify proxy limit')
    audit['sha256']['candidateFeed']=sha256(encoded).hexdigest()
    path.write_bytes(encoded)
    meta.write_text(json.dumps(audit,indent=2,allow_nan=False)+'\n')

if __name__=='__main__':run(*map(Path,sys.argv[1:]))
