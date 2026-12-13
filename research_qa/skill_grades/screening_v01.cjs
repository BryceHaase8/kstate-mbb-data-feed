'use strict';
const assert=require('node:assert/strict');
const {load,snapshots}=require('./screening_data.cjs');
const {scaleFor,rating}=require('./shot_making_v01.cjs');
const [start,,anchor,end]=snapshots.map(v=>v.through);
const held=p=>Number(p.key.split(':')[0])%128>=96;
const sum=(a,f)=>a.reduce((s,r)=>s+f(r),0);
function points(r){
 if(!r||!Number.isInteger(r.n)||r.n<=0||!Number.isFinite(r.ppc)||r.ppc<0||r.ppc>4)return null;
 const x=r.n*r.ppc;
 if(r.n>=1000)return x; // Rounded PPC no longer uniquely identifies integer points.
 return Math.abs(x-Math.round(x))<=.000501*r.n?Math.round(x):null;
}
function sample(a,date){
 return a.flatMap(p=>{
  const reports=p.reports[date],r=reports?.all,y=points(r);
  return y===null?[]:[{p,reports,n:r.n,y}];
 });
}
function delta(rows,date){
 return rows.flatMap(r=>{
  const b=r.p.reports[date]?.all,y=points(b);
  if(y===null||b.n<=r.n||y<r.y||y-r.y>4*(b.n-r.n))return [];
  return [{...r,w:b.n-r.n,target:(y-r.y)/(b.n-r.n)}];
 });
}
const mean=rows=>sum(rows,r=>r.y)/sum(rows,r=>r.n);
const predict=(r,m)=>(r.y+m.mu*m.k)/(r.n+m.k);
const loss=(rows,f)=>Math.sqrt(sum(rows,r=>r.w*(f(r)-r.target)**2)/sum(rows,r=>r.w));
function fit(a,minimum=30){
 const train=a.filter(p=>!held(p)),early=sample(train,start),mu=mean(early);
 const dev=delta(early,anchor);
 assert(dev.length>=100);
 const ks=[5,10,20,40,80,160,320,640,1280];
 const k=ks.sort((x,y)=>loss(dev,r=>predict(r,{mu,k:x}))-loss(dev,r=>predict(r,{mu,k:y})))[0];
 const ref=sample(train,anchor),m={mu:mean(ref),k};
 // Approximate underlying spread before shrinkage compresses the reference.
 const knots=scaleFor(ref.filter(r=>r.n>=minimum).map(r=>(predict(r,m)-m.mu)*Math.sqrt(1+k/r.n)));
 const median=knots.find(([,g])=>g===55)[0];
 return {...m,scale:knots.map(([x,g])=>[m.mu+x-median,g])};
}
function score(a,m,date=end,minimum=30){
 const obs=new Map(sample(a,date).map(r=>[r.p.key,r]));
 const out=a.map(({key,name,team})=>{
  const r=obs.get(key),n=r?.n??0,ppc=r?predict(r,m):null;
  const grade=r?rating(ppc,m.scale):55;
  assert(Number.isInteger(grade)&&grade>=0&&grade<=100);
  return {key,name,team,date,n,ppc,grade,percentile:null,evidence:n>=minimum?'observed':n?'limited':'population',
   context:r?.reports??{}};
 });
 const pool=out.filter(r=>r.n).sort((a,b)=>a.ppc-b.ppc);
 for(let i=0,j;i<pool.length;i=j){
  j=i+1;while(j<pool.length&&pool[j].ppc===pool[i].ppc)j++;
  for(let k=i;k<j;k++)pool[k].percentile=Math.round(50*(i+j)/pool.length);
 }
 return out;
}
module.exports={load,fit,score,points,sample,delta,loss,predict,held,start,anchor,end,sum};
