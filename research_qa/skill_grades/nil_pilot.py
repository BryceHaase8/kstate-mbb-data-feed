"""Offline aggregate-only benchmarks. No public price updates or saved fits."""
import json,sys
from pathlib import Path
from collections import defaultdict,Counter
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.model_selection import GroupKFold
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from profile_v4 import profile

def load(path):return json.loads(path.read_text())
def games(folder,lo,hi):
    rows=defaultdict(list)
    teams=defaultdict(dict)
    files=sorted(folder.glob('games_*.json'))
    assert len(files)==128
    for file in files:
        for i,rs in load(file)['players'].items():
            for r in rs:
                if lo<r[2]<=hi:
                    teams[r[3]][r[1]]=(r[4],r[6]-r[7])
                    if r[9]>0:rows[i,r[3]].append(r)
    return rows,teams

def box(rows,n):
    if not rows:return dict(mpg=0,production=0)
    a=np.array([r[8:25] for r in rows],float).sum(0)
    start,m,pts,reb,ast,stl,blk,to,pf,fg,fga,three,att,ft,fta,orb,drb=a
    # Hollinger Game Score per TEAM game. Includes zeros for missed games.
    gs=pts+.4*fg-.7*fga-.4*(fta-ft)+.7*orb+.3*drb+stl+.7*ast+.7*blk-.4*pf-to
    features=dict(zip('start min pts reb ast stl blk to pf fg fga three att ft fta orb drb'.split(),a/n))
    features.update(mpg=m/n,production=gs/n,gp=len(rows),ts=(pts+11)/(2*(fga+.44*fta+10)),
                    per40=40*gs/(m+80),availability=len(rows)/n)
    return features

def context(teams):
    rating=Counter()
    for _ in range(12):
        rating=Counter({t:sum(np.clip(m,-25,25)+rating[o] for o,m in q.values())/(len(q)+4) for t,q in teams.items()})
    return {t:dict(strength=rating[t],schedule=np.mean([rating[o] for o,_ in q.values()])) for t,q in teams.items()}

def history(past,prices):
    v=load(prices)['byESPNId']
    assert len(v)==3052
    rs,ts=games(past,'2025-10-01','2025-12-12')
    previous,previous_teams=games(past,'2024-10-01','2025-05-01')
    old_ctx=context(previous_teams)
    last={i:{'prior_'+k:val for k,val in {**box(r,len(previous_teams[t])),**old_ctx[t]}.items()}
          for (i,t),r in previous.items()}
    ctx=context(ts)
    count=Counter(i for i,t in rs)
    df=pd.DataFrame([dict(**box(r,len(ts[t])),**ctx[t],team=t,target=v[i]) for (i,t),r in rs.items() if i in v and count[i]==1])
    prior=pd.DataFrame([last.get(i,{}) for i,t in rs if i in v and count[i]==1])
    df=pd.concat([df,prior],axis=1)
    y=np.log(df.target)
    print('historical labels',len(df),df.team.nunique())
    base=[c for c in df.columns if not c.startswith('prior_')]
    for name,cols in [('volume',['mpg','pts','reb','ast']),('box',[c for c in base if c not in ['team','target','strength','schedule']]),('context',[c for c in base if c not in ['team','target']]),('prior+context',list(df.columns.difference(['target','team'])))]:
        pred=np.zeros(len(y))
        for tr,te in GroupKFold(5).split(df,groups=df.team):
            model=HistGradientBoostingRegressor(loss='squared_error',max_iter=120,max_leaf_nodes=9,min_samples_leaf=25,l2_regularization=5,random_state=7,early_stopping=False)
            pred[te]=model.fit(df[cols].iloc[tr],y.iloc[tr]).predict(df[cols].iloc[te])
        err=abs(np.exp(pred)-df.target)
        print(name,'rho, median AE, mean AE, median factor',round(spearmanr(y,pred).statistic,3),round(err.median()),round(err.mean()),round(np.exp(np.median(abs(pred-y))),2))

    return df, np.array([i for i,t in rs if i in v and count[i]==1])

def challenger(past,reference,ids,test,v4):
    # Never use a returning player's own V4 price to fit their challenger.
    rs,ts=games(past,'2025-10-01','2026-05-01')
    ctx=context(ts)
    last={i:{'prior_'+k:val for k,val in {**box(r,len(ts[t])),**ctx[t]}.items()} for (i,t),r in rs.items()}
    b=test[test.id.isin(v4)].reset_index(drop=True)
    assert np.allclose(np.exp(b.pre),b.id.map(v4))
    cols=list(reference.columns.difference(['team','target']))
    now=b.filter(regex='^b_').rename(columns=lambda c:c[2:])
    X=pd.concat([now,pd.DataFrame([last.get(i,{}) for i in b.id])],axis=1)[cols]
    pred=np.zeros(len(b))
    for _,ix in GroupKFold(5).split(b,groups=b.team):
        tr=reference[~np.isin(ids,b.id.iloc[ix])]
        model=HistGradientBoostingRegressor(max_iter=120,max_leaf_nodes=9,min_samples_leaf=25,l2_regularization=5,random_state=7,early_stopping=False)
        pred[ix]=model.fit(tr[cols],np.log(tr.target)).predict(X.iloc[ix])
    minutes=now.mpg*now.gp/now.availability
    w=minutes/(minutes+200)
    proposed=b.pre+w*np.clip(pred-b.pre,-np.log(4),np.log(4))
    from scipy.stats import rankdata
    # Bootstrap teams on fixed percentile ranks (conditional on fitted model).
    z=np.array([rankdata(v) for v in [b.stock,proposed,b.production]])
    z=(z-z.mean(axis=1,keepdims=True))/z.std(axis=1,keepdims=True)
    tab=pd.DataFrame({'d':(z[1]-z[0])*z[2],'n':1}).groupby(b.team).sum().values
    draws=tab[np.random.default_rng(73).integers(len(tab),size=(2000,len(tab)))].sum(axis=1)
    print('conditional paired rank gain interval',np.percentile(draws[:,0]/draws[:,1],[2.5,97.5]))
    for label,mask in [('all',minutes>=0),('regular',now.mpg>=20),('limited',minutes<80)]:
        for name,val in [('pre',b.pre),('stock',b.stock),('raw',pred),('anchored',proposed)]:
            print('challenger',label,sum(mask),name,'rho Production, MPG, median dollars',*[round(float(spearmanr(val[mask],b[k][mask]).statistic),3) for k in ['production','mpg']],round(np.median(np.exp(val[mask]))))

