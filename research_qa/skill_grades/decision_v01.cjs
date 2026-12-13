// Research indicator only. Never infer which alternatives a player saw.
'use strict';
const assert=require('node:assert/strict');
const {load,roles,first,last}=require('./decision_data.cjs');
const {scaleFor,rating}=require('./shot_making_v01.cjs');
const fold=p=>Math.floor((Number(p.key.split(':')[0])%128)/32);
const sum=(a,f)=>a.reduce((s,x)=>s+f(x),0);
function exposure(r){
 return r?r.n*sum(Object.values(r.mix),x=>x):0;
}
function benchmark(rows){
 const labels=Object.keys(rows[0].mix),values={},weights={};
 for(const k of labels){
  const valid=rows.filter(r=>r.mix[k]>0&&Number.isFinite(r.ppc[k]));
  weights[k]=sum(valid,r=>r.n*r.mix[k]);
  assert(weights[k]>100);
  values[k]=sum(valid,r=>r.n*r.mix[k]*r.ppc[k])/weights[k];
 }
 const n=sum(labels,k=>weights[k]),mean=sum(labels,k=>weights[k]*values[k])/n;
 // Method of moments: observed dispersion less conditional sampling noise.
 const noise=sum(labels,k=>weights[k]*(values[k]-mean)**2)/n;
 const usable=rows.filter(r=>exposure(r)>=2);
 const total=sum(usable,r=>exposure(r));
 const variance=sum(usable,r=>exposure(r)*(mixValue(r,values)-mean)**2)/total;
 const between=Math.max(0,(variance-noise*usable.length/total)/(1-usable.length/total));
 const prior=between>0?Math.max(1,noise/between-1):Infinity;
 return {values,mean,prior};
}
function mixValue(r,values){
 return sum(Object.keys(r.mix),k=>r.mix[k]*r.n*values[k])/exposure(r);
}
function action(r,m){
 const n=exposure(r);
 if(!n)return null;
 const value=mixValue(r,m.values);
 const pass=sum(Object.keys(r.mix).filter(k=>k.startsWith('Pass To')),k=>r.mix[k]*r.n)/n;
 return {n,value,pass,margin:(value-m.mean)*n/(n+m.prior),
  turnover:r.turnover,foul:r.foul,unclassified:r.unclassified};
}
function profile(p,m,date){
 const reports=p.reports[date]||{},actions={};
 for(const role of roles){
  const a=action(reports[role],m[fold(p)][role]);
  if(a)actions[role]=a;
 }
 // Use the best-supported family. A single drive can also be a ball screen.
 const primary=Object.keys(actions).sort((x,y)=>actions[y].n-actions[x].n)[0]??null;
 const top=actions[primary];
 return {actions,primary,n:top?.n??0,margin:top?.margin??0};
}
function fit(people){
 const train=people.filter(p=>fold(p)!==3);
 const models=[0,1,2,3].map(f=>{
  const others=train.filter(p=>fold(p)!==f);
  return Object.fromEntries(roles.map(k=>[k,benchmark(others.map(p=>p.reports[first]?.[k]).filter(Boolean))]));
 });
 const ref=train.map(p=>profile(p,models,first)).filter(r=>r.n>=20);
 // Preserve raw margins. Standardize spread by action, with neutral always 55.
 const points=Object.fromEntries(roles.map(k=>{
  const margins=ref.filter(r=>r.primary===k).map(r=>r.margin);
  const anchor=scaleFor(margins);
  const median=anchor.find(([,g])=>g===55)[0];
  return [k,anchor.map(([v,g])=>[v-median,g])];
 }));
 return {models,points};
}
function score(people,m,date=last){
 return people.map(p=>{
  const a=profile(p,m.models,date),logs=p.logs.filter(r=>r[0]<=date);
  const [min,ast,tov,fga,fta]=[1,2,3,4,5].map(i=>sum(logs,r=>r[i]));
  const proxy=a.n?rating(a.margin,m.points[a.primary]):55;
  assert(Number.isInteger(proxy)&&proxy>=0&&proxy<=100);
  return {key:p.key,name:p.name,team:p.team,...a,proxy,grade:null,
   evidence:!a.n?'unobserved':a.n<20?'limited':'observed',
   workload:{min,ast,tov,fga,fta},review:!a.n?'no shot-linked evidence':
    a.n<20?'small sample':a.actions[a.primary].unclassified>.2?'incomplete outcomes':'film pending'};
 });
}
function validate(people,m,observe){
 const tests=[];
 for(const p of people.filter(p=>fold(p)===3)){
  const q=profile(p,m.models,first),k=q.primary;
  if(!k||!p.logs.some(([d])=>d>first&&d<=last))continue;
  const a=p.reports[first][k],b=p.reports[last]?.[k];
  if(!b||b.n<=a.n)continue;
  // Rounded frequencies permit only approximate changes. Reject revisions.
  const mix={};
  for(const label of Object.keys(a.mix))mix[label]=b.mix[label]*b.n-a.mix[label]*a.n;
  const tolerance=.0005*(a.n+b.n)+1e-8;
  if(Object.values(mix).some(x=>x < -tolerance))continue;
  for(const label in mix)if(Math.abs(mix[label])<=tolerance)mix[label]=0;
  const w=exposure({n:1,mix});
  if(w<.5||w>b.n-a.n+tolerance*Object.keys(mix).length)continue;
  const ref=m.models[3][k],y=mixValue({n:1,mix},ref.values)-ref.mean;
  observe?.(p,k,w,y);
  tests.push({w,y,neutral:0,raw:q.actions[k].value-ref.mean,shrunk:q.margin});
 }
 return {n:tests.length,rmse:['neutral','raw','shrunk'].map(k=>
  Math.sqrt(sum(tests,t=>t.w*(t.y-t[k])**2)/sum(tests,t=>t.w)))};
}
function run(people){
 const model=fit(people),players=score(people,model);
 assert.equal(new Set(players.map(p=>p.key)).size,players.length);
 const count=f=>players.filter(f).length;
 const summary={n:players.length,observed:count(p=>p.evidence==='observed'),limited:count(p=>p.evidence==='limited'),
  unobserved:count(p=>!p.n),highLimited:count(p=>p.n<20&&p.proxy>=90),
  roles:Object.fromEntries(roles.map(k=>[k,[count(p=>p.primary===k),count(p=>p.primary===k&&p.n>=20)]])),
  test:validate(people,model)};
 return {summary,players,model};
}
module.exports={fit,score,run,action,profile,exposure,validate};
if(require.main===module)console.log(run(load(...process.argv.slice(2))).summary);
