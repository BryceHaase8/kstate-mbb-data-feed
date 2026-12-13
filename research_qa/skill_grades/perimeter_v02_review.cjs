'use strict';
const assert=require('node:assert/strict');
const W=require('./perimeter_v02.cjs'),V=require('./perimeter_v01.cjs');
const {latest}=require('./perimeter_validation.cjs');
const {snapshots}=require('./perimeter_data.cjs');
const {diagnostics}=require('./perimeter_diagnostics.cjs');
const {interval}=require('./perimeter_review.cjs');
const {end,sum,held}=require('./screening_v01.cjs');
function review(a,cut=end,next=latest.through){
 assert(next>cut);
 const prior=a.map(p=>({...p,reports:Object.fromEntries(Object.entries(p.reports).filter(([d])=>d<=cut))}));
 const old=V.fit(prior),m=W.fit(prior),before=V.score(prior,old,cut),now=W.score(prior,m,cut);
 const results={};
 for(const k of W.actions){
  const rows=V.future(a.map((p,i)=>({p:{team:p.team,reports:{[next]:{drive:p.reports[next]?.[k]}}},
   c:{drive:before[i].context[k]},part:now[i].parts[k],v1:before[i],v2:now[i],isHeld:held(p)})),next);
  const estimate=r=>r.part.expected,base=r=>r.part.baseline;
  // Fractional boundary ties keep the upper and lower quintiles equally sized.
  function gap(key){
   const grade=r=>key==='component'?r.part.grade:r[key].grade;
   const sorted=rows.map(grade).sort((x,y)=>x-y);
   const tail=high=>{
    const threshold=sorted[high?sorted.length-1-Math.floor(rows.length/5):Math.floor(rows.length/5)];
    const diff=r=>(grade(r)-threshold)*(high?1:-1);
    const tie=(rows.length/5-rows.filter(r=>diff(r)>0).length)/rows.filter(r=>diff(r)===0).length;
    const weight=r=>r.w*(diff(r)===0?tie:Number(diff(r)>0));
    return sum(rows,r=>weight(r)*r.target)/sum(rows,weight);
   };
   return [tail(false),tail(true)];
  }
  assert(rows.length>0);
  const prev=r=>r.v1.teamBaseline-r.v1.containment;
  results[k]={players:rows.length,n:sum(rows,r=>r.w),national:V.loss(rows,()=>m[k].mu),
   team:V.loss(rows,base),model:V.loss(rows,estimate),vsTeam:interval(rows,base,estimate),
   oldTails:gap('v1'),newTails:gap('v2'),componentTails:gap('component')};
  if(k==='drive'){
   const sub=rows.filter(r=>r.isHeld);
   Object.assign(results[k],{original:V.loss(rows,prev),vsOriginal:interval(rows,prev,estimate),
    held:[sub.length,V.loss(sub,prev),V.loss(sub,estimate)]});
  }
 }
 const v1=diagnostics(a,old,next),v2=W.score(a,m,next);
 const describe=ps=>{
  const regular=ps.filter(r=>r.n>=20);
  const ranks=f=>{
   const sorted=regular.map(f).sort((a,b)=>a-b);
   const map=new Map();
   for(let i=0,j;i<sorted.length;i=j){
    j=i+1;while(j<sorted.length&&sorted[j]===sorted[i])j++;
    map.set(sorted[i],50*(i+j)/sorted.length);
   }
   return regular.map(r=>map.get(f(r)));
  };
  const full=ranks(r=>r.grade),omit=ranks(r=>r.without.screen??r.grade);
  const grades=ps.map(r=>r.grade).sort((x,y)=>x-y);
  return {meanRankShift:sum(full.map((v,i)=>Math.abs(v-omit[i])),x=>x)/full.length,distribution:[0,.1,.5,.9,1].map(q=>grades[Math.floor(q*(grades.length-1))]),
   coverage:ps.reduce((o,r)=>(o[r.evidence]=(o[r.evidence]||0)+1,o),{}),
   regular:regular.length,sensitive:regular.filter(r=>r.sensitive.length).length,
   screen:regular.filter(r=>r.sensitive.includes('screen')).length};
 };
 // Reproduce the rejected three-action trial on the same scale.
 const trial=v2.map(r=>{
  const combine=ks=>{
   const z=ks.map(k=>r.parts[k].z).sort((a,b)=>a-b),j=Math.floor(z.length/2);
   return W.gradeZ(z.length?(z[j]+z[z.length-1-j])/2:0);
  };
  const keys=Object.keys(r.parts);
  return {...r,grade:combine(keys),without:{screen:combine(keys.filter(k=>k!=='screen'))}};
 });
 return {results,v1:describe(v1),v2:describe(v2),trialScreenRankShift:describe(trial).meanRankShift};
}
module.exports={review};
if(require.main===module){
 const [root,syn,pin,through]=process.argv.slice(2);
 if(pin||through){
  assert(/^[0-9a-f]{40}$/.test(pin)&&/^\d{4}-\d\d-\d\d$/.test(through)&&through>latest.through);
  const a=V.load(root,syn,[...snapshots,latest,{pin,through}]);
  console.dir(review(a,latest.through,through),{depth:6});
 }else console.dir(review(W.load(root,syn)),{depth:6});
}
