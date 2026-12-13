// Current grades 13 and 14. Preserve v0.1 efficiency and fit independent usage references.
'use strict';
const assert=require('node:assert/strict');
const S=require('./screening_v01.cjs'),P=require('./post_v01.cjs'),O=require('./off_ball_data.cjs');
const skills={screen:S,post:P};
function load(root,syn){
 return {screen:S.load(root,syn),post:P.load(root,syn),minutes:O.load(root,syn)};
}
function exposures(input,skill,date){
 const minutes=new Map(input.minutes.map(r=>[r.key,r]));
 const teams=new Set(input[skill].filter(p=>S.points(p.reports[date]?.all)!==null).map(p=>p.team));
 return input[skill].map(p=>{
  const o=minutes.get(p.key),r=p.reports[date]??{},n=r.all?.n??0;
  const min=S.sum((o?.logs??[]).filter(g=>g.date<=date),g=>g.min);
  // Missing rows are only a low-use proxy with same-date player and team evidence.
  const linked=Object.keys(o?.reports[date]??{}).length>0||Object.keys(r).length>0;
  const known=!!(min>0&&o?.team===p.team&&teams.has(p.team)&&
   (r.all?S.points(r.all)!==null:linked&&!(skill==='screen'&&(r.roll||r.pop||r.terminal))));
  return {key:p.key,min,n,known,role:Math.max(r.roll?.n??0,r.pop?.n??0)};
 });
}
function fit(input){
 const models={};
 for(const [k,F] of Object.entries(skills)){
  const ref=exposures(input,k,S.anchor).filter(r=>!S.held(r)&&r.known&&r.min>=100);
  const rate=f=>40*S.sum(ref,f)/S.sum(ref,r=>r.min);
  models[k]={base:F.fit(input[k]),rate:rate(r=>r.n),roleRate:k==='screen'?rate(r=>r.role):null};
  assert(models[k].rate>0&&(k==='post'||models[k].roleRate>0));
 }
 return models;
}
function adjust(row,x,m){
 const {min,n,known,role}=x;
 assert(row.key===x.key);
 const per40=known?40*n/min:null;
 // Give a specialist credit for either rolls or pops without pooling overlapping reports.
 const relative=known?Math.max(per40/m.rate,m.roleRate?40*role/min/m.roleRate:0):null;
 const weight=Math.max(0,Math.min(1,(min-100)/200));
 const deduction=known?Math.round(20*weight*Math.max(0,1-relative)):0;
 const grade=Math.max(0,row.grade-deduction);
 return {...row,minutes:min,per40,usage:!known?'unknown':n?'reported':'inferred_low',
  efficiencyGrade:row.grade,efficiencyPercentile:row.percentile,
  deduction:row.grade-grade,grade,percentile:null};
}
function score(input,models,date=S.end){
 const out={};
 for(const [k,F] of Object.entries(skills)){
  const x=exposures(input,k,date),m=models[k];
  const rows=F.score(input[k],m.base,date).map((r,i)=>adjust(r,x[i],m));
  const pool=rows.filter(r=>r.n||r.deduction).sort((a,b)=>a.grade-b.grade);
  for(let i=0,j;i<pool.length;i=j){
   j=i+1;while(j<pool.length&&pool[j].grade===pool[i].grade)j++;
   for(let l=i;l<j;l++)pool[l].percentile=Math.round(50*(i+j)/pool.length);
  }
  out[k]=rows;
 }
 return out;
}
module.exports={load,fit,score,adjust,exposures};
