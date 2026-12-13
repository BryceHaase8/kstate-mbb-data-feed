'use strict';
const assert=require('node:assert/strict');
const {actions,load,latest}=require('./interior_data.cjs');
const V=require('./perimeter_v01.cjs'),W=require('./perimeter_v02.cjs');
const {held,start,anchor,end,sum}=require('./screening_v01.cjs');
function sample(a,date){
 return a.map(p=>{
  const c=Object.fromEntries(actions.map(k=>[k,V.counts(p.reports[date]?.[k])]));
  const logs=(p.logs??[]).filter(g=>g.date<=date);
  return {p,c,min:sum(logs,g=>g.min),pf:sum(logs,g=>g.pf)};
 });
}
function future(rows,date,k='post'){
 return V.future(rows.map(r=>({...r,c:{drive:r.c[k]},p:{team:r.p.team,key:r.p.key,
  reports:{[date]:{drive:r.p.reports[date]?.[k]}}}})),date);
}
function features(rows,m){
 const parts=W.estimateActions(rows,actions,m.actions);
 return rows.map((r,i)=>{
  const {post,big}=parts[i],x={post:post?.z??0,big:big?.z??0,
   ppc:post?.ppc!=null?(m.ppc-post.ppc)*post.n/(post.n+20):0,
   pf:40*(m.pf*r.min-r.pf)/(r.min+100)};
  return {...r,parts:parts[i],x};
 });
}
function reference(rows){
 const valid=rows.filter(r=>r.c.post?.ppc!=null);
 return {actions:W.fitActions(rows,actions),pf:sum(rows,r=>r.pf)/sum(rows,r=>r.min),
  ppc:sum(valid,r=>r.c.post.ppc*r.c.post.n)/sum(valid,r=>r.c.post.n)};
}
function trial(a){
 const rows=sample(a.filter(r=>!held(r)),start),m=reference(rows);
 const dev=future(features(rows,m),end);
 assert(dev.length>=100);
 const keys=['post','big','ppc','pf'],beta={post:0,big:0,ppc:0,pf:0};
 for(let i=0;i<40;i++)for(const k of keys){
  const num=sum(dev,r=>r.w*r.x[k]*(r.parts.post.baseline-r.target-sum(keys,j=>j===k?0:r.x[j]*beta[j])));
  beta[k]=Math.max(0,num/(sum(dev,r=>r.w*r.x[k]**2)+1));
 }
 const slope=Math.max(0,sum(dev,r=>r.w*r.x.post*(r.parts.post.baseline-r.target))/
  (sum(dev,r=>r.w*r.x.post**2)+1));
 return {beta,slope};
}
module.exports={sample,future,features,reference,trial};
function fit(a){
 const train=a.filter(p=>!held(p));
 return {...reference(sample(train,anchor)),...trial(train)};
}
function forecast(post,m){
 return post?Math.max(0,Math.min(1,post.baseline-m.slope*post.z)):null;
}
function score(a,m,date=latest.through){
 const rows=features(sample(a,date),m);
 const out=rows.map(({p,parts,min,pf})=>{
  const {post,big}=parts,n=post?.n??0;
  const grade=post?.grade??55;
  assert(Number.isInteger(grade)&&grade>=0&&grade<=100);
  return {forecast:forecast(post,m),bigRimPPC:big?p.reports[date].big.rimPPC??null:null,key:p.key,name:p.name,team:p.team,date,n,grade,percentile:null,parts,
   pf40:min?40*pf/min:null,minutes:min,bigMatchupGrade:big?.grade??null,
   evidence:n>=10?'observed':n?'limited':'population',validation:'descriptive_only'};
 });
 const pool=out.filter(r=>r.n).sort((a,b)=>a.parts.post.z-b.parts.post.z);
 for(let i=0,j;i<pool.length;i=j){
  j=i+1;while(j<pool.length&&pool[j].parts.post.z===pool[i].parts.post.z)j++;
  for(let h=i;h<j;h++)pool[h].percentile=Math.round(50*(i+j)/pool.length);
 }
 return out;
}
module.exports={load,latest,sample,future,features,forecast,fit,score};
