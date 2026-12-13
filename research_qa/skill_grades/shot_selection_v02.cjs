'use strict';
const assert=require('node:assert/strict');
const V=require('./shot_selection_v01.cjs'),S=require('./shot_making_v01.cjs');
const C=require('./shot_context_data.cjs'),B=require('./shot_making_v02.cjs');
const {solve}=require('./rim_pressure_v01.cjs');
const sum=(a,f)=>a.reduce((s,x)=>s+f(x),0);
const fold=p=>Math.floor(+p.id%128/32);
const cut='2026-11-21',end='2026-12-07';
function load(root,syn){
 const logs=new Map();
 const data=C.load(root,syn,{extractOptions:{proveZeroThree:true},log(s){
  assert.equal(s.fields[12],'ast');assert.equal(s.fields[23],'oreb');
  for(const [id,rs] of Object.entries(s.players))for(const r of rs){
   const k=id+':'+r[3];if(!logs.has(k))logs.set(k,[]);
   logs.get(k).push([r[2],r[9],r[18],r[19],r[20],r[12],r[23]]);
  }
 }});
 for(const p of data.people)p.logs=logs.get(p.id+':'+p.team)||[];
 return data;
}
function usage(p,date){
 const logs=p.logs.filter(([d])=>d<=date),min=sum(logs,r=>r[1]);
 return {min,role:V.workload(p,date),x:[5,6].map(i=>40*sum(logs,r=>r[i])/Math.max(1,min))};
}
// Estimate expected role differences independently of player position or makes.
function roleFit(rows){
 const n=sum(rows,r=>r.n);
 const center=[0,1].map(i=>sum(rows,r=>r.n*r.x[i])/n);
 const A=center.map((_,i)=>[0,1,2].map(j=>i===j?n:0));
 for(const r of rows){
  const z=r.x.map((v,i)=>v-center[i]);z.push(r.y);
  A.forEach((a,i)=>z.forEach((v,j)=>a[j]+=r.n*z[i]*v));
 }
 return {center,beta:solve(A)};
}
function roleOffset(u,m){
 const {center,beta}=m[u.role];
 return u.min/(u.min+100)*sum([0,1],i=>beta[i]*Math.max(-4,Math.min(4,u.x[i]-center[i])));
}
function context(people,view,m){
 // Rebuild pregame type expectations without depending on benchmark mutations.
 for(const p of people){
  const map=m.maps[fold(p)];
  for(const s of p.shots)if(s.date>'2026-11-02'&&s.date<=view.through)
   s.q=S.expected(s.date<=cut?map.prior[s.date]:map.final,s);
 }
 return B.profiles(people,view,{models:m.maps.map(()=>({method:'type'}))});
}
const specs=C.descriptors().filter(d=>d.family==='contest');
function contestFit(rows,f){
 const train=rows.filter(p=>fold(p)!==3);
 return Object.fromEntries(specs.map(d=>[d.key,B.benchmark(train,d,f)]));
}
function correction(row,models){
 const terms=B.alternatives(row,models)[3].contest||[];
 if(!terms.length)return {points:0,reports:0};
 const r=row.parts[3];
 const avg=sum(terms,t=>t.delta)/terms.length;
 return {points:3*Math.max(-r.expected,Math.min(r.n-r.expected,avg)),reports:terms.length};
}
function fit({people,views}){
 const base=V.fit(people),a=context(people,views[0],base);
 const rows=people.map(p=>{
  const u=usage(p,cut),all=V.stream(p,base,end);
  const early=all.filter(r=>r.date<=cut),late=all.filter(r=>r.date>cut);
  const mean=r=>sum(r,x=>x.q*x.v)/r.length-base.ref[u.role].points/base.ref[u.role].n;
  return {...u,f:fold(p),n:early.length,y:mean(early),future:mean(late),w:late.length};
 }).filter(r=>r.n);
 const roles=[],contests=[];
 for(let f=0;f<4;f++){
  const train=rows.filter(r=>r.f!==3&&r.f!==f);
  roles.push(Object.fromEntries(Object.keys(base.ref).map(k=>[k,roleFit(train.filter(r=>k==='all'||r.role===k))])));
  contests.push(contestFit(a,f));
 }
 const tests=rows.filter(r=>r.w&&r.n<30);
 function loss(held,extra){
  const b=tests.filter(r=>(r.f===3)===held);
  const mse=sum(b,r=>{
   const offset=roleOffset(r,roles[r.f]);
   const estimate=offset+(r.y-offset)*r.n/(r.n+30+extra*(1-r.n/30));
   return r.w*(estimate-r.future)**2;
  })/sum(b,r=>r.w);
  return Math.sqrt(mse);
 }
 const extra=[0,10,20,40,80,160].sort((a,b)=>loss(false,a)-loss(false,b))[0];
 return {base,roles,contests,extra,qa:{n:tests.filter(r=>r.f===3).length,before:loss(true,0),after:loss(true,extra),stronger:loss(true,40)}};
}
function score({people,views},m){
 const view=views.at(-1),profiles=context(people,view,m.base);
 const players=V.score(people,m.base).map((r,i)=>{
  const p=people[i],u=usage(p,'9999'),off=roleOffset(u,m.roles[fold(p)]);
  const {points,reports}=correction(profiles[i],m.contests);
  const denom=r.n+30+m.extra*Math.max(0,1-r.n/30);
  const roleMargin=(r.margin*(r.n+30)-off*r.n)/denom;
  const margin=roleMargin+points/denom;
  const rate=x=>r.n?S.rating(x,m.base.points):55;
  const grade=rate(margin);
  const evidence=view.evidence[C.key(p)],b=evidence.box[3];
  const by=new Map(specs.flatMap(d=>{
   const t=evidence.splits[d.key];
   return t?[[('Player Offense/3PT Contest/'+d.name+'.csv'),{shooting:{three:{attempts:t.a,makes:t.k}}}]]:[];
  }));
  const partition=require('./shooting_grades_v04.cjs').partition({current3PA:b.a,current3PM:b.k},by,'contest');
  assert(Number.isInteger(grade)&&grade>=0&&grade<=100);
  const rimShare=r.n?p.shots.filter(s=>s.date>'2026-11-02'&&s.zone==='Rim').length/r.n:null;
  return {...r,rimShare,rimDependent:rimShare>=.65,previous:r.grade,priorMargin:r.margin,priorContest:r.contest,contest:partition,
   previousGenericGrade:r.genericGrade,genericGrade:rate((r.generic*(r.n+30)-off*r.n+points)/denom),
   roleGrade:rate(roleMargin),off,points,reports,margin,grade,recheck:r.n<30&&grade>=90};
 });
 const pool=players.filter(p=>p.n).sort((a,b)=>a.margin-b.margin);
 for(let i=0,j;i<pool.length;i=j){
  j=i+1;while(j<pool.length&&pool[j].margin===pool[i].margin)j++;
  for(let k=i;k<j;k++)pool[k].percentile=Math.round(50*(i+j)/pool.length);
 }
 return players;
}
function review({people,views},players){
 const groups={rim:[],creator:[],mid:[],spot:[]};
 players.forEach((r,i)=>{
  if(r.n<30)return;
  const p=people[i],shots=p.shots.filter(s=>s.date>'2026-11-02');
  const share=f=>shots.filter(f).length/r.n;
  if(r.rimDependent)groups.rim.push(r);
  if(r.role==='high'&&share(s=>s.value===3)>=.4&&share(s=>['pullup','stepback'].includes(s.type))>=.1)groups.creator.push(r);
  if(share(s=>s.zone==='Midrange')>=.25)groups.mid.push(r);
  const e=views.at(-1).evidence[r.key],t=e.splits['Spot Up/3'];
  if(r.role==='low'&&share(s=>s.value===3)>=.5&&B.compatible(e.box[3],t)&&t.a>=e.box[3].a/2)groups.spot.push(r);
 });
 return groups;
}
// Frozen Dec 7 context versus subsequent realized points per FGA on held athletes.
// The role benchmark is fixed at the forecast date for both comparisons.
function forward(data,m){
 const view=data.views[0],profiles=context(data.people,view,m.base);
 let n=0,w=0,base=0,updated=0;
 data.people.forEach((p,i)=>{
  if(fold(p)!==3)return;
  const c=correction(profiles[i],m.contests);
  if(!c.reports)return;
  const all=V.stream(p,m.base),early=all.filter(r=>r.date<=view.through),late=all.filter(r=>r.date>view.test);
  if(!late.length||!early.length)return;
  const u=usage(p,view.through),ref=m.base.ref[u.role];
  const a=V.evaluate(early,m.base,ref);
  const target=sum(late,r=>r.y*r.v)/late.length;
  const denom=a.n+30+m.extra*Math.max(0,1-a.n/30);
  const estimate=ref.points/ref.n+a.margin*(a.n+30)/denom;
  base+=late.length*(target-estimate)**2;
  updated+=late.length*(target-estimate-c.points/denom)**2;
  n++;w+=late.length;
 });
 return {n,w,before:Math.sqrt(base/w),after:Math.sqrt(updated/w)};
}
function run(data){
 const model=fit(data),players=score(data,model),groups=review(data,players);
 const count=f=>players.filter(f).length;
 const median=(a,k)=>a.map(r=>r[k]).sort((x,y)=>x-y)[Math.floor((a.length-1)/2)];
 const summary={forward:forward(data,model),n:players.length,neutral:count(p=>!p.n),high:count(p=>p.grade>=90),sparse:count(p=>p.recheck),
  recovered:count(p=>p.contest.bins),used:count(p=>p.reports),contestMoved:count(p=>p.grade!==p.roleGrade),
  up:count(p=>p.grade>p.previous),down:count(p=>p.grade<p.previous),sparseTest:model.qa,
  roles:Object.fromEntries(Object.entries(groups).map(([k,a])=>[k,[a.length,median(a,'previous'),median(a,'grade')]]))};
 return {summary,model,players,groups};
}
module.exports={load,fit,score,run,correction,roleOffset};
if(require.main===module)console.log(run(load(...process.argv.slice(2))).summary);
