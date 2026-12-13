// Observed off-ball effectiveness, expressed in assisted field points per 40.
'use strict';
const assert=require('node:assert/strict');
const {load,snapshots,roles}=require('./off_ball_data.cjs');
const {scaleFor,rating}=require('./shot_making_v01.cjs');
const held=p=>Number(p.key.split(':')[0])%128>=96;
const sum=(a,f)=>a.reduce((s,p)=>s+f(p),0);
function stats(p,end,after=''){
 const t={min:0,a:0,k:0,matched:0,points:0};
 for(const g of p.logs)if(g.date<=end&&g.date>after){
  t.min+=g.min;t.a+=g.a;t.k+=g.k;
  if(g.a===g.attempts&&g.k===g.made){t.matched+=g.min;t.points+=g.assisted;}
 }
 return t;
}
function profile(p,date){
 const t=stats(p,date),actions={};
 for(const [k,r] of Object.entries(p.reports[date]||{})){
  if(!t.min)continue;
  const b=r.shots;
  if(b&&(b.makes>t.k||b.attempts-b.makes>t.a-t.k))continue;
  if(!b&&!(k==='movement'&&r.rate===0))continue;
  actions[k]=r;
 }
 return {t,actions};
}
function prior(train){
 const samples=train.map(p=>[stats(p,'2026-11-21'),stats(p,'2026-12-07','2026-11-21')]);
 const mu=40*sum(samples,([a])=>a.points)/sum(samples,([a])=>a.matched);
 const loss=w=>sum(samples,([a,b])=>b.matched?b.matched*((40*a.points+w*mu)/(a.matched+w)-40*b.points/b.matched)**2:0);
 return {mu,w:[25,50,100,200,400].sort((a,b)=>loss(a)-loss(b))[0]};
}
function inputs(r,m){
 const x={};
 for(const k of m.keys){
  const a=r.actions[k];
  if(!a){x[k]=0;continue;}
  // Distinct units: PPP for terminal plays and PPS for movement shots.
  // Each predictor is a separate smoothed intensity, never a possession sum.
  const rate=(a.rate*a.n+15*m.means[k])/(a.n+15);
  x[k]=40*a.n*rate/(r.t.min+50);
 }
 return x;
}
function regress(train,date,keys){
 const rows=train.map(p=>profile(p,date)).filter(r=>r.t.matched>=50&&r.t.matched>=.75*r.t.min);
 const means={};
 for(const k of keys){
  const a=rows.map(r=>r.actions[k]).filter(Boolean);
  assert(a.length>=30);
  means[k]=sum(a,r=>r.n*r.rate)/sum(a,r=>r.n);
 }
 const m={keys,means};
 const w=sum(rows,r=>r.t.matched);
 for(const r of rows){r.x=inputs(r,m);r.y=40*r.t.points/r.t.matched;}
 const center={},beta={};
 const avg=sum(rows,r=>r.t.matched*r.y)/w;
 for(const k of keys){
  center[k]=sum(rows,r=>r.t.matched*r.x[k])/w;beta[k]=0;
 }
 // Nonnegative ridge slopes for overlapping predictors, unpenalized intercept.
 for(let i=0;i<40;i++)for(const k of keys){
  let num=0,den=w*.25;
  for(const r of rows){
   const x=r.x[k]-center[k];
   const residual=r.y-avg-sum(keys,j=>j===k?0:beta[j]*(r.x[j]-center[j]));
   num+=r.t.matched*x*residual;den+=r.t.matched*x*x;
  }
  beta[k]=Math.max(0,num/den);
 }
 return {...m,beta,intercept:avg-sum(keys,k=>center[k]*beta[k])};
}
function predict(r,m){
 const {t,actions}=r,x=inputs(r,m),terms={};
 for(const k of m.keys)if(actions[k]&&(!m.activeOnly||m.beta[k]>0))terms[k]=x[k]*m.beta[k];
 const base=(40*t.points+m.mu*m.w)/(t.matched+m.w);
 const raw=Math.max(0,m.intercept+sum(Object.values(terms),v=>v));
 const context=(raw*t.min+m.mu*m.w)/(t.min+m.w);
 // Convex blend: a made basket can occur in both sources.
 const weight=Object.keys(terms).length?(t.matched?m.weight:1):0;
 return {base,terms,context,value:base+weight*(context-base)};
}
function compare(people,date,end,after,m){
 return people.flatMap(p=>{
  const r=profile(p,date),b=stats(p,end,after);
  if(!b.matched||!r.t.matched)return [];
  return [{...predict(r,m),w:b.matched,y:40*b.points/b.matched}];
 });
}
function fit(people,includeMovement=false,activeOnly=false){
 const train=people.filter(p=>!held(p)),base=prior(train);
 const early={...base,...regress(train,snapshots[0].through,roles.slice(0,4)),weight:0};
 const a=compare(train,snapshots[0].through,'2026-12-10','2026-12-08',early);
 const weight=Math.min(1,Math.max(0,sum(a,r=>r.w*(r.y-r.base)*(r.context-r.base))/
  sum(a,r=>r.w*(r.context-r.base)**2)));
 const date=snapshots[2].through;
 const m={...(activeOnly?{activeOnly}:{}),...base,...regress(train,date,includeMovement?roles:roles.slice(0,4)),weight};
 const ref=train.map(p=>profile(p,date)).filter(r=>r.t.matched>=100);
 m.points=scaleFor(ref.map(r=>predict(r,m).value));
 return m;
}
function score(people,m,date=snapshots.at(-1).through){
 const players=people.map(p=>{
  const r=profile(p,date),q=predict(r,m),keys=Object.keys(q.terms);
  const neutral=!r.t.matched&&!keys.length;
  const grade=neutral?55:rating(q.value,m.points);
  assert(Number.isInteger(grade)&&grade>=0&&grade<=100);
  return {key:p.key,name:p.name,team:p.team,...r,...q,grade,percentile:null,
   baseline:r.t.matched?rating(q.base,m.points):55,
   evidence:neutral?'population':!keys.length?'assists_only':!r.t.matched?'synergy_only':'both',
   limited:neutral||r.t.min<100||r.t.matched<.75*r.t.min};
 });
 const pool=players.filter(p=>p.evidence!=='population').sort((a,b)=>a.value-b.value);
 for(let i=0,j;i<pool.length;i=j){
  j=i+1;while(j<pool.length&&pool[j].value===pool[i].value)j++;
  for(let k=i;k<j;k++)pool[k].percentile=Math.round(50*(i+j)/pool.length);
 }
 return players;
}
function run(people,activeOnly=false){
 const model=fit(people,false,activeOnly),players=score(people,model),date=snapshots[2].through;
 assert.equal(new Set(players.map(p=>p.key)).size,people.length);
 const test=compare(people.filter(held),date,'2026-12-11','2026-12-10',model);
 const count=f=>players.filter(f).length;
 const median=a=>a.sort((x,y)=>x-y)[Math.floor((a.length-1)/2)];
 const groups={};
 for(const k of roles){
  const a=players.filter(p=>!p.limited&&p.actions[k]?.n>=10).sort((a,b)=>b.actions[k].n/b.t.min-a.actions[k].n/a.t.min);
  groups[k]=a.slice(0,Math.ceil(a.length/4));
 }
 const trial=fit(people,true,activeOnly);
 const movementTest=compare(people.filter(held),date,'2026-12-11','2026-12-10',trial);
 const grades=players.map(p=>p.grade).sort((a,b)=>a-b);
 const summary={movementRMSE:Math.sqrt(sum(movementTest,r=>r.w*(r.y-r.value)**2)/sum(movementTest,r=>r.w)),
  distribution:[0,.1,.25,.5,.75,.9,1].map(q=>grades[Math.floor(q*(grades.length-1))]),n:players.length,evidence:Object.fromEntries(['both','assists_only','synergy_only','population'].map(k=>[k,count(p=>p.evidence===k)])),
  moved:count(p=>p.baseline!==p.grade),high:count(p=>p.grade>=90),highLimited:count(p=>p.grade>=90&&p.limited),
  roles:Object.fromEntries(roles.map(k=>[k,[count(p=>p.actions[k]),groups[k].length,median(groups[k].map(p=>p.grade))]])),
  test:test.length,rmse:['base','context','value'].map(k=>Math.sqrt(sum(test,r=>r.w*(r.y-r[k])**2)/sum(test,r=>r.w)))};
 return {model,players,groups,summary};
}
module.exports={load,fit,score,run,profile,stats,predict};
if(require.main===module)console.log(run(load(...process.argv.slice(2))).summary);
