import sys, json, re, datetime, os
from collections import defaultdict
from pathlib import Path
import numpy as np
import pandas as pd
if not __debug__: raise RuntimeError('Validation must be enabled')
feed,root,tmp,dest=map(Path,sys.argv[1:5])
stamp=sys.argv[5]
def read(p):return json.loads(Path(p).read_text())
manifest=read(root/'public/portal_game_logs_2027/manifest.json')
assert manifest['season']==2027
assert manifest['shards']==128
roster=read(root/'data/roster_2027_advanced.json')
R={i+':'+t:[n,roster['teams'][t],height] for i,n,t,pos,height,*_ in roster['players']}
F=read(root/'public/portal_factual_data.json')['players']
docs=[read(feed/(x+'.json')) for x in ['grades','profiles','possession']]
assert len(set(d['through'] for d in docs))==1
day=docs[0]['through'];G,P,B=[d[k] for d,k in zip(docs,['grades','players','possessionBattle'])]
assert G.keys()==P.keys()==B.keys()
assert all(x['season']==2027 and x['count']==len(G) for x in docs)
assert len(G)>5000 and manifest['latestGameDate']>=day
assert 0<=(datetime.date.fromisoformat(day)-datetime.date.fromisoformat(stamp)).days<=4
assert all(isinstance(v,(int,float)) and 0<=v<=100 for g in G.values() for v in g.values())
assert docs[1]['version']==4
assert all(0<=x<=100 for x in B.values())
ids={v:k for k,v in roster['teams'].items()};A=defaultdict(lambda:np.zeros(16))
for f in [root/f'public/portal_game_logs_2027/games_{i:03}.json' for i in range(128)]:
 for i,rs in read(f)['players'].items():
  for r in rs:
   if r[2]<=day and r[3] in ids:A[i+':'+ids[r[3]]]+=r[9:]
pos=['Guard','Wing','Forward','Big']
cfg=json.loads(Path(__file__).with_name('parameters.json').read_text())
W=np.array(cfg['weights'])/100
assert W.shape==(4,10) and (W>=0).all()
syn=read(tmp/'roles12.json')
assert np.allclose(W.sum(1),1)
C=['Decisions','Shooting','Playmaking','Security','Movement proxy','Defense','Possession','Size','Shot selection','Off-ball']
D=[]
for k,g in G.items():
 i,t=k.split(':');p=P[k];j=pos.index(p['position']);tr=set(p['traits'])
 n,team,height=R.get(k,[F.get(i,{}).get('latest',{}).get('name',i),roster['teams'].get(t,t),''])
 h=re.findall(r'\d+',height or '');inch=int(h[0])*12+int(h[1]) if len(h)==2 else None
 size=50 if inch is None else np.clip(50+10*(inch-[74,77,80,82][j]),10,90)
 run=len(tr&{'Runs in Transition','Active Cutter','Uses Off-Ball Screens','Rolls After Screens','Guards Multiple Positions'})
 move=.5*g['perimeter']+.5*min(95,50+15*run)
 defense=[g['perimeter'],.75*g['perimeter']+.25*g['interior'],.5*(g['perimeter']+g['interior']),.6*g['interior']+.4*g['rim']][j]
 vals=[g['decision'],.6*g['shooting']+.4*g['threat'],g['playmaking'],g['security'],move,defense,B[k],size,g['selection'],g['offball']]
 m=A[k][0];D.append([k,n,team,pos[j],p['archetype'] or 'Unclassified',int(m),None,None,*vals])
d=pd.DataFrame(D,columns=['id','name','team','position','role','min','impact','nil']+C)
assert d[C].notna().all().all()
for a in ['drive','drivePass','handler','handlerPass']:
 d[a]=[syn.get(k,{}).get(a) for k in d.id]
extra=read(tmp/'extra12.json')
for a in ['movement3','moveMade','freq','pps','ppsRank','dribble','movement','stationary','catchDrive','catchDrivePass']:
 d[a]=[extra.get(k,{}).get(a) for k in d.id]
total=d.dribble+d.movement+d.stationary
assert d.drivePass.notna().sum()>1000 and d.movement3.notna().sum()>1000 and d.pps.notna().sum()>1000
d['share']=d.freq/100
d['adjustment']=0.
rateDrive=d.drivePass/d.drive.where(d.drive>=15)
d['review']=False
def prior(k):
 ss=[x for x in F.get(k.split(':')[0],{}).get('seasons',[]) if 2025<=int(x['season'])<=2026]
 def agg(c):return sum((x[c] or 0)*(.5 if int(x['season'])==2025 else 1) for x in ss)
 n=agg('fga')+.44*agg('fta')
 return min(100,n*.5),agg('pts')/(2*n) if n else 0,agg('three_pm'),agg('three_pa')
