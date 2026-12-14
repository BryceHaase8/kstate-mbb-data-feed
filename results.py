import pandas as pd,numpy as np
from sklearn.metrics import roc_auc_score,brier_score_loss
from sklearn.linear_model import LogisticRegression
x=pd.read_json('team-replay.json')
for period,r in [('earlier',x[x.year<2026]),('latest',x[x.year==2026])]:
 print(period,len(r),r.bid.sum(),r.n.mean())
 for model in ['raw','prior','player','hybrid','blend']:
  print(model,*[round((r[model+k]-r[k]).abs().mean(),3) for k in ['O','D','E','R','wins']],round(roc_auc_score(r.bid,r[model+'E']),3))
 if period=='latest':
  print(r[r.team.str.startswith('Kansas State')][['known','O','D','R','wins','n','playerO','playerD','playerR','playerwins','bid']].to_string(index=False))
  for model in ['prior','player','hybrid','blend']:
   f=[model+'E'];train=x[x.year<2026]
   prob=LogisticRegression().fit(train[f],train.bid).predict_proba(r[f])[:,1]
   print(model,round(brier_score_loss(r.bid,prob),3),round(sum(prob),2),len(r[r[model+'R']<=51]),r[r[model+'R']<=51].bid.sum())
test=x[x.year==2026].reset_index(drop=True)
assert len(test)==269 and test.wabFreq.between(0,1).all()
print('sim wins error',abs(test.simWins-test.wins).mean())
print('WAB as bid score',brier_score_loss(test.bid,test.wabFreq), test.wabFreq.sum())
print(test.groupby(pd.cut(test.wabFreq,[-.01,.1,.35,.65,.9,1]),observed=True).agg(n=('team','size'),mean=('wabFreq','mean'),rate=('bid','mean'),bids=('bid','sum')))
rng=np.random.default_rng(17327)
idx=rng.integers(0,len(test),(5000,len(test)))
for base in ['prior','raw']:
 for k in ['O','D','E','R','wins']:
  advantage=(abs(test[base+k]-test[k])-abs(test['player'+k]-test[k])).to_numpy()
  print(base,k, np.round(np.quantile(advantage[idx].mean(axis=1),[.025,.975]),3))
print(test[test.team.str.contains('Kansas State')][['simWins','wabFreq']])
print(test.groupby(test.known>=9).apply(lambda a:abs(a.playerR-a.R).mean()))
