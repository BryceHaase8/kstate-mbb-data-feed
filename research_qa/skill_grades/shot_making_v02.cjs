// DI research only. Correct expected points in aggregate; never manufacture
// event-level contest labels or add opportunities to the ESPN sample.
'use strict';
const assert=require('node:assert/strict');
const V=require('./shot_making_v01.cjs');
const {load,descriptors,key,families}=require('./shot_context_data.cjs');
const {solve}=require('./rim_pressure_v01.cjs');
const specs=descriptors(),groups=Object.keys(families);
const sum=xs=>xs.reduce((s,x)=>s+x,0);
const avg=xs=>xs.length?sum(xs)/xs.length:0;
const clip=(x,a,b)=>Math.min(b,Math.max(a,x));
const fold=p=>Math.floor((+p.id%128)/32);
const valid=x=>x&&Number.isSafeInteger(x.a)&&Number.isSafeInteger(x.k)&&x.k>=0&&x.k<=x.a;
function compatible(b,x){
 return !!(valid(b)&&valid(x)&&x.a>0&&x.k<=b.k&&x.a-x.k<=b.a-b.k);
}
function features(shots,method){
 const share=f=>shots.filter(f).length/shots.length;
 return [1,avg(shots.map(s=>s.q[method])),share(s=>s.zone==='Rim'||s.zone==='Corner 3'),
  share(s=>s.zone==='Short Paint'||s.zone==='Deep 3'),share(s=>s.type==='DunkShot'),
  share(s=>['pullup','stepback','floating'].includes(s.type)),share(s=>s.type==='LayUpShot')];
}
function profiles(people,view,fitted){
 return people.map(p=>{
  const {box,splits}=view.evidence[key(p)],parts={};
  for(const v of [2,3]){
   const all=p.shots.filter(s=>s.value===v&&s.date<=view.through);
   const shots=all.filter(s=>s.date>'2026-11-02');
   if(!shots.length||!compatible(box[v],{a:all.length,k:sum(all.map(s=>s.made))}))continue;
   const method=fitted.models[fold(p)].method;
   parts[v]={b:box[v],n:shots.length,expected:sum(shots.map(s=>s.q[method])),x:features(shots,method)};
  }
  return {id:p.id,parts,splits};
 });
}
// Among compatible mixed peers, contrast each player's split with their
// complement. The matched regression estimates usual exposure given ESPN mix.
// Equal player shots have equal regression weight. Penalize slopes, not intercept.
function benchmark(rows,spec,excluded){
 const A=Array.from({length:7},(_,i)=>Array.from({length:8},(_,j)=>i===j&&i>0?100:0));
 let n=0,left=0,right=0,weight=0,contrast=0;
 for(const p of rows){
  if(fold(p)===excluded)continue;
  const r=p.parts[spec.value],t=p.splits[spec.key];
  if(!r||!compatible(r.b,t)||t.a===r.b.a)continue;
  const {b,x}=r,rest=b.a-t.a,w=t.a*rest/b.a;
  n++;left+=t.a;right+=rest;weight+=w;
  contrast+=w*(t.k/t.a-(b.k-t.k)/rest);
  for(let i=0;i<7;i++){
   for(let j=0;j<7;j++)A[i][j]+=b.a*x[i]*x[j];
   A[i][7]+=t.a*x[i];
  }
 }
 if(n<30||left<100||right<100)return null;
 return {gap:contrast/weight,beta:solve(A),peers:n};
}
function train(rows){
 return [0,1,2,3].map(f=>Object.fromEntries(specs.map(d=>[d.key,benchmark(rows,d,f)])));
}
function alternatives(p,models){
 const byValue={2:{},3:{}};
 for(const d of specs){
  const r=p.parts[d.value],t=p.splits[d.key],m=models[fold(p)][d.key];
  if(!m||!r||!compatible(r.b,t))continue;
  const usual=clip(sum(r.x.map((v,i)=>v*m.beta[i])),0,1);
  const share=t.a/r.b.a;
  const delta=r.n*(share-usual)*m.gap;
  const bucket=byValue[d.value][d.family]??=[];
  bucket.push({name:d.name,delta,attempts:t.a,makes:t.k,share,usual});
 }
 return byValue;
}
function adjustment(parts,byValue,use=groups){
 let points=0;
 for(const v of [2,3]){
  const r=parts[v];if(!r)continue;
  const vals=use.filter(g=>byValue[v][g]?.length).map(g=>avg(byValue[v][g].map(t=>t.delta)));
  points+=v*clip(avg(vals),-r.expected,r.n-r.expected);
 }
 return points;
}
function score(people,view,fitted,models){
 const prior=V.score(people,fitted);
 const rows=profiles(people,view,fitted);
 const players=rows.map((p,i)=>{
  const old=prior[i],byValue=alternatives(p,models),delta=adjustment(p.parts,byValue);
  const {model}=fitted.models[fold(p)];
  const calculate=change=>{
   const value=old.estimatedPer100-100*change/(old.attempts+model.strength);
   return {grade:V.rating(value/100,fitted.points),value};
  };
  const {grade,value}=calculate(delta);
  const ablation=Object.fromEntries(groups.map(g=>[g,calculate(adjustment(p.parts,byValue,groups.filter(h=>g!==h)))]));
  const alone=Object.fromEntries(groups.map(g=>[g,calculate(adjustment(p.parts,byValue,[g]))]));
  const expected=old.expected===null?null:old.expected+delta;
  assert.ok(Number.isInteger(grade)&&grade>=0&&grade<=100);
  if(!delta)assert.equal(grade,old.grade);
  if(expected!==null)assert.ok(expected>=-1e-8&&expected<=old.attempts*3+1e-8);
  // Zone expectations stay at v0.1 since the marginal reports are not event-linked.
  const {byZone,contest,...rest}=old;
  return {...rest,grade,expected,estimatedPer100:value,observedPer100:old.attempts?100*(old.actual-expected)/old.attempts:null,
   espnByZone:byZone,previous:old.grade,previousEstimate:old.estimatedPer100,previousExpected:old.expected,
   context:byValue,through:view.through,expectedChange:delta,ablation,alone};
 });
 const list=players.slice().sort((a,b)=>a.estimatedPer100-b.estimatedPer100);
 for(let i=0,j;i<list.length;i=j){
  j=i+1;while(j<list.length&&list[i].estimatedPer100===list[j].estimatedPer100)j++;
  for(let k=i;k<j;k++)list[k].nationalPercentile=Math.round(50*(i+j)/list.length);
 }
 return players;
}
function fit(people,view,base=V.fitNational(people)){
 V.score(people,base);
 return {base,models:train(profiles(people,view,base))};
}
const has=(p,g)=>[2,3].some(v=>p.context[v][g]?.length);
function diagnostics(players){
 const n=f=>players.filter(f).length;
 const grades=players.map(p=>p.grade).sort((a,b)=>a-b);
 const deltas=players.map(p=>p.grade-p.previous);
 const applied=p=>groups.some(g=>has(p,g));
 return {profiles:players.length,used:n(applied),two:n(p=>Object.keys(p.context[2]).length),
  three:n(p=>Object.keys(p.context[3]).length),multiple:n(p=>groups.filter(g=>has(p,g)).length>=2),
  reports:Object.fromEntries(specs.map(d=>[d.key,n(p=>p.context[d.value][d.family]?.some(t=>t.name===d.name))])),
  families:Object.fromEntries(groups.map(g=>[g,{used:n(p=>has(p,g)),changedIfRemoved:n(p=>p.grade!==p.ablation[g].grade),aloneChanged:n(p=>p.previous!==p.alone[g].grade)}])),
  up:n(p=>p.grade>p.previous),down:n(p=>p.grade<p.previous),meanAbs:avg(deltas.map(Math.abs)),
  maxAbs:Math.max(...deltas.map(Math.abs)),high:n(p=>p.grade>=90),indirectHigh:n(p=>!p.attempts&&p.grade>=90),
  positive:n(p=>p.expectedChange< -1e-9),negative:n(p=>p.expectedChange>1e-9),
  distribution:[0,.1,.25,.5,.75,.9,1].map(q=>grades[Math.floor(q*(grades.length-1))])};
}
function forward(people,view,base){
 // Forecast as of Dec 9 with the Dec 10 pregame reports; skip Dec 10 entirely.
 const early=people.map(p=>({...p,shots:p.shots.filter(s=>s.date<=view.through)}));
 const {models}=fit(early,view,base),players=score(early,view,base,models);
 const rows=[];
 for(const [i,p] of people.entries()){
  const {method,map}=base.models[fold(p)];
  const shots=p.shots.filter(s=>s.date===view.test).map(s=>({...s,q:V.expected(map.final,s)}));
  if(!shots.length)continue;
  const y=V.aggregate(shots,method),r=players[i];
  const err=x=>y.a*(100*y.excess/y.a-x)**2;
  const only=Object.fromEntries(groups.map(g=>[g,err(r.alone[g].value)]));
  const omit=Object.fromEntries(groups.map(g=>[g,err(r.ablation[g].value)]));
  rows.push({only,omit,n:y.a,old:err(r.previousEstimate),now:err(r.estimatedPer100),used:groups.some(g=>has(r,g))});
 }
 function compare(xs){
  const attempts=sum(xs.map(x=>x.n)),n=xs.length;
  const d=sum(xs.map(x=>x.now-x.old))/attempts;
  const margin=1.96*Math.sqrt(n/(n-1)*sum(xs.map(x=>(x.now-x.old-x.n*d)**2)))/attempts;
  return {players:n,attempts,old:Math.sqrt(sum(xs.map(x=>x.old))/attempts),now:Math.sqrt(sum(xs.map(x=>x.now))/attempts),mse95:[d-margin,d+margin]};
 }
 const metrics=kind=>Object.fromEntries(groups.filter(g=>!view.partial||['play','contest'].includes(g))
  .map(g=>[g,Math.sqrt(sum(rows.map(r=>r[kind][g]))/sum(rows.map(r=>r.n)))]));
 return {test:view.test,all:compare(rows),adjusted:compare(rows.filter(r=>r.used)),only:metrics('only'),omit:metrics('omit')};
}
function run({people,views}){
 const latest=views.at(-1);
 const {base,models}=fit(people,latest),players=score(people,latest,base,models);
 return {players,summary:{...diagnostics(players),forward:views.slice(0,-1).map(view=>forward(people,view,base))}};
}
module.exports={fit,score,run,compatible,benchmark,alternatives,adjustment,features,profiles,forward};
if(require.main===module)console.log(JSON.stringify(run(load(...process.argv.slice(2))).summary,null,2));
