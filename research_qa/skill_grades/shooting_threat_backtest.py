"""Offline research only. Training diagnostics, not grade parameters or production predictions."""
import pathlib, sys, numpy as np, pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
src=pathlib.Path(sys.argv[1]); out=pathlib.Path(__file__).parent
frames=[]
for y in range(2022,2027):
    d=pd.read_csv(src/f'barttorvik_{y-1}_{str(y)[-2:]}_player_stats.csv'); assert d.pid.is_unique
    d=d[['pid','team','conf','GP','mp','TPM','TPA','FTM','FTA','twoPA']].copy(); d['season']=y; d['minutes']=d.GP*d.mp
    assert (d[['TPM','TPA','FTM','FTA','twoPA']]>=0).all().all(); assert (d.TPM<=d.TPA).all() and (d.FTM<=d.FTA).all()
    frames.append(d)
d=pd.concat(frames,ignore_index=True); d=d[d.minutes>0].copy(); d=d.sort_values(['pid','season']);
# Cumulative evidence available through the feature season, including nonconsecutive history.
for k in ['TPM','TPA','FTM','FTA','minutes','twoPA']:
    d['career_'+k]=d.groupby('pid')[k].cumsum()
a=d.copy(); a.season+=1; p=a.merge(d,on=['pid','season'],suffixes=('_p','_n'),validate='one_to_one')
p=p[(p.minutes_p>=100)&(p.minutes_n>=100)].copy(); p['transfer']=p.team_p!=p.team_n
p['prior_rate']=40*p.TPA_p/p.minutes_p; p['career_rate']=40*p.career_TPA_p/p.career_minutes_p
p['target_rate']=40*p.TPA_n/p.minutes_n
p['prior_share']=p.TPA_p/(p.TPA_p+p.twoPA_p).replace(0,np.nan); p['career_share']=p.career_TPA_p/(p.career_TPA_p+p.career_twoPA_p).replace(0,np.nan)
p['target_pct']=p.TPM_n/p.TPA_n.replace(0,np.nan)
p['prior_pct']=p.TPM_p/p.TPA_p.replace(0,np.nan)
# Candidate smoothing constants are illustrative; no selection on 2026 holdout.
train=p[p.season<=2024].copy(); val=p[p.season==2025].copy(); test=p[p.season==2026].copy()
mu=train.TPM_p.sum()/train.TPA_p.sum(); ft=train.FTM_p.sum()/train.FTA_p.sum()
rate_mu=40*train.TPA_p.sum()/train.minutes_p.sum()
def features(x):
    return pd.DataFrame({'prior_3p':(x.TPM_p+50*mu)/(x.TPA_p+50),'career_3p':(x.career_TPM_p+50*mu)/(x.career_TPA_p+50),'career_ft':(x.career_FTM_p+30*ft)/(x.career_FTA_p+30),'prior_ft':(x.FTM_p+30*ft)/(x.FTA_p+30),'prior_rate':x.prior_rate,'career_rate':x.career_rate,'prior_share':x.prior_share.fillna(0),'career_share':x.career_share.fillna(0),'log_tpa':np.log1p(x.TPA_p),'log_fta':np.log1p(x.FTA_p),'log_minutes':np.log1p(x.minutes_p)})
rows=[]
for skill,target in [('Shooting','target_pct'),('Threat volume proxy','target_rate')]:
    tr=train[train[target].notna()]; va=val[val[target].notna()]; te=test[test[target].notna()]
    def ridge(alpha):
        model=make_pipeline(StandardScaler(),Ridge(alpha=alpha)); model.fit(features(tr),tr[target]); return model
    def pred(m,x):return np.clip(m.predict(features(x)),0,1 if skill=='Shooting' else None)
    alpha=min([1,10,100,1000],key=lambda a:np.mean(np.abs(pred(ridge(a),va)-va[target])))
    model=ridge(alpha)
    if skill=='Shooting':
        predictors={'Pooled prior':np.full(len(te),mu),'Raw prior (pooled if zero)':te.prior_pct.fillna(mu),'Career shrinkage':(te.career_TPM_p+100*mu)/(te.career_TPA_p+100),'Multi-input ridge':pred(model,te)}
    else:predictors={'Pooled rate':np.full(len(te),rate_mu),'Prior season rate':te.prior_rate,'Career rate':te.career_rate,'Multi-input ridge':pred(model,te)}
    for label,mask in [('All',np.ones(len(te),dtype=bool)),('Transfers',te.transfer),('Same school',~te.transfer),('Prior 0-49 3PA',te.TPA_p<50),('Prior 50+ 3PA',te.TPA_p>=50)]:
        for name,prediction in predictors.items():
            err=(np.asarray(prediction)-te[target].to_numpy())[np.asarray(mask)]; factor=100 if skill=='Shooting' else 1
            rows.append([skill,label,name,len(tr),len(va),len(err),alpha if name=='Multi-input ridge' else None,np.mean(abs(err))*factor,np.sqrt(np.mean(err**2))*factor])
r=pd.DataFrame(rows,columns=['skill','cohort','model','train_n','validation_n','holdout_n','ridge_alpha','mae','rmse']); r.to_csv(out/'shooting_threat_backtest.csv',index=False)
print(r[r.cohort.isin(['All','Transfers','Prior 0-49 3PA'])].round(3).to_string(index=False))
print('all qualifying 2026 pairs',len(test),'zero next 3PA',(test.TPA_n==0).sum())
