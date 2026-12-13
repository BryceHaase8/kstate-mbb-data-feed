// DI research. Pinned input adapter; fit and score remain separate for future refreshes.
'use strict';
const assert=require('node:assert/strict');
const {classify,gameEvents}=require('./rim_context.cjs');
const {grade}=require('./shooting_grades_v02.cjs');
const zones=['Short Paint','Midrange'];
const pair=()=>({a:0,k:0});
const blank=()=>[pair(),pair(),pair()]; // short, long, FT
const add=(x,y)=>({a:x.a+y.a,k:x.k+y.k});
const combine=(x,y)=>x.map((v,i)=>add(v,y[i]));
const total=xs=>xs.reduce(add,pair());
const pct=x=>x.a?x.k/x.a:null;
const period=d=>d<='2026-11-12'?0:d<='2026-11-21'?1:2;
const label=r=>/\bfloat(?:er|ing)\b/i.test(r.text)?'floating':
 /\bpull[ -]?up\b/i.test(r.text)?'pullup':'other';
function load(root,syn,observer={}){
 const players=new Map(),index=new Map(),dates=new Map(),games=new Map(),seen=new Set();
 const qa={unmatchedFT:0};
 require('./finishing_v01.cjs').load(root,syn,{
  history(roster,by){
   observer.history?.(by);
   for(const [id,name,t] of roster.players){
    const p={id:String(id),teamId:String(t),name,team:roster.teams[t],periods:[blank(),blank(),blank()],
     history:pair(),types:{},floater:null,hasShots:false};
    for(const r of by.get(p.id)||[])if(r.season<2027&&r.m>0)
     p.history=add(p.history,{a:r.fa,k:r.fk});
    players.set(id+':'+t,p);
    const key=id+':'+p.team;assert.ok(!index.has(key));index.set(key,p);
   }
   assert.equal(players.size,roster.players.length);
  },
  log(s){
   assert.deepEqual([3,21,22].map(i=>s.fields[i]),['team','ftm','fta']);
   for(const [id,rows] of Object.entries(s.players))for(const r of rows){
    dates.set(r[1],r[2]);
    const p=index.get(id+':'+r[3]);
    if(!p){qa.unmatchedFT++;continue;}
    const k=id+':'+r[1];assert.ok(!seen.has(k));seen.add(k);
    assert.ok(Number.isSafeInteger(r[21])&&Number.isSafeInteger(r[22])&&r[22]>=r[21]&&r[21]>=0);
    const ft=p.periods[period(r[2])][2];ft.a+=r[22];ft.k+=r[21];
   }
  },
  shots(s,rows){
   for(const r of rows){
    const p=players.get(r.athlete_id+':'+r.team_id);assert.ok(!p.hasShots);p.hasShots=true;
    for(const [g,t,,v,k,x,y,assist,z] of s.players[p.id]){
     const i=zones.indexOf(z);
     if(t!==p.teamId||i<0)continue;
     assert.ok(v===2&&dates.has(g));
     const q=p.periods[period(dates.get(g))][i];q.a++;q.k+=k;
     if(!games.has(g))games.set(g,[]);
     games.get(g).push({p,k,zone:i,distance:Math.hypot(x,y-5.25),key:[p.id,t,k,x,y,assist||''].join(':')});
    }
    for(const [i,z] of zones.entries()){
     const q=r.shots.zones[z];
     assert.deepEqual(total(p.periods.map(x=>x[i])),{a:q.attempts,k:q.makes});
    }
   }
  },
  report(name,rows){
   if(name!=='Drives/All Drives')return;
   for(const r of rows){
    const freq=r.rates['Ball Handler FGA Floater Freq']?.value;
    const ppc=r.rates['Ball Handler FGA Floater PPC']?.value;
    if(freq>0&&Number.isFinite(ppc))players.get(r.athlete_id+':'+r.team_id).floater=
     {drives:r.opportunity.count,frequencyPct:freq,ppc};
   }
  }
 });
 const stats={};
 for(const [g,events] of gameEvents(root,[...games.keys()])){
  const rows=games.get(g),types=classify(events,rows,false,label);
  rows.forEach(({p,k,zone,distance},i)=>{
   observer.event?.(p,period(dates.get(g)),zone,distance,types[i],k);
   for(const bucket of [stats,p.types]){
    const x=bucket[types[i]]??=pair();x.a++;x.k+=k;
   }
  });
 }
 for(const p of players.values()){
  const [first,second,late]=p.periods;
  p.start=combine(first,[pair(),pair(),p.history]);
  p.middle=second;p.early=combine(p.start,second);p.late=late;p.all=combine(p.early,late);
  assert.deepEqual(total(Object.values(p.types)),add(p.all[0],p.all[1]));
 }
 return {people:[...players.values()],stats,qa};
}
// Center the other zone before borrowing. No attempt enters a zone estimate twice.
const clamp=p=>Math.min(.99,Math.max(.01,p));
function predict(x,m,i){
 const own=x[i],other=x[1-i],ft=x[2];
 const prior=clamp(m.mu[i]+m.slope*(ft.k-m.mu[2]*ft.a)/(ft.a+m.ftK));
 const translated=other.k+other.a*(m.mu[i]-m.mu[1-i]);
 return clamp((own.k+m.pool*translated+m.k*prior)/(own.a+m.pool*other.a+m.k));
}
function neutral(x,m){
 return m.share*predict(x,m,0)+(1-m.share)*predict(x,m,1);
}
function centers(players,field){
 const totals=[0,1,2].map(i=>total(players.map(p=>p[field][i])));
 assert.ok(totals.every(t=>t.a>0));
 return {mu:totals.map(pct),share:totals[0].a/(totals[0].a+totals[1].a)};
}
const brier=(x,q)=>x.k*(1-q)**2+(x.a-x.k)*q*q;
function fit(players){
 const train=players.filter(p=>+p.id%128<96);
 const start=centers(train,'start'),early=centers(train,'early');
 const tune=train.filter(p=>p.middle[0].a+p.middle[1].a);
 const best={};
 for(const k of [5,10,20,40,80,160,320])
 for(const pool of [0,.25,.5,.75,1])
 for(const slope of [0,.1,.2,.3,.4,.5])
 for(const ftK of slope?[10,30,60,120]:[30]){
  const model={...start,k,pool,slope,ftK};
  let loss=0;
  for(const p of tune)for(const i of [0,1])loss+=brier(p.middle[i],predict(p.start,model,i));
  for(const key of ['candidate',...(!slope?['withoutFT']:[]),...(!pool?['separate']:[]),...(pool===1?['shared']:[])]){
   if(!best[key]||loss<best[key].loss)best[key]={loss,model:{...model,...early}};
  }
 }
 const models=Object.fromEntries(Object.entries(best).map(([key,b])=>[key,b.model]));
 const a=train.filter(p=>p.early[0].a+p.early[1].a>=10).map(p=>neutral(p.early,models.candidate)).sort((a,b)=>a-b);
 assert.ok(a.length>=100);
 const points=[[0,0],...[[.05,20],[.25,40],[.5,55],[.75,70],[.9,85],[.97,95],[.995,99]]
  .map(([q,g])=>[a[Math.floor(q*(a.length-1))],g])];
 points.push([Math.min(1,2*points.at(-1)[0]-points.at(-2)[0]),100]);
 for(let i=1;i<points.length;i++)assert.ok(points[i][0]>points[i-1][0]);
 return {models,scale:{points,n:a.length}};
}
function evaluate(players,models,indices=[0,1]){
 const test=players.filter(p=>+p.id%128>=96&&indices.some(i=>p.late[i].a));
 const sum=xs=>xs.reduce((s,v)=>s+v,0);
 const n=test.map(p=>sum(indices.map(i=>p.late[i].a))),N=sum(n);
 const fn={zoneMean:(x,i)=>models.candidate.mu[i],raw:(x,i)=>pct(x[i])??models.candidate.mu[i]};
 for(const [k,m] of Object.entries(models))fn[k]=(x,i)=>predict(x,m,i);
 const scores={},errors={};
 for(const [k,f] of Object.entries(fn)){
  let bias=0;
  errors[k]=test.map(p=>sum(indices.map(i=>{
   const q=f(p.early,i),y=p.late[i];
   bias+=q*y.a-y.k;
   return brier(y,q);
  })));
  scores[k]=sum(errors[k])/N;
  if(k==='candidate')scores.biasPP=100*bias/N;
 }
 const paired={};
 for(const k of ['zoneMean','withoutFT','separate','shared']){
  const d=scores.candidate-scores[k],l=test.length;
  const margin=1.96*Math.sqrt(l/(l-1)*sum(errors.candidate.map((x,i)=>(x-errors[k][i]-d*n[i])**2)))/N;
  paired[k]=[d-margin,d+margin];
 }
 return {players:test.length,attempts:N,scores,paired};
}
function score(people,{models,scale}){
 const m=models.candidate;
 const players=people.map(p=>{
  const x=p.all;
  for(const t of x)assert.ok(Number.isSafeInteger(t.a)&&Number.isSafeInteger(t.k)&&t.k>=0&&t.k<=t.a);
  const a=x[0].a+x[1].a;
  const evidence=a?'direct':x[2].a&&m.slope?'ft_only':'population_only';
  const probability=neutral(x,m),g=grade(probability,scale);
  assert.ok(Number.isInteger(g)&&g>=0&&g<=100);
  return {id:p.id,teamId:p.teamId,name:p.name,team:p.team,grade:g,probability,evidence,
   limitedEvidence:a<10,hasShotRecord:p.hasShots,attempts:a,freeThrows:x[2],
   zones:zones.map((zone,i)=>({zone,observed:p.hasShots?x[i]:null,forecast:predict(x,m,i)})),
   shotTypes:p.types,synergyFloater:p.floater};
 });
 const ranked=players.slice().sort((a,b)=>a.probability-b.probability);
 for(let i=0,j;i<ranked.length;i=j){
  j=i+1;while(j<ranked.length&&ranked[j].probability===ranked[i].probability)j++;
  for(let k=i;k<j;k++)ranked[k].nationalPercentile=Math.round(50*(i+j)/ranked.length);
 }
 return players;
}
// Compare early grade bands to subsequent outcomes at the observed zone mix.
function bands(people,{models,scale}){
 const m=models.candidate;
 return [[0,39],[40,59],[60,79],[80,100]].map(([lo,hi])=>{
  let players=0,k=0,a=0,expected=0,pooled=0;
  for(const p of people){
   if(+p.id%128<96||!p.late[0].a&&!p.late[1].a)continue;
   const g=grade(neutral(p.early,m),scale);
   if(g<lo||g>hi)continue;
   players++;
   for(const i of [0,1]){
    const y=p.late[i];
    a+=y.a;k+=y.k;expected+=predict(p.early,m,i)*y.a;pooled+=m.mu[i]*y.a;
   }
  }
  return {lo,hi,players,a,k,observed:ratio(k,a),predicted:ratio(expected,a),zoneMean:ratio(pooled,a)};
 });
}
const ratio=(x,n)=>n?x/n:null;
function run({people,stats,qa}){
 const fitted=fit(people),players=score(people,fitted),count=f=>players.filter(f).length;
 const grades=players.map(p=>p.grade).sort((a,b)=>a-b);
 const m=fitted.models.candidate;
 const summary={profiles:players.length,reference:fitted.scale.n,qa,stats,
  zones:zones.map((zone,i)=>({zone,...total(people.map(p=>p.all[i])),players:count(p=>p.zones[i].observed?.a>0)})),
  syFloater:count(p=>p.synergyFloater),both:count(p=>p.zones.every(z=>z.observed?.a>0)),
  direct:count(p=>p.attempts>0),ftOnly:count(p=>p.evidence==='ft_only'),population:count(p=>p.evidence==='population_only'),
  tenPlus:count(p=>!p.limitedEvidence),noShots:count(p=>!p.hasShotRecord),
  high:count(p=>p.grade>=90),highLimited:count(p=>p.grade>=90&&p.limitedEvidence),
  highFT:count(p=>p.grade>=90&&!p.attempts),perfect:count(p=>p.grade===100),
  distribution:[0,.1,.25,.5,.75,.9,1].map(q=>grades[Math.floor(q*(grades.length-1))]),
  usesFT:m.slope>0,sharing:m.pool===0?'none':m.pool===1?'full':'partial',
  bands:bands(people,fitted),validation:evaluate(people,fitted.models),byZone:[0,1].map(i=>evaluate(people,fitted.models,[i])),
  sparse:evaluate(people.filter(p=>!p.early[0].a&&!p.early[1].a),fitted.models)};
 return {players,summary};
}
module.exports={load,fit,score,run,predict,neutral,label,period};
if(require.main===module)console.log(JSON.stringify(run(load(...process.argv.slice(2))).summary,null,2));
