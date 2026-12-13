'use strict';
const assert=require('node:assert/strict');
const {solve}=require('./rim_pressure_v01.cjs');
const {scaleFor,rating}=require('./shot_making_v01.cjs');
const {first,last}=require('./decision_data.cjs');
const roles=['drive','pick','post','iso','screen'];
const start='2026-11-12',cut='2026-11-21';
const held=p=>Number(p.key.split(':')[0])%128>=96;
const sum=(a,f)=>a.reduce((s,p)=>s+f(p),0);
function stats(p,end,after=''){
 const a=p.logs.filter(([date])=>date<=end&&date>after);
 return [1,2,3,4,5].map(i=>sum(a,g=>g[i]));
}
const involvement=t=>t[3]+.44*t[4]+t[2];
const x=t=>[t[0]/40,t[1],t[3],t[4]];
function workload(rows){
 const A=Array.from({length:4},(_,i)=>Array.from({length:5},(_,j)=>i===j?1:0));
 for(const t of rows)if(t?.[0]){
  const z=[...x(t),t[2]];
  A.forEach((a,i)=>z.forEach((v,j)=>a[j]+=z[i]*v/t[0]));
 }
 return solve(A);
}
function expected(t,b){
 return Math.max(0,x(t).reduce((s,v,i)=>s+v*b[i],0));
}
function margin(p,t,m){
 const prior=p.h?40*(expected(p.h,m.h)-p.h[2])/(p.h[0]+m.history):0;
 const w=p.h?m.returning:m.fresh;
 return (40*(expected(t,m.b)-t[2])+prior*w)/(t[0]+w);
}
function baseFit(train){
 const rows=train.map(p=>({p,t:stats(p,start),y:stats(p,cut,start)})).filter(r=>r.y[0]);
 const b=workload(train.map(p=>stats(p,start))),h=workload(train.map(p=>p.h));
 let best=Infinity,m;
 for(const history of [200,500,1000,2000])for(const returning of [50,100,200,400])for(const fresh of [50,100,200,400]){
  const spec={b,h,history,returning,fresh};
  const loss=sum(rows,({p,t,y})=>y[0]*(40*(expected(y,b)-y[2])/y[0]-margin(p,t,spec))**2);
  if(loss<best){best=loss;m=spec;}
 }
 return m;
}
function context(p,date,m){
 const actions={};
 for(const k of roles){
  const r=p.reports[date]?.[k];if(!r||!r.n)continue;
  const peer=m.peers[k],weight=r.n/(r.n+30);
  actions[k]={opportunities:r.n,turnoverPct:r.turnover,peerPct:100*peer,
   signal:(peer-r.turnover/100)*weight};
 }
 const a=Object.values(actions);
 // Each action is a different view of the same workload.
 return {actions,z:a.length?sum(a,r=>r.signal)/a.length:0};
}
// Estimate incremental workload from Synergy action volumes only.
// Fit simultaneous regularized slopes so overlapping reports never add possessions.
function features(p,t,date){
 const a=p.reports[date]||{};
 return roles.map(k=>a[k]?40*a[k].n/(t[0]+100):null);
}
function difficultyFit(train,m){
 const rows=train.map(p=>{
  const t=stats(p,first);return {t,x:features(p,t,first)};
 }).filter(r=>r.t[0]);
 const center=roles.map((_,i)=>{
  const a=rows.filter(r=>r.x[i]!==null);
  return sum(a,r=>r.t[0]*r.x[i])/sum(a,r=>r.t[0]);
 });
 const penalty=sum(rows,r=>r.t[0]);
 const A=roles.map((_,i)=>Array.from({length:roles.length+1},(_,j)=>i===j?penalty:0));
 for(const {x,t} of rows){
  const z=x.map((v,i)=>v===null?0:v-center[i]);
  z.push(40*(t[2]-expected(t,m.b))/t[0]);
  A.forEach((a,i)=>z.forEach((v,j)=>a[j]+=t[0]*z[i]*v));
 }
 return {center,beta:solve(A)};
}
function difficulty(p,t,date,m){
 const {center,beta}=m.difficulty;
 return features(p,t,date).reduce((s,v,i)=>v===null?s:s+(v-center[i])*beta[i],0);
}
function fit(people){
 const train=people.filter(p=>!held(p)),m=baseFit(train);
 m.difficulty=difficultyFit(train,m);
 m.points=scaleFor(train.map(p=>({p,t:stats(p,cut)})).filter(r=>r.t[0]>=50).map(r=>margin(r.p,r.t,m)));
 m.peers={};
 for(const k of roles){
  const a=train.map(p=>p.reports[first]?.[k]).filter(Boolean);
  m.peers[k]=sum(a,r=>r.n*r.turnover/100)/sum(a,r=>r.n);
 }
 const rows=train.map(p=>({p,t:stats(p,first),y:stats(p,last,first),z:context(p,first,m).z}))
  .filter(r=>r.y[0]&&r.t[0]);
 // Learn only incremental risk after box-score evidence. Ridge equal to design energy.
 m.beta=Math.max(0,sum(rows,({p,t,y,z})=>z*(40*(expected(y,m.b)-y[2])-y[0]*margin(p,t,m)))/
  (2*sum(rows,r=>r.y[0]*r.z*r.z)||1));
 return m;
}
function estimate(p,t,m,date){
 const {actions,z}=context(p,date,m);
 const base=margin(p,t,m);
 const burden=difficulty(p,t,date,m);
 const value=base+burden*t[0]/(t[0]+(p.h?m.returning:m.fresh))+m.beta*z*t[0]/(t[0]+100);
 return {actions,base,value,burden};
}
function score(people,m,date=last){
 const players=people.map(p=>{
  const t=stats(p,date),r=estimate(p,t,m,date),neutral=!t[0]&&!p.h;
  const grade=neutral?55:rating(r.value,m.points);
  const types=p.events.filter(e=>e.date<=date).flatMap(e=>e.types);
  const total=involvement(t);
  assert(Number.isInteger(grade)&&grade>=0&&grade<=100&&types.length<=t[2]);
  return {key:p.key,name:p.name,team:p.team,...r,grade,without:neutral?55:rating(r.base,m.points),
   evidence:t[0]?(t[0]<100?'limited':'current'):p.h?'history':'population',
   minutes:t[0],tov:t[2],expected:expected(t,m.b)+r.burden*t[0]/40,involvement:total,tovPct:total?100*t[2]/total:null,
   attributed:types.length,pass:types.filter(k=>k==='pass').length,lost:types.filter(k=>k==='lost').length,
   recheck:grade>=90&&t[0]<100,percentile:null};
 });
 const pool=players.filter(p=>p.evidence!=='population').sort((a,b)=>a.value-b.value);
 for(let i=0,j;i<pool.length;i=j){
  j=i+1;while(j<pool.length&&pool[j].value===pool[i].value)j++;
  for(let k=i;k<j;k++)pool[k].percentile=Math.round(50*(i+j)/pool.length);
 }
 return players;
}
function validate(people,m,early,end,after){
 const rows=[];
 for(const p of people.filter(held)){
  const t=stats(p,early),y=stats(p,end,after);
  if(!y[0]||!t[0])continue;
  const r=estimate(p,t,m,early);
  rows.push({...r,w:y[0],target:40*(expected(y,m.b)-y[2])/y[0],neutral:0,raw:40*(expected(t,m.b)-t[2])/t[0]});
 }
 return {n:rows.length,rmse:Object.fromEntries(['neutral','raw','base','value'].map(k=>[k,
  Math.sqrt(sum(rows,r=>r.w*(r.target-r[k])**2)/sum(rows,r=>r.w))]))};
}
function workloadCheck(people,m){
 const rows=people.filter(held).map(p=>{
  const t=stats(p,first);
  return {min:t[0],d:difficulty(p,t,first,m),err:t[0]?40*(t[2]-expected(t,m.b))/t[0]:0};
 }).filter(r=>r.min);
 return {n:rows.length,rmse:[0,1].map(i=>Math.sqrt(sum(rows,r=>r.min*(r.err-i*r.d)**2)/sum(rows,r=>r.min)))};
}
function run(people){
 const model=fit(people),players=score(people,model);
 assert.equal(new Set(players.map(p=>p.key)).size,people.length);
 const count=f=>players.filter(f).length;
 const g=players.map(p=>p.grade).sort((x,y)=>x-y);
 return {players,model,summary:{workload:workloadCheck(people,model),n:players.length,coverage:count(p=>p.minutes&&Object.keys(p.actions).length),
  moved:count(p=>p.grade!==p.without),high:count(p=>p.grade>=90),highSparse:count(p=>p.recheck),
  evidence:Object.fromEntries(['current','limited','history','population'].map(k=>[k,count(p=>p.evidence===k)])),
  totals:['tov','attributed','pass','lost'].map(k=>sum(players,p=>p[k])),
  distribution:[0,.1,.25,.5,.75,.9,1].map(q=>g[Math.floor(q*(g.length-1))]),
  early:validate(people,model,cut,first,cut),late:validate(people,model,first,'2026-12-11',last)}};
}
module.exports={stats,fit,score,run,margin,expected,context};
if(require.main===module)console.log(run(require('./security_data.cjs').load(...process.argv.slice(2))).summary);
