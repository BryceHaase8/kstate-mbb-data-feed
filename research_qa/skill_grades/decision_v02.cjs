// Experimental film-review aid. Never infer an unobserved alternative.
'use strict';
const assert=require('node:assert/strict');
const V=require('./decision_v01.cjs'),D=require('./decision_data.cjs');
const {rating}=require('./shot_making_v01.cjs');
const {solve}=require('./rim_pressure_v01.cjs');
const {readGit}=require('./national_run.cjs');
const sum=(a,f)=>a.reduce((s,x)=>s+f(x),0);
const fold=p=>Math.floor(+p.key.split(':')[0]%128/32);
const shot='Ball Handler FGA 3PA';
function load(root,syn){
 const ep=file=>readGit(root,'f83b6961d06270bcdd20068c131fa5a612df60ce',file).text;
 const rows=require('./extract.cjs').parseCSV(ep('data/current_player_season_stats.csv'));
 const {by}=require('./espn_shooting_research.cjs').prepare(rows,JSON.parse(ep('data/roster_2027_advanced.json')));
 return D.load(root,syn).map(p=>({...p,history:(by.get(p.key.split(':')[0])||[]).filter(r=>r.season<2027)}));
}
function shooting(rows){
 const season=(p,y)=>p.history.find(r=>r.season===y);
 const ls=rows.map(p=>[season(p,2025),season(p,2026)]).filter(([a,b])=>a?.a&&b?.a);
 const avg=y=>sum(ls,t=>t[y].k)/sum(ls,t=>t[y].a);
 const mu=avg(0),next=avg(1),x=t=>(t[0].k-mu*t[0].a)/(100+t[0].a);
 const slope=sum(ls,t=>x(t)*(t[1].k-next*t[1].a))/sum(ls,t=>t[1].a*x(t)**2);
 return {mu:next,slope:Math.min(1,Math.max(0,slope))};
}
function personal(p,m){
 const h=p.history.find(r=>r.season===2026);
 return h?3*m.slope*(h.k-m.mu*h.a)/(100+h.a):0;
}
function workload(p,date,r){
 const a=p.logs.filter(g=>g[0]<=date),min=sum(a,g=>g[1]);
 if(!min)return null;
 return [1,...[2,4,5].map(i=>40*sum(a,g=>g[i])/(min+50)),40*r.n/(min+50)];
}
function riskFit(train,k){
 const A=Array.from({length:5},(_,i)=>Array.from({length:6},(_,j)=>i===j&&i?100:0));
 let shots=0,total=0;
 for(const p of train){
  const r=p.reports[D.first]?.[k];if(!r)continue;
  shots+=r.n*r.mix[shot]||0;total+=V.exposure(r);
  const z=workload(p,D.first,r);if(!z)continue;
  z.push(r.turnover/100);
  A.forEach((row,i)=>z.forEach((v,j)=>row[j]+=r.n*z[i]*v));
 }
 return {beta:solve(A),share:shots/total};
}
function fit(people){
 const base=V.fit(people);
 const contexts=base.models.map((_,f)=>{
  const train=people.filter(p=>fold(p)!==3&&fold(p)!==f);
  return {shoot:shooting(train),...Object.fromEntries(D.roles.map(k=>[k,riskFit(train,k)]))};
 });
 return {base,contexts};
}
function combine(actions,field){
 const rows=Object.values(actions);
 if(!rows.length)return 55;
 // Convex weights only. No joint sample size or independent repetitions assumed.
 return Math.round(sum(rows,a=>a.n*a[field])/sum(rows,a=>a.n));
}
function score(people,m,date=D.last){
 const old=V.score(people,m.base,date);
 return people.map((p,i)=>{
  const prev=old[i],ctx=m.contexts[fold(p)],actions={};
  for(const [k,a] of Object.entries(prev.actions)){
   const r=p.reports[date][k],ref=m.base.models[fold(p)][k];
   const x=workload(p,date,r),expected=x?Math.max(0,Math.min(1,sum([0,1,2,3,4],j=>x[j]*ctx[k].beta[j]))):null;
   const risk=expected===null?null:(r.turnover/100-expected)*r.n/(r.n+30);
   // Only this label uniquely identifies a self-taken three. Center on
   // the mix expected from peers, so ability alone gives no bonus.
   const adjustment=k==='pick'?personal(p,ctx.shoot)*(r.n*r.mix[shot]/a.n-ctx[k].share)*a.n/(a.n+ref.prior):0;
   const margin=a.margin+adjustment;
   const rate=v=>rating(v,m.base.points[k]);
   actions[k]={...a,adjustment,expected,risk,rawScore:rate(a.margin),score:rate(margin),
    riskTrial:rate(margin-(risk??0)*ref.mean)};
  }
  const proxy=combine(actions,'score'),riskTrial=combine(actions,'riskTrial');
  const values=Object.values(actions),range=values.filter(a=>a.n>=20).map(a=>a.score);
  assert(Number.isInteger(proxy)&&proxy>=0&&proxy<=100);
  return {...prev,actions,previous:prev.proxy,proxy,riskTrial,pooled:combine(actions,'rawScore'),
   families:values.length,supported:range.length,spread:range.length>=2?Math.max(...range)-Math.min(...range):null,
   reviewRisk:Math.abs(riskTrial-proxy)>=15};
 });
}
function run(people){
 const model=fit(people),players=score(people,model);
 const n=f=>players.filter(f).length;
 return {model,players,summary:{n:players.length,multiple:n(p=>p.families>1),supported:n(p=>p.supported>1),
  split:n(p=>p.spread>=25),versatilityMoved:n(p=>p.previous!==p.pooled),personalMoved:n(p=>p.pooled!==p.proxy),
  riskFlags:n(p=>p.reviewRisk),highLimited:n(p=>p.n<20&&p.proxy>=90),neutral:n(p=>!p.n)}};
}
module.exports={load,fit,score,run,combine,personal};
if(require.main===module)console.log(run(load(...process.argv.slice(2))).summary);
