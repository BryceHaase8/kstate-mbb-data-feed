"""Offline research only. Run with python historical_study.py /path/to/source_csvs.
Uses five attached Torvik seasons; never contacts or modifies live feeds.
"""
import sys, pathlib, numpy as np, pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
src=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else '/mnt/data'); out=pathlib.Path(__file__).parent
frames=[]
for y in range(2022,2027):
 d=pd.read_csv(src/f'barttorvik_{y-1}_{str(y)[-2:]}_player_stats.csv'); assert not d.pid.duplicated().any()
 t=pd.read_csv(src/f'{y}_team_results.csv'); assert not t.team.duplicated().any()
 d=d.merge(t[['team','sos','adjoe','adjde']],on='team',how='left',validate='many_to_one',suffixes=('','_team')); d['season']=y; d['minutes']=d.mp*d.GP; d['three_share']=d.TPA/(d.TPA+d.twoPA); d['rim_share']=d['rimmade+rimmiss']/(d.TPA+d.twoPA); d['dunk_share']=d['dunksmiss+dunksmade']/d['rimmade+rimmiss']; d['high_major']=d.conf.isin(['ACC','B10','B12','BE','SEC']+(['P12'] if y<=2024 else [])); frames.append(d)
d=pd.concat(frames,ignore_index=True); print('rows',len(d),'unmatched team',d.sos.isna().sum()); a=d.copy(); a['season']+=1; p=a.merge(d,on=['pid','season'],suffixes=('_prior','_next'),validate='one_to_one'); p=p[(p.GP_prior>=15)&(p.GP_next>=15)&(p.minutes_prior>=300)&(p.minutes_next>=300)].copy(); print('pairs',len(p),'distinct players',p.pid.nunique(),'transfers',(p.team_prior!=p.team_next).sum())
metrics=[('3PT attempt share','three_share',None),('OREB%','ORB_per',None),('BLK%','blk_per',None),('AST%','AST_per',None),('DREB%','DRB_per',None),('FT%','FT_per','FTA'),('STL%','stl_per',None),('USG%','usg',None),('TOV%','TO_per',None),('Rim FG%','rimmade/(rimmade+rimmiss)','rimmade+rimmiss'),('Midrange FG%','midmade/(midmade+midmiss)','midmade+midmiss'),('3PT%','TP_per','TPA'),('Rim attempt share','rim_share',None),('Dunk share of rim attempts','dunk_share','rimmade+rimmiss')]
res=[]; trans=[]
for label,col,den in metrics:
 q=p.dropna(subset=[col+'_prior',col+'_next']).copy()
 if den:q=q[(q[den+'_prior']>=50)&(q[den+'_next']>=50)]
 for group,mask in [('All',np.ones(len(q),bool)),('Same team',q.team_prior==q.team_next),('Changed team',q.team_prior!=q.team_next)]:
  s=q[mask]; res.append([label,group,len(s),s[col+'_prior'].corr(s[col+'_next'])])
 q['delta']=q[col+'_next']-q[col+'_prior']; q['delta_sos']=q.sos_next-q.sos_prior
 # All percentages expressed in percentage points; Torvik shooting fractions use 0-1.
 scale=100 if col in ['three_share','rim_share','dunk_share','FT_per','TP_per','rimmade/(rimmade+rimmiss)','midmade/(midmade+midmiss)'] else 1
 for group,mask in [('Same team',q.team_prior==q.team_next),('Non-HM to HM',(q.team_prior!=q.team_next)&~q.high_major_prior&q.high_major_next),('HM to non-HM',(q.team_prior!=q.team_next)&q.high_major_prior&~q.high_major_next),('Changed team, SOS +0.15 or more',(q.team_prior!=q.team_next)&(q.delta_sos>=.15)),('Changed team, SOS -0.15 or more',(q.team_prior!=q.team_next)&(q.delta_sos<=-.15))]:
  s=q[mask]; trans.append([label,group,len(s),s.delta.mean()*scale,s.delta.median()*scale,s.delta_sos.mean()])
r=pd.DataFrame(res,columns=['metric','group','n','pearson_r']); r.to_csv(out/'persistence.csv',index=False); print(r.pivot(index='metric',columns='group',values='pearson_r').round(3)); t=pd.DataFrame(trans,columns=['metric','group','n','mean_change_pp','median_change_pp','mean_sos_change']); t.to_csv(out/'translation.csv',index=False); print(t[t.group.isin(['Non-HM to HM','HM to non-HM'])].pivot(index='metric',columns='group',values=['n','mean_change_pp']).round(2).to_string())
# Fixed holdout 2025–26: compare raw 3P%, pooled shrinkage (100 pseudo-attempts selected a priori), and ridge using prior FT and volume.
# Train only on transitions ending 2023–25; all predictors from preceding season.
q=p[(p.TPA_prior>=50)&(p.TPA_next>=50)].copy(); q=q.dropna(subset=['TP_per_prior','TP_per_next']); q['ft_smoothed']=(q.FTM_prior+30*.72)/(q.FTA_prior+30); q['log_tpa']=np.log1p(q.TPA_prior); q['log_fta']=np.log1p(q.FTA_prior); q['log_minutes']=np.log1p(q.minutes_prior); q['three_share_prior']=q.three_share_prior.fillna(0)
train=q[q.season<=2025].copy(); test=q[q.season==2026].copy(); mu=train.TPM_prior.sum()/train.TPA_prior.sum(); features=['TP_per_prior','ft_smoothed','log_tpa','log_fta','three_share_prior','log_minutes']; model=make_pipeline(StandardScaler(),Ridge(alpha=10)); model.fit(train[features],train.TP_per_next); predictions={'Raw prior 3PT%':test.TP_per_prior,'Training pooled mean':np.repeat(mu,len(test)),'Shrink 100 attempts':(test.TPM_prior+100*mu)/(test.TPA_prior+100),'Ridge: 3PT%, FT%, volume and minutes':model.predict(test[features])}; rows=[]
for name,pred in predictions.items():
 err=np.asarray(pred)-test.TP_per_next.to_numpy(); rows.append([name,len(train),len(test),100*np.mean(abs(err)),100*np.sqrt(np.mean(err**2))])
b=pd.DataFrame(rows,columns=['model','training_pairs','holdout_pairs','MAE_pp','RMSE_pp']); b.to_csv(out/'shooting_holdout.csv',index=False); print(b.to_string(index=False)); print('training pooled mean',mu)
