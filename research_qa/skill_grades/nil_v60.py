"""Stock Watch V6.0. Offline candidate, fixed December training window."""
from nil_v58 import np,pd,Path,load,features,previous,season,historical,snapshots
from nil_v59 import update
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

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

def panels(past,stock,dirs):
    from nil_roles import classify
    v=load(stock/'v4_preseason_2027_candidate.json')['byESPNId']
    tr=features(past,2026,'2025-12-16')[0]
    h=historical(past,v)
    old=previous(past,2027)
    for d,(day,x) in zip(dirs,snapshots(past,stock,dirs),strict=True):
        logs=d/'public/portal_game_logs_2027'
        end=load(logs/'manifest.json')['latestGameDate']
        a=season(logs,'2026-10-01',end)
        x=x.join(a[['last','regular','total','production','gp','availability']]).join(old).join(h)
        x['role']=classify(x)
        x['proven']=x.active & x.source.isin(['legacy','v4']) & (x.old_mpg-x.mpg>=5) & (x['last']<=x.old_mpg-4) & (x.old_pct>=.75)
        p=load(d/'nil.json')['byESPNId']
        x['opening']=[p[i]['preseason'] or p[i]['value'] for i in x.index]
        x['played']=x.events
        yield day,project(x,*predict(tr,features(logs,2027,end)[0],v))