d[['priorN','priorTS','oldMakes','oldAtt']]=[prior(k) for k in d.id]
d['tsa']=[A[k][9]+.44*A[k][13] for k in d.id]
d['ts']=pd.Series([A[k][1] for k in d.id])/(2*d.tsa.replace(0,np.nan))
d['blend']=(d.ts.fillna(0)*d.tsa+d.priorN*d.priorTS)/(d.tsa+d.priorN).replace(0,np.nan)
n=d.movement3.fillna(0)
priorRate=(d.oldMakes+20)/(d.oldAtt+60)
skill=(d.moveMade.fillna(0)+priorRate*40)/(40+n)
d['bonus']=cfg['movement']*((d.Shooting-75)/20).clip(0,1)*(n/25).clip(0,1)*((skill-.31)/.09).clip(0,1)
for j,role in enumerate(pos):
 peers=(d.position==role)&(d['min']>=100)
 q=rateDrive[peers].quantile(.25)
 flag=(rateDrive<=q)&(d['Off-ball']<50)&(d['min']>=100)
 if role in ['Wing','Forward']:d.loc[peers&flag,'review']=True
 score=d[C].values@W[j]
 adj=pd.Series(0.,index=d.index)
 if role in ['Wing','Forward']:
  med=rateDrive[peers].median()
  low=((med*d.drive-d.drivePass)/((d.drive+15)*med)).clip(0,1).fillna(0)
  weak=((60-d['Off-ball'])/20).clip(0,1)
  adj=cfg['connect']*low*weak
 if role=='Big':
  adj=cfg['big']*((55-d.Decisions)/15).clip(0,1)*((50-d.Playmaking)/30).clip(0,1)
 refmask=peers&(d.dribble>=15)
 base=d.share[refmask].median()
 typical=d.pps[refmask].median()
 heavy=((d.share-base)/.25).clip(0,1)
 poor=((typical-d.pps)/.3).clip(0,1)
 ordinary=((70-d['Shot selection'])/20).clip(0,1)
 cost=(cfg['shot']*heavy*poor*ordinary*d.dribble/(d.dribble+25)).fillna(0)
 assert (cost[(d.pps>=typical)|(d.share<=base)|(d['Shot selection']>=70)]==0).all()
 d.loc[d.position==role,'shotCost']=cost[d.position==role]
 adj=(adj+cost).clip(upper=5)
 d[role+"Penalty"]=adj
 d.loc[d.position==role,'adjustment']=adj[d.position==role]
 score=score-adj
 med=d.ts[peers&(d.tsa>=40)].median()
 gap=((d.blend-med)*(d.tsa+d.priorN)/(d.tsa+d.priorN+45)).fillna(0)
 eff=(50+gap*cfg['scale']).clip(0,100)
 extra=cfg['extra']*(-gap).clip(0,.1)*((70-d['Shot selection'])/20).clip(0,1)
 bonus=d.bonus if role!='Big' else d.bonus*0
 score=score+cfg['eff']*(eff-50)-cfg['pb']*(d.Possession-50)-extra+bonus
 d[role+'Eff']=eff
 d[role+'Extra']=extra
 ref=np.sort(score[(d.position==role)&(d['min']>=100)])
 pct=100*(np.searchsorted(ref,score,'left')+np.searchsorted(ref,score,'right'))/(2*len(ref))
 d[role]=(50+(pct-50)*d['min']/(d['min']+75)).round().astype(int)
d['Efficiency']=[r[r.position+'Eff'] for _,r in d.iterrows()]

assert d.id.is_unique and (d['min']>0).sum()>4500
assert d[['Efficiency']+pos].apply(lambda x:x.between(0,100)).all().all()
players={r.id:[int(r[r.position]),round(r.Efficiency,2)] for _,r in d.iterrows()}
assert all(players[k][0]==50 for k in d[d['min']==0].id)
obj=dict(season=2027,version=5,through=day,synergyThrough=stamp,fields=['systemFit','efficiency'],count=len(players),players=players)
if dest.exists():assert read(dest)['through']<=day
t=dest.with_suffix('.tmp')
t.write_text(json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False))
os.replace(t,dest)
print(day,len(players))
