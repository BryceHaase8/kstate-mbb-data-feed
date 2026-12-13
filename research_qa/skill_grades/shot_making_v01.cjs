// Research only. Expected field points and stabilized player excess per 100 FGA.
'use strict';
const assert=require('node:assert/strict');
const {load}=require('./shot_making_data.cjs');
const OPEN='2026-11-02',MID='2026-11-12',CUT='2026-11-21';
const fold=p=>Math.floor((+p.id%128)/32);
const sum=xs=>xs.reduce((s,x)=>s+x,0);
const clip=q=>Math.max(.01,Math.min(.99,q));
const keys=['zone','distance','type','opponent'];
function bucket(s){
 const d=Math.hypot(s.x,s.y-5.25);
 const band=d<5?Math.floor(d/2):d<30?Math.floor(d/3)+3:d<35?14:15;
 const dist=s.zone+'/'+band;
 return [s.zone,dist,s.type==='unknown'||s.type==='Shot'?null:s.zone+'/'+s.type];
}
function update(map,k,v){
 if(k===null)return;
 const x=map.get(k)??{n:0,k:0};
 x.n++;x.k+=v;map.set(k,x);
}
function smooth(map,key,q,w){
 const x=map.get(key);
 return x?(x.k+w*q)/(x.n+w):q;
}
function expected(stats,s){
 const [z,d,t]=bucket(s);
 const zone=smooth(stats,z,s.value===3?.33:.5,0);
 const distance=smooth(stats,d,zone,75);
 const type=t===null?distance:clip(distance+smooth(stats,t,zone,75)-zone);
 const opponent=clip(type+smooth(stats,'opp/'+s.opp,0,300));
 return {zone,distance,type,opponent};
}
// Each target fold has its own peer stream; all shots on a date are forecast
// before any peer on that date is learned. No late outcomes update the reference.
function benchmark(people,holdout=3){
 const days=new Map();
 for(const p of people)for(const s of p.shots){
  assert.equal(s.id,p.id);
  if(!days.has(s.date))days.set(s.date,[]);
  days.get(s.date).push(s);
 }
 const dates=[...days.keys()].sort();
 const maps=[];
 for(let f=0;f<4;f++){
  const stats=new Map(),prior={};maps.push({prior,final:stats});
  for(const date of dates){
   if(date>OPEN&&date<=CUT)prior[date]=new Map([...stats].map(([k,x])=>[k,{...x}]));
   const pending=[];
   for(const s of days.get(date)){
    if(fold(s)===f){
     s.q=date>OPEN?expected(stats,s):null;
    }else if(fold(s)!==holdout&&date<=CUT){
     pending.push([s,date>OPEN?s.made-expected(stats,s).type:null]);
    }
   }
   for(const [s,residual] of pending){
    for(const k of bucket(s))update(stats,k,s.made);
    if(residual!==null)update(stats,'opp/'+s.opp,residual);
   }
  }
 }
 return maps;
}
function attempts(p,lo,hi){
 return p.shots.filter(s=>s.date>lo&&s.date<=hi);
}
function aggregate(shots,method){
 const a=shots.length,points=sum(shots.map(s=>s.value*s.made));
 const expectedPoints=sum(shots.map(s=>s.value*s.q[method]));
 return {a,points,expectedPoints,excess:points-expectedPoints};
}
function shotLoss(shots,key){
 return sum(shots.map(s=>(s.made-s.q[key])**2));
}
function choose(train){
 const shots=train.flatMap(p=>attempts(p,MID,CUT));
 assert.ok(shots.length);
 return keys.slice().sort((a,b)=>shotLoss(shots,a)-shotLoss(shots,b))[0];
}
function center(train){
 const rate=(k,a)=>sum(train.map(p=>p.h[k]))/sum(train.map(p=>p.h[a]));
 return {three:rate('k','a'),ft:rate('fk','fa')};
}
function signal(h,m){
 return m.threeWeight*(h.k-m.three*h.a)/(h.a+100)+m.ftWeight*(h.fk-m.ft*h.fa)/(h.fa+50);
}
function forecast(x,h,m){
 return (x.excess+m.strength*signal(h,m))/(x.a+m.strength);
}
function tune(train,method){
 const means=center(train);
 const rows=train.map(p=>({h:p.h,x:aggregate(attempts(p,OPEN,MID),method),
  y:aggregate(attempts(p,MID,CUT),method)})).filter(r=>r.y.a);
 let best=Infinity,plain=Infinity,model,withoutHistory;
 for(const strength of [25,50,100,200,400,800,1600])
 for(const threeWeight of [0,.25,.5,.75,1,1.5])
 for(const ftWeight of [0,.1,.2,.3,.4,.6]){
  const m={...means,strength,threeWeight,ftWeight};
  const loss=sum(rows.map(({x,h,y})=>y.a*(forecast(x,h,m)-y.excess/y.a)**2));
  if(loss<best){best=loss;model=m;}
  if(!threeWeight&&!ftWeight&&loss<plain){plain=loss;withoutHistory=m;}
 }
 return {model,withoutHistory};
}
// Negative inputs are valid. Interpolate directly rather than using a probability grade.
function scaleFor(values){
 const a=values.slice().sort((a,b)=>a-b);
 assert.ok(a.length>=100);
 const points=[[.005,1],[.05,20],[.25,40],[.5,55],[.75,70],[.9,85],[.97,95],[.995,99]]
  .map(([q,g])=>[a[Math.floor(q*(a.length-1))],g]);
 points.unshift([2*points[0][0]-points[1][0],0]);
 points.push([2*points.at(-1)[0]-points.at(-2)[0],100]);
 for(let i=1;i<points.length;i++)assert.ok(points[i][0]>points[i-1][0]);
 return points;
}
function rating(v,points){
 assert.ok(Number.isFinite(v));
 if(v<=points[0][0])return 0;
 for(let i=1;i<points.length;i++){
  const [a,g]=points[i-1],[b,h]=points[i];
  if(v<=b)return Math.round(g+(h-g)*(v-a)/(b-a));
 }
 return 100;
}
function fit(people,holdout=3){
 const maps=benchmark(people,holdout);
 const train=people.filter(p=>fold(p)!==holdout),method=choose(train);
 const {model,withoutHistory}=tune(train,method);
 const ref=train.map(p=>({x:aggregate(attempts(p,OPEN,CUT),method),p})).filter(r=>r.x.a>=30);
 const points=scaleFor(ref.map(({x,p})=>forecast(x,p.h,model)));
 return {maps,holdout,method,model,withoutHistory,points,reference:ref.length};
}
function score(people,{models,points}){
 const players=people.map(p=>{
  const {map,model,method}=models[fold(p)];
  const shots=attempts(p,OPEN,'9999');
  for(const s of shots){
   const stats=s.date>CUT?map.final:map.prior[s.date];
   assert.ok(stats&&s.id===p.id,'Missing reference or invalid identity');
   s.q=expected(stats,s);
   assert.ok(s.q&&Number.isFinite(s.q[method]));
  }
  const x=aggregate(shots,method),value=forecast(x,p.h,model);
  const direct=x.a>0,indirect=p.h.a*model.threeWeight+p.h.fa*model.ftWeight>0;
  const byZone=Object.fromEntries(Object.entries(Object.groupBy(shots,s=>s.zone)).map(([z,a])=>[z,aggregate(a,method)]));
  assert.equal(sum(Object.values(byZone).map(z=>z.a)),x.a);
  return {id:p.id,teamId:p.teamId,name:p.name,team:p.team,grade:rating(value,points),
   evidence:direct?'direct':indirect?'history_only':'population_only',limited:x.a<30,
   attempts:x.a,actual:direct?x.points:null,expected:direct?x.expectedPoints:null,
   observedPer100:direct?100*x.excess/x.a:null,estimatedPer100:100*value,byZone,contest:p.contest};
 });
 const ranked=players.slice().sort((a,b)=>a.estimatedPer100-b.estimatedPer100);
 for(let i=0,j;i<ranked.length;i=j){
  j=i+1;while(j<ranked.length&&ranked[j].estimatedPer100===ranked[i].estimatedPer100)j++;
  for(let k=i;k<j;k++)ranked[k].nationalPercentile=Math.round(50*(i+j)/ranked.length);
 }
 return players;
}
function paired(rows,error,base){
 const n=sum(rows.map(r=>r.y.a)),l=rows.length;
 const d=rows.map(r=>error(r)-base(r)),avg=sum(d)/n;
 const width=1.96*Math.sqrt(l/(l-1)*sum(d.map((v,i)=>(v-avg*rows[i].y.a)**2)))/n;
 return [avg-width,avg+width];
}
function testRows(people,{holdout,method,model,withoutHistory,points}){
 const test=people.filter(p=>fold(p)===holdout);
 const rows=test.map(p=>{
  const x=aggregate(attempts(p,OPEN,CUT),method),late=attempts(p,CUT,'9999');
  const y=aggregate(late,method),candidate=forecast(x,p.h,model);
  return {x,y,late,grade:rating(candidate,points),forecasts:{candidate,neutral:0,
   history:signal(p.h,model),direct:forecast(x,p.h,withoutHistory),raw:x.a?x.excess/x.a:0}};
 }).filter(r=>r.y.a);
 return rows;
}
function persistence(rows){
 const detail=sample=>{
  const n=sum(sample.map(r=>r.y.a)),rmse={};
  const error=k=>r=>r.y.a*(r.forecasts[k]-r.y.excess/r.y.a)**2;
  for(const k of Object.keys(sample[0].forecasts))rmse[k]=100*Math.sqrt(sum(sample.map(error(k)))/n);
  return {players:sample.length,n,rmse,vsNeutralMSE:paired(sample,error('candidate'),error('neutral')),
   vsHistoryMSE:paired(sample,error('candidate'),error('history'))};
 };
 const bands=[[0,39],[40,59],[60,79],[80,100]].map(([lo,hi])=>{
  const a=rows.filter(r=>r.grade>=lo&&r.grade<=hi),n=sum(a.map(r=>r.y.a));
  return {lo,players:a.length,n,actualPer100:100*sum(a.map(r=>r.y.excess))/n,
   predictedPer100:100*sum(a.map(r=>r.forecasts.candidate*r.y.a))/n};
 });
 return {all:detail(rows),established:detail(rows.filter(r=>r.x.a>=30)),noEarly:detail(rows.filter(r=>!r.x.a)),bands};
}
function validate(people,fitted){
 const rows=testRows(people,fitted),shots=rows.flatMap(r=>r.late),method=fitted.method;
 const brier=Object.fromEntries(keys.map(k=>[k,shotLoss(shots,k)/shots.length]));
 const zoneStats=Object.fromEntries(Object.entries(Object.groupBy(shots,s=>s.zone)).map(([z,a])=>[z,aggregate(a,method)]));
 return {brier,vsZone:paired(rows,r=>shotLoss(r.late,method),r=>shotLoss(r.late,'zone')),
  ...persistence(rows),zoneStats};
}
// Keep only the held-out peer stream for each athlete. Pool out-of-fold
// reference forecasts so all four groups share one national grading scale.
function fitNational(people,review){
 const models=[],ref=[];
 for(let f=0;f<4;f++){
  const fitted=fit(people,f);
  const {method,model,maps}=fitted;
  models.push({map:maps[f],method,model});
  for(const p of people.filter(p=>fold(p)===f)){
   const x=aggregate(attempts(p,OPEN,CUT),method);
   if(x.a>=30)ref.push(forecast(x,p.h,model));
  }
  if(review)review(fitted);
 }
 return {models,points:scaleFor(ref),reference:ref.length};
}
function run({people,allFga,games}){
 const pooled=[];
 let validation;
 const fitted=fitNational(people,m=>{
  pooled.push(...testRows(people,m));
  if(m.holdout===3)validation=validate(people,m);
 });
 const players=score(people,fitted);
 const rotated=persistence(pooled);
 const methods=fitted.models.map(x=>x.method);
 const count=fn=>players.filter(fn).length;
 const grades=players.map(p=>p.grade).sort((a,b)=>a-b);
 assert.equal(new Set(players.map(p=>p.id+':'+p.teamId)).size,people.length);
 assert.ok(grades.every(g=>Number.isInteger(g)&&g>=0&&g<=100));
 const scored=sum(players.map(p=>p.attempts));
 const warmup=sum(people.map(p=>p.shots.filter(s=>s.date<=OPEN).length));
 assert.equal(scored+warmup,allFga);
 const summary={rotated,methods,profiles:players.length,games,allFga,warmup,scored,reference:fitted.reference,
  unknown:sum(people.map(p=>p.shots.filter(s=>s.type==='unknown').length)),
  ftFolds:fitted.models.filter(x=>x.model.ftWeight).length,threeFolds:fitted.models.filter(x=>x.model.threeWeight).length,
  contestProfiles:count(p=>Object.keys(p.contest).length),
  direct:count(p=>p.attempts),history:count(p=>p.evidence==='history_only'),population:count(p=>p.evidence==='population_only'),
  thirtyPlus:count(p=>!p.limited),high:count(p=>p.grade>=90),highLimited:count(p=>p.grade>=90&&p.limited),
  highNoAttempts:count(p=>p.grade>=90&&!p.attempts),perfect:count(p=>p.grade===100),
  distribution:[0,.1,.25,.5,.75,.9,1].map(q=>grades[Math.floor(q*(grades.length-1))]),validation};
 return {players,summary};
}
module.exports={bucket,expected,benchmark,aggregate,forecast,scaleFor,rating,fit,fitNational,score,validate,run};
if(require.main===module)console.log(JSON.stringify(run(load(...process.argv.slice(2))).summary,null,2));
