'use strict';
const assert=require('node:assert/strict');
const V=require('./perimeter_v01.cjs'),T=require('./perimeter_validation.cjs');
const {held,anchor,sum}=require('./screening_v01.cjs');
const {rating}=require('./shot_making_v01.cjs');
const actions=['drive','screen','iso'];
// Normal reference quantiles at the project's grade anchors, centered on 55.
const scale=[[-3,0],[-2.576,1],[-1.645,20],[-.674,40],[0,55],[.674,70],[1.282,85],[1.881,95],[2.576,99],[3,100]];
function fit(a){
 const rows=V.sample(a.filter(p=>!held(p)),anchor);
 return fitActions(rows,actions);
}
function fitActions(rows,actions){
 return Object.fromEntries(actions.map(k=>{
  const valid=rows.filter(r=>r.c[k]),total=sum(valid,r=>r.c[k].n);
  const mu=sum(valid,r=>r.c[k].y)/total;
  // Distinct pairs for one player vs pairs of different teammates.
  let self=0,pairs=0,cross=0,other=0;
  const teams=new Map();
  for(const {p,c} of valid){
   const {n,y}=c[k],z=y-n*mu,g=teams.get(p.team)??{n:0,z:0};
   self+=z*z-y*(1-mu)**2-(n-y)*mu**2;pairs+=n*(n-1);
   cross+=z*g.z;other+=n*g.n;
   g.z+=z;g.n+=n;teams.set(p.team,g);
  }
  assert(pairs>0&&other>0&&mu>0&&mu<1);
  const shared=Math.max(0,cross/other),individual=Math.max(0,self/pairs-shared);
  const noise=mu*(1-mu)-shared-individual;
  assert(noise>0);
  return [k,{mu,shared,individual,noise}];
 }));
}
function score(a,m,date=T.latest.through){
 const rows=V.sample(a,date);
 const estimates=estimateActions(rows,actions,m);
 const out=rows.map(({p,c},i)=>{
  const parts=estimates[i];
  const keys=['drive','iso'].filter(k=>parts[k]);
  // Blend standardized estimates only. No cross-report possession sums.
  // Balanced two-task reference. Missing tasks stay at the prior.
  const combine=ks=>rating(sum(ks,k=>parts[k].z)/2,scale);
  const grade=combine(keys),without=Object.fromEntries(keys.map(k=>[k,combine(keys.filter(j=>j!==k))]));
  const sensitive=keys.filter(k=>Math.abs(grade-without[k])>=10);
  const n=c.drive?.n??0;
  return {key:p.key,name:p.name,team:p.team,date,n,grade,parts,without,sensitive,
   evidence:!keys.length?'population':!n?'support_only':n<20||keys.length<2?'limited':'observed',
   matchups:{guard:c.guard,wing:c.wing},validation:'descriptive_only',percentile:null};
 });
 const pool=out.filter(r=>r.evidence!=='population').sort((a,b)=>a.grade-b.grade);
 for(let i=0,j;i<pool.length;i=j){
  j=i+1;while(j<pool.length&&pool[j].grade===pool[i].grade)j++;
  for(let k=i;k<j;k++)pool[k].percentile=Math.round(50*(i+j)/pool.length);
 }
 return out;
}
function estimateActions(rows,actions,m){
 const teams=new Map();
 // Estimate shared context using precision-weighted teammates, excluding the player.
 for(const {p,c} of rows)for(const k of actions)if(c[k]){
  const {n,y}=c[k],{individual,noise}=m[k],den=noise+n*individual;
  const key=p.team+'|'+k,g=teams.get(key)??{n:0,y:0};
  g.n+=n/den;g.y+=y/den;teams.set(key,g);
 }
 return rows.map(({p,c})=>{
  const parts={};
  for(const k of actions)if(c[k]){
   const {n,y}=c[k],{mu,shared,individual,noise}=m[k],den=noise+n*individual;
   const g=teams.get(p.team+'|'+k),precision=1+shared*(g.n-n/den);
   const baseline=(mu+shared*(g.y-y/den))/precision;
   const variance=shared/precision;
   const reliability=individual*n/(den+variance*n);
   const effect=reliability*(baseline-y/n);
   const z=individual>0?effect/Math.sqrt(individual):0;
   parts[k]={...c[k],baseline,reliability,expected:baseline-effect,z,grade:rating(z,scale)};
  }
  return parts;
 });
}
module.exports={fitActions,estimateActions,fit,score,actions,load:T.load,gradeZ:z=>rating(z,scale)};
