"""Exploratory Dec 13 check. Held out by game. Never use as transfer validation."""
import json,glob,numpy as np
from sklearn.model_selection import GroupKFold,cross_val_predict
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
teams={v:k for k,v in json.load(open('rosterlive'))['teams'].items()}
batch=json.load(open('feed/grades.json'))
assert batch['through']=='2026-12-12'
rows=[]
for src in sorted(glob.glob('public/portal_game_logs_2027/games_*.json')):
 for i,games in json.load(open(src))['players'].items():
  for game in games:
   if game[2]!='2026-12-13':continue
   key=i+':'+teams.get(game[3],'')
   prev=[r for r in games if r[2]<=batch['through'] and r[3]==game[3] and r[9]>0]
   if key not in batch['grades'] or not prev or game[9]<=0:continue
   rows.append((game[1],[len(prev)]+np.mean(np.array([r[8:25] for r in prev],float),axis=0).tolist()+[v for k,v in sorted(batch['grades'][key].items())],game[9:11]))
groups,x,y=map(np.array,zip(*rows))
print(len(x),len(set(groups)))
for feats in (x[:,:-20],x):
 pred=cross_val_predict(make_pipeline(StandardScaler(),Ridge(100)),feats,y,groups=groups,cv=GroupKFold(5))
 print(abs(pred-y).mean(axis=0))
