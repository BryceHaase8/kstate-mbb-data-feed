from season import *
print("conditional",f[3].intercept_,f[3].coef_,f[0])
json.dump(dict(intercept=f[3].intercept_[0],slope=f[3].coef_[0,0],shifts=shifts,game=a,sd=s),open('bidAudit/fit.json','w'))
out=[]
for y in [2025,2026]:
 fp=fit(D.index[D.year<y])
 C=read('now60/public/research_team_context.json')['teams'][str(y)]
 r=pd.read_csv(f'rosterV2/rank{y}.csv')
 margins={C[str(i.t)]['name']:i.po+i.pd for i in r.itertuples()}
 ranks=pd.Series(margins).rank(ascending=False)
 lg=[x for x in margins if C[next(k for k,v in C.items() if v['name']==x)]['conference']=='Big 12']
 assert len(lg)==16
 title,eps=bracket([margins[x] for x in lg],fp[0],y,8192)
 bids=set(read('tournaments/'+str(y)))
 assert len(bids)==68
 for i,(k,v) in enumerate(C.items()):
  name=v['name']
  if name not in margins or v['conference'] not in ['ACC','Big Ten','Big 12','Big East','SEC']:continue
  o,site,w=zip(*[(margins[u],site,w) for u,site,w in games[y,name].values() if u in margins])
  margin=margins[name]
  game=slate(margin,np.array(o),np.zeros(len(o)),np.array(site),sorted(margins.values())[-51],w)
  old,_,shared,_=est(margin,game,fp,i)
  if name in lg:
   j=lg.index(name);A,H,_=fp[0]
   win=(np.random.default_rng(2700+i).random((8192,len(o)))<expit(A*game[0]+H*game[1]+eps[:,j,None])).sum(1)
   wb=win+features(game,fp[0])[0]-sum(w)
   combined=np.where(title==j,1,fp[3].predict_proba(wb[:,None])[:,1]).mean()
  else:combined=shared
  out.append([y,name in lg,ranks[name],int(name in bids),old,shared,combined])
R=pd.DataFrame(out,columns=['yr','b12','r','bid','old','shared','combined'])
for label,B in [('all',R),('r40-120',R[R.r.between(40,120)]),('B12',R[R.b12]),*R.groupby('yr')]:
 print(label,len(B),B.bid.sum(),[(round(float(B[x].sum()),2),round(float(((B.bid-B[x])**2).mean()),4)) for x in ['old','shared','combined']])
 e=(B.bid-B.combined)**2-(B.bid-B.old)**2
 print(np.percentile(np.random.default_rng(23).choice(e,(5000,len(B))).mean(1),[2.5,97.5]))
