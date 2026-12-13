'use strict';
const assert=require('node:assert/strict');
const V=require('./perimeter_v01.cjs');
const {end,held,sum}=require('./screening_v01.cjs');
const {snapshots}=require('./perimeter_data.cjs');
const {interval}=require('./perimeter_review.cjs');
const {corr}=require('./screening_review.cjs');
const latest={pin:'e006e239741996346332f9e7346333bb2e419d51',through:'2026-12-12'};
function load(root,syn){return V.load(root,syn,[...snapshots,latest]);}
const metric=(rows,f)=>sum(rows,r=>f(r)*r.w)/sum(rows,r=>r.w);
function validate(a){
 const date=latest.through;
 const old=a.map(p=>({...p,reports:Object.fromEntries(Object.entries(p.reports).filter(([d])=>d<=end))}));
 const m=V.fit(old),before=V.score(old,m),after=V.score(a,m,date);
 assert.deepEqual(V.fit(a),m);
 assert.deepEqual(before,V.score(a,m,end));
 assert.equal(new Set(after.map(r=>r.key)).size,5587);
 const rows=V.features(V.sample(a,end),m.mu,m.k);
 rows.forEach((r,i)=>{r.grade=before[i].grade;r.next=after[i].grade;});
 const test=V.future(rows,date);
 const national=()=>m.mu.drive.y,team=r=>national()-r.x.team,model=r=>team(r)-V.value(r,m);
 const methods={national,team,drive:r=>team(r)-r.x.drive,model,individual:r=>national()-V.value(r,m)};
 for(const k of Object.keys(m.beta))if(m.beta[k])methods['omit_'+k]=r=>model(r)+m.beta[k]*r.x[k];
 function evaluate(t){
  return {players:t.length,teams:new Set(t.map(r=>r.p.team)).size,n:sum(t,r=>r.w),
   errors:Object.fromEntries(Object.entries(methods).map(([k,f])=>[k,V.loss(t,f)])),
   vsTeam:interval(t,team,model),vsNational:interval(t,national,model),
   observed:metric(t,r=>r.target),expected:metric(t,model)};
 }
 const bands={};
 for(const [lo,hi] of [[0,44],[45,64],[65,100],[75,100]]){
  const t=test.filter(r=>r.grade>=lo&&r.grade<=hi);
  const pts=r=>{
   const b=V.counts(r.p.reports[date].drive),d=r.c.drive;
   return Math.round(b.ppc*b.n)-Math.round(d.ppc*d.n);
  };
  const valid=t.filter(r=>r.c.drive.ppc!=null&&r.p.reports[date].drive.ppc!=null&&pts(r)>=0&&pts(r)<=4*r.w);
  bands[lo]={players:t.length,n:sum(t,r=>r.w),observed:metric(t,r=>r.target),expected:metric(t,model),
   teamResidual:metric(t,r=>r.target-team(r)),ppc:metric(valid,r=>pts(r)/r.w)};
 }
 const swings=test.map(r=>Math.abs(r.grade-r.next)).sort((a,b)=>a-b);
 const regular=rows.filter(r=>r.c.drive?.n>=20);
 const sensitivity={};
 for(const k of Object.keys(m.beta))if(m.beta[k]){
  const alt=V.score(old,{...m,beta:{...m.beta,[k]:0}});
  const diff=before.map((r,i)=>r.n>=20?Math.abs(r.grade-alt[i].grade):null).filter(x=>x!==null);
  sensitivity[k]=[sum(diff,x=>x)/diff.length,diff.filter(x=>x>=10).length];
 }
 return {diagnostics:require("./perimeter_diagnostics.cjs").check(a,m,date),all:evaluate(test),held:evaluate(test.filter(r=>held(r.p))),regular:evaluate(test.filter(r=>r.c.drive.n>=20)),
  bands,sensitivity,regularN:regular.length,swings:[.5,.9,1].map(q=>swings[Math.floor(q*(swings.length-1))]),
  moved10:swings.filter(x=>x>=10).length,stability:corr(test,r=>r.grade,r=>r.next),
  coverage:after.reduce((o,r)=>(o[r.evidence]=(o[r.evidence]||0)+1,o),{})};
}
module.exports={validate,load,latest};
if(require.main===module)console.dir(validate(load(...process.argv.slice(2))),{depth:5});
