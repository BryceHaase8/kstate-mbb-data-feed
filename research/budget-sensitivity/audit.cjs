// Offline aggregate experiment. Uses pinned unmodified strategy.js. No callable pricing service.
const fs=require('node:fs'),assert=require('node:assert/strict'),model=require('./strategy')
const feed=require('./feed.json'), morning=require('./morning.json'), rows=Object.entries(feed.players)
const budgets=[6,8,10,11,12,13,15,18,20], M=1e6, anchor=11*M, methods=['signed','clip','fixedDiscount','scale','fixedReference']
const six=[['Rechsteiner',5103590,1,30],['Vice',5175357,5,25],['Alexander',5457338,1,20],['Malovec',5281366,3,22],['Abraham',5093403,3,18],['Gilhool',5311511,4,15]]
const round=Math.round,sum=a=>a.reduce((x,y)=>x+y,0),pct=(x,n)=>+(100*x/n).toFixed(2)
function dist(a){a.sort((a,b)=>a-b);return [0.1,.5,.9].map(q=>round(a[Math.floor(q*(a.length-1))]))}
function experiment(plan,p,j,m,b,A=anchor){
 const [c,i]=plan.slots[j-1],floor=plan.cost+feed.reserve,B=b*M
 const base=m*c,s=m*(p.impact-i)/(40*plan.gap),raw=base+s*(B-floor),ref=base+s*(A-floor)
 // Preserve tangent down to half baseline, then positive, smooth continuation.
 const held=ref>=base/2?ref:base/2*Math.exp((ref-base/2)/(base/2))
 return [raw,base+Math.max(0,s)*(B-floor),s>=0?raw:held,held*(B-feed.reserve)/(A-feed.reserve),held]
}
const report={players:rows.length,through:feed.through,methods,levels:{}}
assert.equal(new Set(rows.map(([id])=>id.split(':')[0])).size,rows.length)
for(const [level,plan] of Object.entries(feed.levels)){
 const threshold=feed.reserve+plan.cost,valid=budgets.filter(b=>b*M>threshold)
 const groups={},table=[],slopes=rows.map(([id,p])=>(p.impact-plan.slots[p.slot-1][1])*p.mpg/(40*plan.gap))
 for(let b of budgets){
  const live=model(feed,b*M,level),n=rows.length
  let zero=0,negative=0,missing=0,below=methods.map(()=>0)
  for(const [id,p] of rows){
   const q=live.quote(id)
   if(!live.available){assert.equal(q.value,null);missing++;continue}
   const v=experiment(plan,p,p.slot,p.mpg,b)
   assert.equal(q.value,v[0]<0?null:round(v[0]))
   if(q.value===null)missing++
   if(q.value===0)zero++
   if(v[0]<0)negative++
   v.forEach((x,i)=>{if(x>=0&&round(x)<q.market)below[i]++})
  }
  table.push({b,zero,negative,missing,belowMarket:live.available?below:null})
 }
 let endpoints=0,declines=0,rawDown=0,altBad=0,altZeros=0
 const comparisons=methods.map(()=>({down:0,up:0,same:0,shareDown:0,buyToPass:0,passToBuy:0}))
 for(const [id,p] of rows){
  const v=valid.map(b=>experiment(plan,p,p.slot,p.mpg,b)),a=v[valid.indexOf(11)],z=v[valid.indexOf(13)],price=p.prices[plan.index]
  const down=z[0]<a[0];rawDown+=down
  if(z[0]>=0&&a[0]>=0){endpoints++;declines+=round(z[0])<round(a[0])}
  for(let i=1;i<v.length;i++)for(let k=1;k<methods.length;k++){
   if(v[i][k]<v[i-1][k]||v[i][k]<0)altBad++
   if(round(v[i][k])===0)altZeros++
  }
  for(let k=0;k<methods.length;k++){
   if(a[k]<0||z[k]<0)continue
   const t=comparisons[k]
   t[z[k]<a[k]?'down':z[k]>a[k]?'up':'same']++
   t.shareDown+=z[k]/13<a[k]/11
   t.buyToPass+=a[k]>=price&&z[k]<price
   t.passToBuy+=a[k]<price&&z[k]>=price
  }
  for(const g of ['all',['','G','G','W','F','C'][p.slot],p.impact<0?'negative':p.impact<2?'0to2':p.impact<4?'2to4':'4plus',p.mpg>=25?'starter':p.mpg>=10?'rotation':'reserve',...(price<=250000&&p.mpg<10?['cheapReserve']:[])]){
   const h=groups[g]??={d:[],count:0,down:0}
   h.count++;h.down+=down;h.d.push(z[0]-a[0])
  }
 }
 for(const h of Object.values(groups)){h.pct=pct(h.down,h.count);h.changes=dist(h.d);delete h.d}
 assert.equal(altBad,0)
 report.levels[level]={threshold:round(threshold),table,groups,rawDown,endpoints,declines,altBad,altZeros,comparisons}
}
function playerCases(f){
 return six.map(([name,i,j,m])=>{
 const id=i+':2306',p=f.players[id],plan=f.levels.base
 const quotes=[11,12,13].map(b=>model(f,b*M).quote(id,[[j,m]]).value)
 const s=m*(p.impact-plan.slots[j-1][1])/(40*plan.gap)
 return {name,j,m,impact:p.impact,quotes,change:round(s*M),cross:s<0?round(plan.cost+f.reserve-m*plan.slots[j-1][0]/s):null,alt13:experiment(plan,p,j,m,13).map(round),default: [11,13].map(b=>model(f,b*M).quote(id).value)}
 })
}
report.current=playerCases(feed);report.morning=playerCases(morning)
const plan=feed.levels.base
// Matched hypothetical rotations. Two players per position, exactly 40 minutes per slot.
// Require the weighted slot Impact to equal its replacement benchmark plus one fifth of the aggregate gap.
let state=123
const pick=a=>a[(state=Math.imul(state,1664525)+1013904223>>>0)%a.length]
const teams=[]
for(let t=0;t<500;t++){
 const team=[]
 for(let j=1;j<=5;j++){
  const pos=j===2?1:j,base=plan.slots[j-1][1],target=base+plan.gap/5
  const a=rows.filter(([id,p])=>p.slot===pos&&p.mpg>=10&&!team.some(r=>r.id===id))
  const [id,p]=pick(a.filter(([,p])=>p.impact<target))
  const [id2,q]=pick(a.filter(([,p])=>p.impact>target))
  const m=40*(q.impact-target)/(q.impact-p.impact)
  team.push({id,p,j,m},{id:id2,p:q,j,m:40-m})
 }
 teams.push(team)
}
report.benchmark={}
for(const b of budgets.filter(b=>b*M>plan.cost+feed.reserve)){
 const gaps=teams.map(team=>{
  const v=team.map(({p,j,m})=>experiment(plan,p,j,m,b))
  return methods.map((_,i)=>sum(v.map(x=>x[i]))+feed.reserve-b*M)
 })
 assert.ok(gaps.every(g=>Math.abs(g[0])<.001))
 report.benchmark[b]=methods.map((_,k)=>dist(gaps.map(g=>g[k])))
}
report.anchors=[10,11,12,13].map(A=>({A,at13:six.map(([,id,j,m])=>round(experiment(plan,feed.players[id+':2306'],j,m,13,A*M)[2])),gap13:dist(teams.map(team=>sum(team.map(({p,j,m})=>experiment(plan,p,j,m,13,A*M)[2]))+feed.reserve-13*M))}))
// Empirical normalization experiment: reserve the reference quotes and distribute
// only incremental dollars above $11m to positive signed credits.
const train=teams.slice(0,250),test=teams.slice(250)
const credits=train.map(a=>sum(a.map(({p,j,m})=>Math.max(0,(p.impact-plan.slots[j-1][1])*m/(40*plan.gap)))))
const factor=1/(sum(credits)/credits.length)
report.factor=factor
report.normalized={}
for(const [level,pl] of Object.entries(feed.levels)){
 const valid=budgets.filter(b=>b*M>pl.cost+feed.reserve)
 const candidate=(p,j,m,b)=>{
 const held=experiment(pl,p,j,m,11)[4],pos=Math.max(0,(p.impact-pl.slots[j-1][1])*m/(40*pl.gap))
 return b<11?held*(b*M-feed.reserve)/(anchor-feed.reserve):held+(b-11)*M*factor*pos
 }
 const byBudget=valid.map(b=>{
 const v=rows.map(([,p])=>candidate(p,p.slot,p.mpg,b))
 const t=test.map(a=>sum(a.map(({p,j,m})=>candidate(p,j,m,b)))+feed.reserve-b*M)
 const same=test.map(a=>sum(a.map(({p,j,m})=>experiment(pl,p,j,m,b)[2]))+feed.reserve-b*M)
 const above=v.filter((x,i)=>x>=rows[i][1].prices[pl.index]).length
 const changes=v.map((x,i)=>x-candidate(rows[i][1],rows[i][1].slot,rows[i][1].mpg,11))
 return {b,zero:v.filter(x=>round(x)===0).length,above,gaps:dist(t),unscaledGaps:dist(same),changes:dist(changes)}
 })
 let shareDown=0,lower=0,orderErrors=0
 for(const [,p] of rows){
 const q=b=>candidate(p,p.slot,p.mpg,b)
 shareDown+=q(11)/11>q(13)/13
 valid.forEach((b,i)=>{if(i&&q(b)<q(valid[i-1]))lower++})
 }
 for(const j of [1,3,4,5]){
 const ranked=rows.filter(([,p])=>p.slot===j).map(x=>x[1]).sort((x,y)=>x.impact-y.impact)
 for(const b of valid)for(let i=1;i<ranked.length;i++)orderErrors+=candidate(ranked[i],j,20,b)<candidate(ranked[i-1],j,20,b)
 }
 assert.equal(lower+orderErrors,0)
 report.normalized[level]={byBudget,shareDown,lower,orderErrors,at13:six.map(([,id,j,m])=>round(candidate(feed.players[id+':2306'],j,m,13)))}
}
report.roleChecks={}
for(const m of [8,18,30]){
 let down=0,below=0
 for(const [id,p] of rows){
 const q=b=>model(feed,b*M).quote(id,[[p.slot,m]])
 down+=q(11).value!==null&&q(13).value!==null&&q(13).value<q(11).value
 below+=q(13).value===null
 }
 report.roleChecks[m]={down,below}
}
const id='5281366:2306'
report.split=[11,13].map(b=>model(feed,b*M).quote(id,[[3,11],[4,11]],700000))
assert.equal(model(feed,11*M).quote(id,[[3,0]]).value,0)
// School proxy: proportional feed minutes within position, individual cap of 40.
const schools=Object.values(Object.groupBy(rows,([id])=>id.split(':')[1])).map(a=>{
 const t=[]
 for(let j of [1,3,4,5]){
 let rem=j===1?80:40
 const list=a.filter(([,p])=>p.slot===j).map(([,p])=>p).sort((p,q)=>q.mpg-p.mpg)
 if(list.length*40<rem)return null
 while(list.length&&rem>1e-7){
 const m=Math.min(40,rem*list[0].mpg/sum(list.map(p=>p.mpg)))
 t.push({p:list.shift(),m,j});rem-=m
 }
 }
 return t
}).filter(Boolean)
report.school={n:schools.length}
for(const b of [11,13,20]){
 const v=schools.map(t=>{
 const a=t.map(({p,j,m})=>{
 const x=experiment(plan,p,j,m,b)
 return [x[0],x[2],x[4]+factor*(x[1]-m*plan.slots[j-1][0])*(b-11)/(b-(plan.cost+feed.reserve)/M)]
 })
 return [sum(a.map(x=>x[0])),sum(a.map(x=>x[1])),sum(a.map(x=>x[2])),a.some(x=>x[0]<0)]
 })
 report.school[b]={signedRaw:dist(v.map(x=>x[0])),fixedDiscount:dist(v.map(x=>x[1])),normalized:dist(v.map(x=>x[2])),withNull:v.filter(x=>x[3]).length}
}
fs.writeFileSync('results.json',JSON.stringify(report,null,2))
