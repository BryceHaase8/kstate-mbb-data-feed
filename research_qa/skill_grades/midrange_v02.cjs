// DI-only. Separate private fitted reference from daily player scoring.
'use strict';
const assert=require('node:assert/strict');
const V=require('./midrange_v01.cjs');
const {grade}=require('./shooting_grades_v02.cjs');
const sum=a=>a.reduce((x,y)=>x+y,0);
const pair=()=>({a:0,k:0});
const add=(x,y)=>({a:x.a+y.a,k:x.k+y.k});
const total=a=>a.reduce(add,pair());
const mean=x=>x.k/x.a;
const clamp=x=>Math.max(.01,Math.min(.99,x));
const fold=p=>Math.floor((+p.id%128)/32);
function cell(zone,distance,type){
 if(type==='unknown')return null;
 const range=zone===0?'paint':distance<12?'short':distance<16?'middle':'long';
 return zone+':'+range+':'+type;
}
function load(root,syn){
 let by;
 const input=V.load(root,syn,{
  history(rows){by=rows;},
  event(p,period,zone,distance,type,made){
   const key=cell(zone,distance,type);
   if(!key)return;
   p.cells??=[{},{},{}];
   const bin=p.cells[period][key]??=pair();bin.a++;bin.k+=made;
  }
 });
 for(const p of input.people){
  p.threes=total((by.get(p.id)||[]).filter(r=>r.season<2027&&r.m>0).map(r=>({a:r.a,k:r.k})));
  p.cells??=[{},{},{}];
 }
 return input;
}
const periods={start:1,early:2,all:3};
function reference(train,field){
 const bins={};
 for(const p of train)for(const group of p.cells.slice(0,periods[field]))
  for(const [key,x] of Object.entries(group))bins[key]=add(bins[key]||pair(),x);
 const mu=[0,1,2].map(i=>mean(total(train.map(p=>p[field][i]))));
 // Sparse cells regress to their zone. Unknown classifications have zero adjustment.
 const offsets={};
 for(const [key,x] of Object.entries(bins))offsets[key]=(x.k-mu[+key[0]]*x.a)/(x.a+100);
 return {mu,offsets,three:mean(total(train.map(p=>p.threes)))};
}
function signals(p,field,m){
 const x=p[field],h=p.threes,delta=[0,0];
 for(const group of p.cells.slice(0,periods[field]))
  for(const [key,t] of Object.entries(group))delta[+key[0]]+=t.a*(m.offsets[key]??0);
 const history=(h.k-m.three*h.a)/(h.a+100);
 return [0,1].map(i=>{
  const denom=x[i].a+m.pool*x[1-i].a+m.k;
  return {base:V.predict(x,m,i),h:history*m.k/denom,c:(delta[i]+m.pool*delta[1-i])/denom};
 });
}
const estimate=(s,m)=>clamp(s.base+m.slope3*s.h-m.context*s.c);
const mix=(qs,m)=>m.share*qs[0]+(1-m.share)*qs[1];
const loss=(y,q)=>y.k*(1-q)**2+(y.a-y.k)*q*q;
function fit(train){
 assert.ok(train.every(p=>fold(p)<3));
 const v1=V.fit(train),base=v1.models.candidate;
 const start={...base,...reference(train,'start')};
 const tuning=train.flatMap(p=>signals(p,'start',start).map((s,i)=>({s,y:p.middle[i]}))).filter(r=>r.y.a);
 const choices=[];
 for(const slope3 of [0,.1,.2,.3,.4,.5,.75,1])for(const context of [0,.5,1]){
  const m={slope3,context};
  choices.push({...m,error:sum(tuning.map(({s,y})=>loss(y,estimate(s,m))))});
 }
 choices.sort((a,b)=>a.error-b.error);
 const m={...base,...reference(train,'early'),slope3:choices[0].slope3,context:choices[0].context};
 const values=train.filter(p=>p.early[0].a+p.early[1].a>=10)
  .map(p=>mix(signals(p,'early',m).map(s=>estimate(s,m)),m)).sort((a,b)=>a-b);
 const points=[[0,0],...[[.05,20],[.25,40],[.5,55],[.75,70],[.9,85],[.97,95],[.995,99]]
  .map(([q,g])=>[values[Math.floor((values.length-1)*q)],g])];
 points.push([Math.min(1,2*points.at(-1)[0]-points.at(-2)[0]),100]);
 for(let i=1;i<points.length;i++)assert.ok(points[i][0]>points[i-1][0]);
 return {m,scale:{n:values.length,points},v1};
}
function score(people,fitted){
 const {m,scale,v1}=fitted;
 const players=V.score(people,v1);
 for(const [i,p] of people.entries()){
  const r=players[i],s=signals(p,'all',m);
  const q=s.map(t=>estimate(t,m));
  r.previousGrade=r.grade;
  r.probability=mix(q,m);
  r.grade=grade(r.probability,scale);
  r.historical3PA=p.threes.a;
  if(!r.attempts&&m.slope3&&p.threes.a)r.evidence='indirect_shooting';
  r.zones.forEach((z,j)=>{z.forecast=q[j];});
  assert.ok(Number.isInteger(r.grade)&&r.grade>=0&&r.grade<=100);
 }
 const sorted=players.slice().sort((a,b)=>a.probability-b.probability);
 for(let i=0,j;i<sorted.length;i=j){
  j=i+1;while(j<sorted.length&&sorted[j].probability===sorted[i].probability)j++;
  for(let k=i;k<j;k++)sorted[k].nationalPercentile=Math.round(50*(i+j)/sorted.length);
 }
 return players;
}
function assess(test,{m,scale,v1}){
 return test.filter(p=>p.late[0].a+p.late[1].a).map(p=>{
  const s=signals(p,'early',m),y=p.late.slice(0,2),qs=s.map(t=>estimate(t,m));
  const forecast={v2:qs,v1:s.map(t=>t.base),zone:m.mu.slice(0,2),
   noHistory:s.map(t=>estimate(t,{...m,slope3:0})),noContext:s.map(t=>estimate(t,{...m,context:0})),
   fullContext:s.map(t=>estimate(t,{...m,context:1}))};
  return {y:total(y),direct:p.early[0].a+p.early[1].a,history:p.threes.a,
   v1:grade(mix(forecast.v1,m),v1.scale),v2:grade(mix(qs,m),scale),
   expected:sum(qs.map((q,i)=>q*y[i].a)),pooled:sum(y.map((a,i)=>a.a*m.mu[i])),
   errors:Object.fromEntries(Object.entries(forecast).map(([k,q])=>[k,sum(q.map((v,i)=>loss(y[i],v)))]))};
 });
}
function summary(rows){
 const n=rows.length,N=total(rows.map(r=>r.y)).a;
 const brier={},interval={};
 for(const k of Object.keys(rows[0].errors)){
  brier[k]=sum(rows.map(r=>r.errors[k]))/N;
  const d=sum(rows.map(r=>r.errors.v2-r.errors[k]))/N;
  const margin=1.96*Math.sqrt(n/(n-1)*sum(rows.map(r=>(r.errors.v2-r.errors[k]-r.y.a*d)**2)))/N;
  interval[k]=[d-margin,d+margin];
 }
 function bands(key){
  return [[0,39],[40,59],[60,79],[80,100]].map(([lo,hi])=>{
   const group=rows.filter(r=>r[key]>=lo&&r[key]<=hi);
   const y=total(group.map(r=>r.y));
   return {lo,players:group.length,...y,observed:y.a?mean(y):null,zoneMean:y.a?sum(group.map(r=>r.pooled))/y.a:null};
  });
 }
 return {players:n,attempts:N,brier,interval,v1:bands('v1'),v2:bands('v2')};
}
function run(input){
 const train=input.people.filter(p=>fold(p)<3);
 const fitted=fit(train),players=score(input.people,fitted);
 const tests=[0,1,2].flatMap(i=>assess(train.filter(p=>fold(p)===i),fit(train.filter(p=>fold(p)!==i))));
 const count=fn=>players.filter(fn).length;
 const a=players.map(p=>p.grade).sort((a,b)=>a-b);
 return {players,summary:{profiles:players.length,usesHistory:!!fitted.m.slope3,usesContext:!!fitted.m.context,
  direct:count(p=>p.attempts),indirect:count(p=>!p.attempts&&p.evidence!=='population_only'),
  population:count(p=>p.evidence==='population_only'),high:count(p=>p.grade>=90),highIndirect:count(p=>p.grade>=90&&!p.attempts),
  up:count(p=>p.grade>p.previousGrade),down:count(p=>p.grade<p.previousGrade),
  distribution:[0,.1,.25,.5,.75,.9,1].map(q=>a[Math.floor(q*(a.length-1))]),
  crossfit:summary(tests),noEarly:summary(tests.filter(r=>!r.direct)),
  reused:summary(assess(input.people.filter(p=>fold(p)===3),fitted))}};
}
module.exports={load,fit,score,run,signals,cell,estimate};
if(require.main===module)console.log(JSON.stringify(run(load(...process.argv.slice(2))).summary,null,2));
