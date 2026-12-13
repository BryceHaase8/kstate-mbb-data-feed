'use strict';
const assert=require('node:assert/strict');
const {load,roles}=require('./perimeter_data.cjs');
const {held,start,anchor,end,sum}=require('./screening_v01.cjs');
const {scaleFor,rating}=require('./shot_making_v01.cjs');
function counts(r){
 if(!r||!Number.isInteger(r.n)||r.n<=0||r.n>=1000)return null;
 const {n}=r,out={n};
 for(const k of ['rim','foul','turnover']){
  const x=r[k]*n/100;
  if(!Number.isFinite(r[k])||x<0||x>n||Math.abs(x-Math.round(x))>.000501*n)return null;
  out[k]=Math.round(x);
 }
 out.y=out.rim+out.foul;
 if(out.y+out.turnover>n)return null;
 out.ppc=Number.isFinite(r.ppc)?r.ppc:null;
 return out;
}
function sample(a,date){
 return a.map(p=>({p,c:Object.fromEntries(roles.map(k=>[k,counts(p.reports[date]?.[k])]))}));
}
function means(rows){
 return Object.fromEntries(roles.map(k=>{
  const a=rows.map(r=>r.c[k]).filter(Boolean),n=sum(a,r=>r.n);
  assert(n>0);
  return [k,{y:sum(a,r=>r.y)/n,to:sum(a,r=>r.turnover)/n,ppc:sum(a,r=>r.ppc*r.n)/n}];
 }));
}
function future(rows,date){
 return rows.flatMap(r=>{
  const a=r.c.drive,b=counts(r.p.reports[date]?.drive);
  if(!a||!b||b.n<=a.n)return [];
  const w=b.n-a.n,y=b.y-a.y;
  if(['rim','foul','turnover'].some(k=>b[k]<a[k])||y+b.turnover-a.turnover>w)return [];
  return [{...r,w,target:y/w}];
 });
}
function features(rows,mu,k){
 const teams=new Map();
 for(const {p,c} of rows)for(const j of roles)if(c[j]){
  const id=p.team+'|'+j,t=teams.get(id)??{n:0,y:0,to:0};
  t.n+=c[j].n;t.y+=c[j].y;t.to+=c[j].turnover;teams.set(id,t);
 }
 for(const r of rows){
  const {p,c}=r,d=c.drive,x=r.x={team:0,to:0};
  for(const j of roles){
   const b=c[j],t=teams.get(p.team+'|'+j);
   x[j]=0;
   if(!b)continue;
   // Teammate baseline excludes this player and shrinks toward the action mean.
   const denom=t.n-b.n+k,expected=(t.y-b.y+k*mu[j].y)/denom;
   x[j]=(expected*b.n-b.y)/(b.n+k);
   if(j==='drive'){
    x.team=mu.drive.y-expected;
    x.to=(b.turnover-b.n*(t.to-b.turnover+k*mu[j].to)/denom)/(b.n+k);
   }
  }
  x.ppc=d?.ppc!=null?(mu.drive.ppc-d.ppc)*d.n/(d.n+k):0;
 }
 return rows;
}
const loss=(rows,f)=>Math.sqrt(sum(rows,r=>r.w*(r.target-f(r))**2)/sum(rows,r=>r.w));
function train(a){
 const early=sample(a.filter(p=>!held(p)),start),mu=means(early),dev=future(early,anchor);
 assert(dev.length>100);
 const err=k=>loss(dev,r=>(r.c.drive.y+mu.drive.y*k)/(r.c.drive.n+k));
 const k=[5,10,20,40,80,160,320,640,1280].sort((a,b)=>err(a)-err(b))[0];
 features(early,mu,k);
 const rows=future(early,anchor);
 const beta={},keys=[...roles,'to'];
 for(const j of keys)beta[j]=0;
 for(let i=0;i<40;i++)for(const j of keys){
  const num=sum(rows,r=>r.w*r.x[j]*(mu.drive.y-r.x.team-r.target-sum(keys,h=>h===j?0:beta[h]*r.x[h])));
  beta[j]=Math.max(0,num/(sum(rows,r=>r.w*r.x[j]**2)+.05));
 }
 return {k,beta,mu};
}
function value(r,m){
 return sum(Object.keys(m.beta),k=>r.x[k]*m.beta[k]);
}
function fit(a){
 const m=train(a),rows=sample(a.filter(p=>!held(p)),anchor);
 m.mu=means(rows);
 const ref=features(rows,m.mu,m.k).filter(r=>r.c.drive?.n>=20);
 const knots=scaleFor(ref.map(r=>value(r,m)*Math.sqrt(1+m.k/r.c.drive.n)));
 const center=knots.find(([,g])=>g===55)[0];
 return {...m,scale:knots.map(([x,g])=>[x-center,g])};
}
// Supply the complete roster for same-date teammate comparisons.
function score(a,m,date=end){
 const rows=features(sample(a,date),m.mu,m.k).map(r=>{
  const {key,name,team}=r.p,n=r.c.drive?.n??0,v=value(r,m);
  const active=roles.filter(k=>r.c[k]&&(m.beta[k]>0||k==='drive'&&m.beta.to>0));
  const evidence=!active.length?'population':!n?'support_only':n<20?'limited':'observed';
  const grade=active.length?rating(v,m.scale):55;
  assert(Number.isInteger(grade)&&grade>=0&&grade<=100);
  return {key,name,team,date,n,grade,evidence,percentile:null,containment:v,context:r.c,
   teamBaseline:n?m.mu.drive.y-r.x.team:null};
 });
 const pool=rows.filter(r=>r.evidence!=='population').sort((a,b)=>a.containment-b.containment);
 for(let i=0,j;i<pool.length;i=j){
  j=i+1;while(j<pool.length&&pool[j].containment===pool[i].containment)j++;
  for(let h=i;h<j;h++)pool[h].percentile=Math.round(50*(i+j)/pool.length);
 }
 return rows;
}
module.exports={load,roles,counts,sample,means,future,features,loss,train,fit,score,value};
