'use strict';
const assert=require('node:assert/strict');
const S=require('./shot_making_v01.cjs'),C=require('./shooting_grades_v04.cjs');
const open='2026-11-02',mid='2026-11-12',cut='2026-11-21';
const fold=p=>Math.floor((+p.id%128)/32);
const sum=(a,f)=>a.reduce((s,x)=>s+f(x),0);
const clip=x=>Math.max(.01,Math.min(.99,x));
const family=s=>s.value===3?'three':s.zone;
function load(root,syn){
 const logs=new Map();
 const {people}=require('./shot_making_data.cjs').load(root,syn,{log(s){
  for(const [id,rs] of Object.entries(s.players))for(const r of rs){
   const k=id+':'+r[3];if(!logs.has(k))logs.set(k,[]);
   logs.get(k).push([r[2],r[9],r[18],r[19],r[20]]);
  }
 }});
 return people.map(p=>({...p,logs:logs.get(p.id+':'+p.team)||[]}));
}
// Only earlier dates update individual shooting priors. The first date seeds peers.
function stream(p,m,end='9999'){
 const history={},rows=[];
 const h=(p.h.k-m.mu3*p.h.a)/(p.h.a+100);
 const shots=p.shots.filter(s=>s.date>open&&s.date<=end).sort((a,b)=>a.date.localeCompare(b.date));
 const map=m.maps[fold(p)];
 for(let i=0,j;i<shots.length;i=j){
  j=i+1;while(j<shots.length&&shots[j].date===shots[i].date)j++;
  const date=shots[i].date,ref=date<=cut?map.prior[date]:map.final;
  for(let k=i;k<j;k++){
   const s=shots[k],z=family(s),q=S.expected(ref,s).type;
   const a=history[z]||{n:0,d:0};
   rows.push({date,z,v:s.value,q,y:s.made,n:a.n,d:a.d,prior3:h,h:z==='three'?h:0});
  }
  for(let k=rows.length-(j-i);k<rows.length;k++){
   const r=rows[k],a=history[r.z]??={n:0,d:0};a.n++;a.d+=r.y-r.q;
  }
 }
 return rows;
}
const delta=(r,m)=>(r.d+m.strength*m.slope*r.h)/(r.n+m.strength);
function workload(p,end){
 const a=p.logs.filter(([d])=>d<=end),minutes=sum(a,r=>r[1]);
 if(minutes<50)return 'all';
 const rate=40*sum(a,r=>r[2])/minutes;
 return rate<8?'low':rate<14?'middle':'high';
}
function reference(entries){
 const out={};
 for(const [p,rows] of entries){
  const group=workload(p,cut);
  for(const k of new Set(['all',group])){
   const a=out[k]??={n:0,points:0,counts:{}};
   for(const r of rows){
    a.n++;a.points+=r.v*r.q;a.counts[r.z]=(a.counts[r.z]||0)+1;
   }
  }
 }
 return out;
}
// Center the ability adjustment on the same player's hypothetical peer mix.
// Uniform shooting improvement alone should not earn a selection bonus.
function evaluate(rows,m,ref){
 let national=0,personal=0,fit=0;
 for(const r of rows){
  const d=clip(r.q+delta(r,m))-r.q;
  national+=r.v*r.q;personal+=r.v*(r.q+d);
 }
 // Use prior information for all families, including ones never selected.
 const last={};
 for(let i=0,j;i<rows.length;i=j){
  j=i+1;while(j<rows.length&&rows[j].date===rows[i].date)j++;
  const adj={three:m.slope*rows[i].prior3};
  for(const [z,a] of Object.entries(last))adj[z]=(a.d+m.strength*(adj[z]||0))/(a.n+m.strength);
  const peer=sum(Object.entries(ref.counts),([z,n])=>n*(z==='three'?3:2)*(adj[z]||0))/ref.n;
  for(let k=i;k<j;k++){
   const r=rows[k],a=last[r.z]??={n:0,d:0};a.n++;a.d+=r.y-r.q;
   fit+=r.v*(clip(r.q+delta(r,m))-r.q)-peer;
  }
 }
 const n=rows.length,base=n*ref.points/ref.n;
 return {n,national:n?national/n:null,personal:n?personal/n:null,fit:n?fit/n:null,
  margin:(national-base+fit)/(n+m.shrink),generic:(national-base)/(n+m.shrink)};
}
function fit(people){
 const train=people.filter(p=>fold(p)!==3);
 const h=train.map(p=>p.h);
 const m={maps:S.benchmark(people,3),mu3:sum(h,t=>t.k)/sum(h,t=>t.a),shrink:30};
 const entries=train.map(p=>[p,stream(p,m,cut)]);
 const tune=entries.flatMap(([,a])=>a.filter(r=>r.date>mid));
 let best=Infinity;
 for(const strength of [25,50,100,200,400])for(const slope of [0,.25,.5,.75,1]){
  const loss=sum(tune,r=>(r.y-clip(r.q+delta(r,{strength,slope})))**2);
  if(loss<best){best=loss;m.strength=strength;m.slope=slope;}
 }
 m.ref=reference(entries);
 m.points=S.scaleFor(entries.filter(([,a])=>a.length>=30).map(([p,a])=>evaluate(a,m,m.ref[workload(p,cut)]).margin));
 return m;
}
function contest(p){
 const logs=p.logs.filter(([d])=>d<='2026-12-10');
 const by=new Map(Object.entries(p.contest).map(([k,three])=>[k,{shooting:{three}}]));
 const a=sum(logs,r=>r[4]),k=sum(logs,r=>r[3]),marginals={};
 for(const [path,t] of Object.entries(p.contest)){
  if(t.makes<=k&&t.attempts-t.makes<=a-k)marginals[path]=t.attempts/a;
 }
 return {...C.partition({current3PA:a,current3PM:k},by,'contest'),marginals};
}
function score(people,m){
 const players=people.map(p=>{
  const rows=stream(p,m),role=workload(p,'9999'),a=evaluate(rows,m,m.ref[role]);
  const rating=x=>a.n?S.rating(x,m.points):55;
  const grade=rating(a.margin);
  assert(Number.isInteger(grade)&&grade>=0&&grade<=100);
  return {key:p.id+':'+p.teamId,name:p.name,team:p.team,...a,role,grade,genericGrade:rating(a.generic),
   recheck:a.n<30&&grade>=90,percentile:null,evidence:!a.n?'population':a.n<30?'limited':'observed',contest:contest(p)};
 });
 const pool=players.filter(p=>p.n).sort((a,b)=>a.margin-b.margin);
 for(let i=0,j;i<pool.length;i=j){
  j=i+1;while(j<pool.length&&pool[j].margin===pool[i].margin)j++;
  for(let k=i;k<j;k++)pool[k].percentile=Math.round(50*(i+j)/pool.length);
 }
 assert.equal(new Set(players.map(p=>p.key)).size,people.length);
 return players;
}
// Test persistence of national shot mix, excluding all later makes from this target.
function persistence(people,m){
 const tests=[];
 for(const p of people.filter(p=>fold(p)===3)){
  const rows=stream(p,m),early=rows.filter(r=>r.date<=cut),late=rows.filter(r=>r.date>cut);
  if(!early.length||!late.length)continue;
  const ref=m.ref[workload(p,cut)],x=evaluate(early,m,ref);
  tests.push({n:late.length,early:early.length,y:sum(late,r=>r.q*r.v)/late.length-ref.points/ref.n,
   raw:x.generic*(early.length+m.shrink)/early.length,shrunk:x.generic,neutral:0});
 }
 return [tests,tests.filter(t=>t.early<30)].map(a=>({n:a.length,
  rmse:['neutral','raw','shrunk'].map(k=>Math.sqrt(sum(a,t=>t.n*(t.y-t[k])**2)/sum(a,t=>t.n)))}));
}
function run(people){
 const model=fit(people),players=score(people,model);
 const late=people.filter(p=>fold(p)===3).flatMap(p=>stream(p,model).filter(r=>r.date>cut));
 const count=f=>players.filter(f).length;
 const grades=players.map(p=>p.grade).sort((a,b)=>a-b);
 const summary={persistence:persistence(people,model),marginals:count(p=>Object.keys(p.contest.marginals).length),n:players.length,shots:sum(players,p=>p.n),fallback:count(p=>!p.n),
  limited:count(p=>p.evidence==='limited'),high:count(p=>p.grade>=90),highLimited:count(p=>p.grade>=90&&p.n<30),
  changed:count(p=>p.genericGrade!==p.grade),contest:count(p=>p.contest.bins),
  distribution:[0,.1,.25,.5,.75,.9,1].map(q=>grades[Math.floor(q*(grades.length-1))]),
  test:late.length,national:sum(late,r=>(r.y-r.q)**2)/late.length,
  personal:sum(late,r=>(r.y-clip(r.q+delta(r,model)))**2)/late.length};
 return {summary,model,players};
}
module.exports={load,fit,score,run,stream,evaluate,workload};
if(require.main===module)console.log(JSON.stringify(run(load(...process.argv.slice(2))).summary));
