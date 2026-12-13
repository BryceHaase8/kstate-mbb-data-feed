'use strict';
const assert=require('node:assert/strict');
const V=require('./playmaking_v01.cjs');
const held=p=>Number(p.key.split(':')[0])%128>=96;
const sum=(a,f)=>a.reduce((s,p)=>s+f(p),0);
// Calibrate the current-season contribution on a separate November interval.
// The extra prior decays to zero at 100 minutes, preserving established grades.
function adjust(b,t,p,m,w){
 const prior=p.h?(40*p.h.ast+m.mu*m.history)/(p.h.min+m.history):m.mu;
 const n=t.min+(p.h?m.returning:m.fresh);
 const extra=w*Math.max(0,1-t.min/100);
 return (b*n+prior*extra)/(n+extra);
}
function sample(people,m){
 return people.flatMap(p=>{
  const t=V.stats(p,'2026-11-21'),y=V.stats(p,'2026-12-07','2026-11-21');
  if(!t.min||t.min>=100||!y.min)return [];
  const prior=p.h?(40*p.h.ast+m.mu*m.history)/(p.h.min+m.history):m.mu;
  const w=p.h?m.returning:m.fresh;
  return [{p,t,y,b:(40*t.ast+w*prior)/(t.min+w)}];
 });
}
function loss(rows,m,w){
 return Math.sqrt(sum(rows,r=>r.y.min*(40*r.y.ast/r.y.min-adjust(r.b,r.t,r.p,m,w))**2)/sum(rows,r=>r.y.min));
}
function fit(people){
 const m=V.fit(people),rows=sample(people.filter(p=>!held(p)),m);
 const extra={};
 for(const key of ['fresh','returning']){
  const group=rows.filter(r=>(r.p.h?'returning':'fresh')===key);
  assert(group.length>30);
  extra[key]=[0,25,50,100,200,400].sort((a,b)=>loss(group,m,a)-loss(group,m,b))[0];
 }
 return {...m,extra};
}
function run(people){
 const model=fit(people);
 const test=sample(people.filter(held),model),checks={};
 for(const key of ['fresh','returning']){
  const group=test.filter(r=>(r.p.h?'returning':'fresh')===key);
  checks[key]=[group.length,loss(group,model,0),loss(group,model,model.extra[key])];
 }
 return {checks};
}
module.exports={run};
