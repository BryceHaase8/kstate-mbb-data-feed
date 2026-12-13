'use strict';
const assert=require('node:assert/strict');
const {snapshots}=require('./shot_context_data.cjs');
const {grade}=require('./shooting_grades_v02.cjs');
const {solve}=require('./rim_pressure_v01.cjs');
const sum=(a,f)=>a.reduce((s,x)=>s+f(x),0);
const held=p=>Number(p.key.split(':')[0])%128>=96;
function stats(p,through,after=''){
 const t={min:0,ast:0,rim:0,three:0,linked:0};
 for(const g of p.logs)if(g.date<=through&&g.date>after){
  t.min+=g.min;t.ast+=g.ast;
  if(g.linked===g.ast)for(const k of ['rim','three','linked'])t[k]+=g[k];
 }
 return t;
}
function base(p,t,m){
 const h=p.h,prior=h?(40*h.ast+m.mu*m.history)/(h.min+m.history):m.mu;
 const w=h?m.returning:m.fresh;
 return (40*t.ast+prior*w)/(t.min+w);
}
function fitBase(train){
 const rows=train.map(p=>({p,t:stats(p,'2026-11-12'),y:stats(p,'2026-11-21','2026-11-12')}));
 const mu=40*sum(rows,r=>r.t.ast)/sum(rows,r=>r.t.min);
 let best=Infinity,m;
 for(const history of [100,300,600,1200])for(const returning of [50,100,200,400])for(const fresh of [25,50,100,200]){
  const spec={mu,history,returning,fresh};
  const loss=sum(rows,({p,t,y})=>y.min?y.min*(40*y.ast/y.min-base(p,t,spec))**2:0);
  if(loss<best){best=loss;m=spec;}
 }
 const ref=train.map(p=>({p,t:stats(p,'2026-11-21')})).filter(r=>r.t.min>=50)
  .map(r=>base(r.p,r.t,m)).sort((a,b)=>a-b);
 const points=[[0,0],...[[.05,20],[.25,40],[.5,55],[.75,70],[.9,85],[.97,95],[.995,99]]
  .map(([q,g])=>[ref[Math.floor(q*(ref.length-1))],g])];
 points.push([2*points.at(-1)[0]-points.at(-2)[0],100]);
 assert(points.every(([v],i)=>!i||v>points[i-1][0]));
 return {...m,points};
}
function features(p,t,date){
 const x={};
 if(!t.min)return x;
 for(const [role,r] of Object.entries(p.reports[date]||{})){
  for(const [k,v] of Object.entries(r.rates)){
   // Approximate intensity only. Overlapping reports never increase exposure.
   x[role+'/'+k]=40*r.n*v/(100*t.min);
  }
 }
 if(t.linked)for(const k of ['rim','three'])x[k]=t[k]/t.linked;
 return x;
}
function row(p,v,m){
 const t=stats(p,v.through),b=base(p,t,m);
 return {p,t,b,x:features(p,t,v.through)};
}
function target(p,v,m){
 const y=stats({...p,logs:p.logs.filter(g=>g.date===v.test)},v.test);
 return {...row(p,v,m),min:y.min,y:y.min?40*y.ast/y.min:null};
}
function input(r,c){
 if(!(c.k in r.x))return 0;
 const n=c.k.includes('/')?r.t.min:r.t.linked;
 return Math.max(-3,Math.min(3,(r.x[c.k]-c.mean)/c.sd))*n/(n+(c.k.includes('/')?50:10));
}
function fit(people){
 const train=people.filter(p=>!held(p)),m=fitBase(train);
 const rows=snapshots.slice(0,2).flatMap(v=>train.map(p=>target(p,v,m)).filter(r=>r.min));
 const cols=[];
 for(const k of new Set(rows.flatMap(r=>Object.keys(r.x)))){
  const a=rows.filter(r=>k in r.x);
  if(new Set(a.map(r=>r.p.key)).size<30)continue;
  const w=sum(a,r=>r.min),mean=sum(a,r=>r.min*r.x[k])/w;
  const sd=Math.sqrt(sum(a,r=>r.min*(r.x[k]-mean)**2)/w);
  if(sd>0)cols.push({k,mean,sd});
 }
 // Average available standardized route signals. This gives the passing
 // family one fitted slope regardless of how many reports cover the player.
 const groups=['passing','rim','three'];
 const ridge=sum(rows,r=>r.min);
 const matrix=groups.map((_,i)=>Array.from({length:groups.length+1},(_,j)=>i===j?ridge:0));
 for(const r of rows){
  const z=inputs(r,{cols,groups});z.push(r.y-r.b);
  matrix.forEach((a,i)=>z.forEach((v,j)=>a[j]+=r.min*z[i]*v));
 }
 const beta=solve(matrix);
 beta[0]=Math.max(0,beta[0]);
 return {...m,cols,groups,beta};
}
function inputs(r,m){
 const observed=m.cols.filter(c=>c.k in r.x);
 return m.groups.map(k=>{
  const group=observed.filter(c=>k==='passing'?c.k.includes('/'):c.k===k);
  return group.length?sum(group,c=>input(r,c))/group.length:0;
 });

}
function predict(r,m){
 const terms={};
 const routes=m.cols.filter(c=>c.k.includes('/')&&c.k in r.x);
 for(const c of routes)terms[c.k]=input(r,c)*m.beta[0]/routes.length;
 for(const c of m.cols)if(!c.k.includes('/')&&c.k in r.x)terms[c.k]=input(r,c)*m.beta[m.groups.indexOf(c.k)];
 const offset=Object.entries(terms);
 const rate=Math.max(0,r.b+sum(offset,e=>e[1]));
 const neutral=!r.t.min&&!r.p.h;
 const value=neutral?m.points.find(([,g])=>g===55)[0]:rate;
 const g=grade(value,m);
 assert(Number.isInteger(g)&&g>=0&&g<=100);
 return {key:r.p.key,name:r.p.name,team:r.p.team,grade:g,rate:value,baseline:neutral?value:r.b,
  evidence:r.t.min?(r.t.min<100?'limited':'current'):r.p.h?'history':'population',
  recheck:g>=90&&r.t.min<100,observed:r.t,signals:r.x,terms};
}
function score(people,m,view=snapshots.at(-1)){
 const players=people.map(p=>predict(row(p,view,m),m));
 const sorted=players.slice().sort((a,b)=>a.rate-b.rate);
 for(let i=0,j;i<sorted.length;i=j){
  j=i+1;while(j<sorted.length&&sorted[j].rate===sorted[i].rate)j++;
  for(let k=i;k<j;k++)sorted[k].percentile=Math.round(50*(i+j)/sorted.length);
 }
 return players;
}
function run(people){
 const model=fit(people),players=score(people,model);
 assert.equal(new Set(players.map(p=>p.key)).size,people.length);
 const test=people.filter(held).map(p=>target(p,snapshots[2],model)).filter(r=>r.min);
 const results=test.map(r=>{
  const q=predict(r,model);
  return {...r,prior:q.baseline,rate:q.rate,noSyn:predict({...r,x:{...Object.fromEntries(Object.entries(r.x).filter(([k])=>!k.includes('/')))}},model).rate};
 });
 const rmse=k=>Math.sqrt(sum(results,r=>r.min*(r.y-r[k])**2)/sum(results,r=>r.min));
 const count=f=>players.filter(f).length;
 const values=players.map(p=>p.grade).sort((a,b)=>a-b);
 const evidence=Object.fromEntries(['current','limited','history','population'].map(k=>[k,count(p=>p.evidence===k)]));
 const coverage=Object.fromEntries(['drive','pick','post',''].map(k=>[k||'any',count(p=>Object.keys(p.terms).some(s=>s.includes('/')&&s.startsWith(k)))]));
 return {players,model,summary:{n:players.length,evidence,coverage,linked:count(p=>p.observed.linked>0),
  distribution:[0,.1,.25,.5,.75,.9,1].map(q=>values[Math.floor(q*(values.length-1))]),
  high:count(p=>p.grade>=90),highSparse:count(p=>p.grade>=90&&p.evidence!=='current'),
  moved:count(p=>grade(p.baseline,model)!==p.grade),test:test.length,rmse:['prior','noSyn','rate'].map(rmse)}};
}
module.exports={fit,score,run,stats,features};
if(require.main===module)console.log(run(require('./playmaking_data.cjs').load(...process.argv.slice(2))).summary);