sy='handler handlerPass drive drivePass catchDrive roll pop post postPass screen screenPass cut spot iso transition crash handoff offScreen guard wing big drivesFaced screensFaced postFaced isoFaced rejectL rejectR pnrRim pnrMid pnrThree'.split()
def cohort(d,later,end,exclude_through=None):
    roster=load(d/'roster.json')
    current=load(d/'nil.json')['byESPNId']
    x=load(d/'roles12.json')
    folder=d/'public/portal_game_logs_2027'
    day=load(folder/'manifest.json')['latestGameDate']
    rs,ts=games(folder,'2026-10-01',day)
    future,ft=games(later,exclude_through or day,end)
    ctx=context(ts)
    out=[]
    for row in roster['players']:
        i,_,t,*_=row
        school=roster['teams'][t]
        price=current.get(i,{})
        if not price.get('preseason') or not price.get('value') or not ft.get(school) or not rs.get((i,school)):continue
        r=x[i+':'+t].copy()
        for k in ['dribble','stationary','movement','dribble3','stationary3','movement3']:r.pop(k,None)
        b=box(rs[i,school],len(ts[school]))
        assert abs(r['min']-b['mpg']*len(ts[school]))<.01
        target=box(future[i,school],len(ft[school]))
        p=profile(row,r)
        features={'b_'+k:v for k,v in {**b,**ctx[school]}.items()}
        features.update({'s_'+k:40*r.get(k,0)/(r['min']+80) for k in sy})
        features.update({'r_'+str(p['archetype']):1,'r_'+p['position']:1})
        out.append(dict(id=i,team=t,pre=np.log(price['preseason']),stock=np.log(price['value']),mpg=target['mpg'],production=target['production'],**features))
    print(day,end,len(out),len(ft))
    return pd.DataFrame(out).fillna(0)

def evaluate(train,test,v4):
    assert train.id.is_unique and test.id.is_unique
    train=train.reindex(columns=train.columns.union(test.columns),fill_value=0)
    test=test.reindex(columns=train.columns,fill_value=0)
    groups={k:[c for c in train.columns if c.startswith(k+'_')] for k in 'bsr'}
    specs={'opening':['pre'],'current':['stock'],'both':['pre','stock']}
    specs['box']=specs['both']+groups['b']
    specs['actions']=specs['box']+groups['s']
    specs['role']=specs['box']+groups['r']
    specs['all']=specs['actions']+groups['r']
    for y in ('production','mpg'):
        results={}
        preds={}
        for name,cols in specs.items():
            pred=np.zeros(len(test))
            for _,ix in GroupKFold(5).split(test,groups=test.team):
                held=test.iloc[ix]
                tr=train[~train.team.isin(held.team)&~train.id.isin(held.id)]
                model=make_pipeline(StandardScaler(),Ridge(alpha=100))
                pred[ix]=model.fit(tr[cols],tr[y]).predict(held[cols])
            err=abs(test[y]-pred)
            results[name]=err
            preds[name]=pred
            print(y,name,'rho MAE RMSE',round(spearmanr(test[y],pred).statistic,4),round(err.mean(),4),round((err.pow(2).mean())**.5,4))
        for a,b in [('current','opening'),('box','current'),('actions','box'),('role','box'),('all','box')]:
            diff=results[a]-results[b]
            pairs=diff.groupby(test.team).agg(['sum','size']).values
            samples=pairs[np.random.default_rng(19).integers(len(pairs),size=(2000,len(pairs)))].sum(axis=1)
            print(y,a,b,'change in MAE',round(diff.mean(),4),np.round(np.percentile(samples[:,0]/samples[:,1],[2.5,97.5]),4))
        for label,mask in [('originalV4',test.id.isin(v4)),('regularV4',test.id.isin(v4)&(test.b_mpg>=20)),('low',test.b_min*test.b_gp/test.b_availability<80),('rotation',test.b_mpg>=20)]:
            print(y,label,sum(mask),{k:round(float(v[mask].mean()),3) for k,v in results.items()})
            print(y,label,'rank',{k:round(float(spearmanr(test[y][mask],v[mask]).statistic),3) for k,v in preds.items()})

if __name__=='__main__':
    past,stock,inputs,latest=map(Path,sys.argv[1:])
    df,ids=history(past,stock/'v4_preseason_2027_candidate.json')
    a=cohort(inputs/'train',inputs/'test/public/portal_game_logs_2027','2026-12-12')
    b=cohort(inputs/'test',latest,'2026-12-18')
    challenger(past,df,ids,b,load(stock/'v4_preseason_2027_candidate.json')['byESPNId'])
    evaluate(a,b,load(stock/"v4_preseason_2027_candidate.json")["byESPNId"])
    strict=cohort(inputs/'test',latest,'2026-12-18','2026-12-13')
    challenger(past,df,ids,strict,load(stock/'v4_preseason_2027_candidate.json')['byESPNId'])
