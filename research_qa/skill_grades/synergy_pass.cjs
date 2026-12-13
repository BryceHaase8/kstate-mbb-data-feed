// Experimental offsets only. Fitted parameters and player rows stay in memory.
'use strict';
const assert=require('node:assert/strict');
const {solve}=require('./rim_pressure_v01.cjs');
const {panel,rating}=require('./synergy_panel.cjs');
const sum=(a,fn)=>a.reduce((s,r)=>s+fn(r),0);
const clip=(x,l,h)=>Math.min(h,Math.max(l,x));
const skills=['making','pressure','finishing','threat','mid','shooting'];
function input(r,c){
 const t=r.signals[c.name];
 if(r.skill==='making')return t?.value??0;
 return t?clip((t.value-c.mean)/c.sd,-3,3)*t.n/(t.n+20):0;
}
function fit(train,penalty=1){
 const cols=[];
 for(const name of new Set(train.flatMap(r=>Object.keys(r.signals)))){
  const a=train.filter(r=>r.signals[name]);
  if(new Set(a.map(r=>r.k)).size<30)continue;
  const n=sum(a,r=>r.w),mean=sum(a,r=>r.w*r.signals[name].value)/n;
  const sd=Math.sqrt(sum(a,r=>r.w*(r.signals[name].value-mean)**2)/n);
  if(sd>1e-9)cols.push({name,mean,sd});
 }
 const ridge=penalty*sum(train,r=>r.w);
 const matrix=cols.map((_,i)=>Array.from({length:cols.length+1},(_,j)=>i===j?ridge:0));
 for(const r of train){
  const z=cols.map(c=>input(r,c));z.push(r.y-r.b);
  matrix.forEach((row,i)=>z.forEach((v,j)=>row[j]+=r.w*z[i]*v));
 }
 let beta=solve(matrix);
 // Standalone difficulty adjustments already include sample shrinkage.
 // Keep their original units and restrict the ensemble to a convex blend.
 if(train[0]?.skill==='making'){
  beta=beta.map(v=>Math.max(0,v));
  const divisor=Math.max(1,sum(beta,v=>v));
  beta=beta.map(v=>v/divisor);
 }
 return {cols,beta};
}
function score(r,model){
 const terms={};
 model.cols.forEach((c,i)=>{
  if(model.beta[i]&&r.signals[c.name])terms[c.name]=input(r,c)*model.beta[i];
 });
 let value=r.b+sum(Object.values(terms),x=>x);
 if(r.skill!=='making')value=clip(value,0,['pressure','threat'].includes(r.skill)?Infinity:1);
 return {...r,value,terms};
}
function loss(rows,field){
 const rate=['pressure','threat','making'].includes(rows[0].skill);
 const mse=sum(rows,r=>r.w*((r.y-r[field])**2+(rate?0:r.y*(1-r.y))))/sum(rows,r=>r.w);
 return rate?Math.sqrt(mse):mse;
}
// Approximate paired interval for change in squared loss, clustered by athlete.
// Conditional on these fits, ignoring shared games and training-set dependence.
function interval(rows){
 const groups=new Map(),w=sum(rows,r=>r.w);
 for(const r of rows){
  const id=r.k.split(':')[0],a=groups.get(id)||[0,0];
  a[0]+=r.w*((r.y-r.value)**2-(r.y-r.b)**2);a[1]+=r.w;
  groups.set(id,a);
 }
 const a=[...groups.values()],d=sum(a,x=>x[0])/w;
 const h=1.96*Math.sqrt(sum(a,x=>(x[0]-d*x[1])**2)*a.length/(a.length-1))/w;
 return [d-h,d+h].map(v=>+v.toFixed(8));
}
function compare(rows){
 const fields=['b','value'];
 if(rows[0].skill==='making')fields.push('old');
 return Object.fromEntries(fields.map(f=>[f,+loss(rows,f).toFixed(7)]));
}
function run({rows,scales},penalty=1){
 const players={},summary={},models={};
 for(const skill of skills){
  const pool=rows.filter(r=>r.skill===skill),train=pool.filter(r=>r.date);
  const latest=pool.filter(r=>!r.date),test=[],forward=[];
  const date=train.map(r=>r.date).sort().at(-1);
  models[skill]=[];
  for(let f=0;f<4;f++){
   const other=train.filter(r=>r.f!==f),held=train.filter(r=>r.f===f);
   const model=models[skill][f]=fit(other,penalty);
   test.push(...held.map(r=>score(r,model)));
   const earlier=fit(other.filter(r=>r.date<='2026-12-09'),penalty);
   forward.push(...held.filter(r=>r.date===date).map(r=>score(r,earlier)));
  }
  const grades=[],moves=[],used=r=>Object.keys(r.terms).length>0;
  let coverage=0;
  for(const r of latest){
   const q=score(r,models[skill][r.f]),g=rating(skill,q.value,scales);
   assert.ok(Number.isInteger(g)&&g>=0&&g<=100);
   if(!used(q))assert.equal(g,r.g);
   coverage+=+used(q);
   grades.push(g);moves.push(Math.abs(g-r.g));
   const out=players[r.k]??={};
   assert.ok(!out[skill]);
   out[skill]={grade:g,forecast:q.value,baseline:r.g,priorGrade:rating(skill,r.old,scales),
    exposure:r.n??0,evidence:!r.n?'no_current_exposure':used(q)?'context':'baseline_only',
    context:r.signals,contributions:q.terms};
  }
  grades.sort((a,b)=>a-b);
  summary[skill]={n:grades.length,coverage,moved:moves.filter(Boolean).length,max:Math.max(...moves),
   distribution:[0,.1,.25,.5,.75,.9,1].map(v=>grades[Math.floor(v*(grades.length-1))]),
   available:latest.filter(r=>Object.keys(r.signals).length).length,interval:interval(test),test:test.length,across:compare(test),later:forward.length,forward:compare(forward),
   without:Object.fromEntries([...new Set(test.flatMap(r=>Object.keys(r.terms)))].map(name=>{
    const dropped=test.map(r=>({...r,omit:r.value-(r.terms[name]||0)}));
    return [name,+loss(dropped,'omit').toFixed(7)];
   })),
   inputs:models[skill].map(m=>m.cols.length)};
 }
 for(const p of Object.values(players))assert.equal(Object.keys(p).length,6);
 return {players,models,summary};
}
module.exports={fit,score,run};
if(require.main===module){
 const x=require('./synergy_pass_data.cjs').load(...process.argv.slice(2));
 console.log(JSON.stringify(run(panel(x)).summary,null,2));
}
