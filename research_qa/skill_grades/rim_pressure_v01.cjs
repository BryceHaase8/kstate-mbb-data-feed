// DI-only paired review. Finishing loader supplies the same authenticated pins.
'use strict';
const assert=require('node:assert/strict');
const fin=require('./finishing_v01.cjs');
const {grade}=require('./shooting_grades_v02.cjs');
const zero=()=>({min:0,rim:0,fta:0,fga:0});
const add=(a,b)=>Object.fromEntries(Object.keys(a).map(k=>[k,a[k]+b[k]]));
const sum=xs=>xs.reduce((s,x)=>s+x,0);
const total=xs=>xs.reduce(add,zero());
const ratio=(a,b)=>b?a/b:null;
function matched(r,shot){
 const [,,,,,,,,,m,,,,,,,,fgm,fga,pm,pa,,fta]=r;
 if(!(Number.isFinite(m)&&m>0&&Number.isSafeInteger(fta)&&fta>=0))return null;
 const s=shot??{fgm:0,fga:0,pm:0,pa:0,rim:0};
 if(s.fgm!==fgm||s.fga!==fga||s.pm!==pm||s.pa!==pa)return null;
 return {min:m,rim:s.rim,fta,fga};
}
function load(root,syn,observer={}){
 const players=new Map(),games=new Set(),shots=new Map(),logs=[];
 const data=fin.load(root,syn,{
  history(roster,by){
   for(const [id,name,t] of roster.players){
    const history=(by.get(String(id))||[]).filter(r=>r.season<2027&&r.m>0);
    players.set(id+':'+t,{id:String(id),name,team:roster.teams[t],teamId:String(t),
     history:total(history.map(r=>({min:r.m,fta:r.fa,fga:r.fga-r.a,rim:0}))),
     start:zero(),middle:zero(),late:zero(),onBall:null,offBall:{}});
   }
  },
  log(s){
   observer.log?.(s);
   assert.deepEqual([3,9,17,18,19,20,22].map(i=>s.fields[i]),['team','minutes','fgm','fga','threePm','threePa','fta']);
   for(const [id,rs] of Object.entries(s.players))for(const r of rs)logs.push([id,r]);
  },
  shots(s,rows){
   observer.shots?.(s,rows);
   for(const row of rows){
    const id=row.athlete_id;
    for(const [g,t,,v,k,,,,z] of s.players[id]){
     if(t!==row.team_id)continue;
     games.add(g+':'+t);
     const key=id+':'+t+':'+g;
     const x=shots.get(key)??{fga:0,fgm:0,pa:0,pm:0,rim:0};
     x.fga++;x.fgm+=k;if(v===3){x.pa++;x.pm+=k;}
     if(z==='Rim')x.rim++;
     shots.set(key,x);
    }
   }
  },
  report(report,rows){
   for(const r of rows){
    const p=players.get(r.athlete_id+':'+r.team_id);
    if(report==='Drives/All Drives'){
     const freq=k=>r.rates[k]?.value??null;
     p.onBall={drives:r.opportunity.count,rimPct:freq('Ball Handler FGA At Rim Freq'),foulPct:freq('Foul Freq')};
    }else if(['Play Types/Cut','Play Types/P&R Roll Man'].includes(report)){
     p.offBall[report]={possessions:r.opportunity.count,twoAttempts:r.shooting.two?.attempts??null};
    }
   }
  }
 });
 const index=new Map(),seen=new Set();
 for(const p of players.values()){
  const key=p.id+':'+p.team;
  assert.ok(!index.has(key));index.set(key,p);
 }
 const qa={matched:0,zeroFGA:0,noGame:0,unmatchedTeam:0,invalid:0,zeroMinutes:0};
 for(const [id,r] of logs){
  const p=index.get(id+':'+r[3]);
  if(!p){qa.unmatchedTeam++;continue;}
  const key=id+':'+p.teamId+':'+r[1];
  assert.ok(!seen.has(key));seen.add(key);
  if(!games.has(r[1]+':'+p.teamId)){qa.noGame++;continue;}
  if(r[9]===0){qa.zeroMinutes++;continue;}
  const x=matched(r,shots.get(key));
  if(!x){qa.invalid++;continue;}
  observer.matched?.(p,r[2],x);
  qa.matched++;qa.zeroFGA+=Number(!x.fga);
  const field=r[2]<='2026-11-12'?'start':r[2]<='2026-11-21'?'middle':'late';
  p[field]=add(p[field],x);
 }
 for(const p of players.values()){
  p.early=add(p.start,p.middle);p.all=add(p.early,p.late);
 }
 observer.finishing?.(data.people);
 return {people:[...players.values()],qa,finishing:fin.run(data)};
}
// Poisson log link. Fit early-to-middle forecasts on training athletes only.
// Centered features vanish when exposure is missing. Historical FGA here means 2PA.
function features(p,x,m){
 const h=p.history;
 const rate=(s,k,center,w)=>(40*s[k]-center*s.min)/(s.min+w);
 const a=[1,rate(x,'rim',m.rim,m.w)];
 if(m.history)a.push(rate(h,'fga',m.two,200),rate(h,'fta',m.ft,200));
 if(m.fta)a.push(rate(x,'fta',m.ft,m.w));
 return a;
}
const predict=(a,b)=>Math.exp(sum(a.map((v,i)=>v*b[i])));
function solve(A){
 for(let i=0;i<A.length;i++){
  const d=A[i][i];assert.ok(d>1e-10);
  A[i]=A[i].map(v=>v/d);
  for(let j=0;j<A.length;j++)if(i!==j){
   const f=A[j][i];A[j]=A[j].map((v,k)=>v-f*A[i][k]);
  }
 }
 return A.map(r=>r.at(-1));
}
function fit(train,history,fta,w){
 const s=total(train.map(p=>p.start)),h=total(train.map(p=>p.history));
 const m={w,history,fta,rim:40*s.rim/s.min,two:40*h.fga/h.min,ft:40*h.fta/h.min};
 const rows=train.filter(p=>p.middle.min).map(p=>[features(p,p.start,m),p.middle]);
 const b=rows[0][0].map((_,i)=>i?0:Math.log(m.rim));
 for(let iter=0;iter<30;iter++){
  const A=b.map(()=>Array(b.length+1).fill(0));
  for(const [a,y] of rows){
   const mu=predict(a,b)*y.min/40;
   for(let i=0;i<b.length;i++){
    for(let j=0;j<b.length;j++)A[i][j]+=a[i]*a[j]*mu;
    A[i][b.length]+=a[i]*(y.rim-mu);
   }
  }
  const step=solve(A);
  step.forEach((v,i)=>b[i]+=v);
  if(Math.max(...step.map(Math.abs))<1e-8)return {...m,b};
 }
 throw Error('No convergence');
}
const forecast=(p,x,m)=>predict(features(p,x,m),m.b);
function loss(y,q){
 const mu=q*y.min/40;
 return 2*(mu-y.rim+(y.rim?y.rim*Math.log(y.rim/mu):0));
}
function select(train,history,fta){
 const inner=train.filter(p=>+p.id%128<72);
 const valid=train.filter(p=>+p.id%128>=72&&p.middle.min);
 const score=w=>{
  const m=fit(inner,history,fta,w);
  return sum(valid.map(p=>loss(p.middle,forecast(p,p.start,m))));
 };
 const w=[20,50,100,200,400].map(w=>[w,score(w)]).sort((a,b)=>a[1]-b[1])[0][0];
 return fit(train,history,fta,w);
}
function evaluate(test,models){
 const y=total(test.map(p=>p.late)),scores={},errors={};
 const metrics={pooled:()=>models.full.rim,raw:p=>p.early.min?40*p.early.rim/p.early.min:models.full.rim};
 for(const [key,m] of Object.entries(models))metrics[key]=p=>forecast(p,p.early,m);
 for(const [key,fn] of Object.entries(metrics)){
  const res=test.map(p=>fn(p)*p.late.min/40-p.late.rim);
  scores[key]={mae40:40*sum(res.map(Math.abs))/y.min,bias40:40*sum(res)/y.min};
  if(models[key]){
   errors[key]=test.map(p=>loss(p.late,fn(p)));
   scores[key].deviance=sum(errors[key])/test.length;
  }
 }
 const paired={};
 for(const k of ['rim','history']){
  const d=errors.full.map((v,i)=>v-errors[k][i]),n=d.length,avg=sum(d)/n;
  const margin=1.96*Math.sqrt(sum(d.map(x=>(x-avg)**2))/(n*(n-1)));
  paired[k]=[avg-margin,avg+margin];
 }
 return {n:test.length,attempts:y.rim,minutes:y.min,scores,paired};
}
function anchors(train,m){
 const a=train.filter(p=>p.early.min>=50).map(p=>forecast(p,p.early,m)).sort((x,y)=>x-y);
 assert.ok(a.length>=100);
 const points=[[0,0],...[[.05,20],[.25,40],[.5,55],[.75,70],[.9,85],[.97,95],[.995,99]].map(([q,g])=>[a[Math.floor(q*(a.length-1))],g])];
 points.push([2*points.at(-1)[0]-points.at(-2)[0],100]);
 for(let i=1;i<points.length;i++)assert.ok(points[i][0]>points[i-1][0]);
 return {points,n:a.length};
}
function correlation(rows){
 const x=rows.map(p=>p.pressure),y=rows.map(p=>p.finishing.grade);
 const center=a=>{const mean=sum(a)/a.length;return a.map(v=>v-mean);};
 const a=center(x),b=center(y);
 const dot=(u,v)=>sum(u.map((z,i)=>z*v[i]));
 return dot(a,b)/Math.sqrt(dot(a,a)*dot(b,b));
}
function run(input){
 const {people,finishing,qa}=input;
 const train=people.filter(p=>+p.id%128<96);
 const test=people.filter(p=>+p.id%128>=96&&p.late.min);
 const models={rim:select(train,false,false),history:select(train,true,false),full:select(train,true,true)};
 const m=models.full,scale=anchors(train,m);
 const players=people.map((p,i)=>{
  const f=finishing.players[i],x=p.all;
  assert.deepEqual([p.id,p.teamId],[f.id,f.teamId]);
  assert.ok(x.rim<=(f.rim?.a??0));
  const rate=forecast(p,x,m),pressure=grade(rate,scale);
  assert.ok(Number.isFinite(rate)&&Number.isInteger(pressure)&&pressure>=0&&pressure<=100);
  return {id:p.id,team:p.team,name:p.name,teamId:p.teamId,pressure,rate,
   evidence:x.min?(x.min>=50?'matched':'limited_minutes'):p.history.min?'history_only':'population_only',
   minutes:x.min,attempts:x.min?x.rim:null,share:ratio(x.rim,x.fga),freeThrowRate:ratio(x.fta,x.fga),
   onBall:p.onBall,offBall:p.offBall,finishing:f};
 });
 const pool=players.map(p=>p.rate).sort((a,b)=>a-b);
 const ranks=new Map();
 for(let i=0,j;i<pool.length;i=j){
  j=i+1;while(pool[j]===pool[i])j++;
  ranks.set(pool[i],Math.round(50*(i+j)/pool.length));
 }
 for(const p of players)p.nationalPercentile=ranks.get(p.rate);
 const count=fn=>players.filter(fn).length;
 const grades=players.map(p=>p.pressure).sort((a,b)=>a-b);
 const reliable=players.filter(p=>p.minutes>=100&&p.attempts>=10);
 const summary={qa,n:players.length,matched:total(people.map(p=>p.all)),reference:scale.n,
  evidence:Object.fromEntries(['matched','limited_minutes','history_only','population_only'].map(k=>[k,count(p=>p.evidence===k)])),
  zero:count(p=>p.attempts===0),drives:count(p=>p.onBall),foul:count(p=>p.onBall?.foulPct!=null),
  cuts:count(p=>p.offBall['Play Types/Cut']),rolls:count(p=>p.offBall['Play Types/P&R Roll Man']),
  distribution:[0,.1,.25,.5,.75,.9,1].map(q=>grades[Math.floor(q*(grades.length-1))]),
  high:count(p=>p.pressure>=90),highLimited:count(p=>p.pressure>=90&&p.minutes<50),perfect:count(p=>p.pressure===100),
  correlation:correlation(players),subset:reliable.length,subsetCorrelation:correlation(reliable),
  joint: [[true,true],[true,false],[false,true],[false,false]].map(([a,b])=>reliable.filter(p=>(p.pressure>=70)===a&&(p.finishing.grade>=70)===b).length),
  validation:evaluate(test,models),earlyZero:evaluate(test.filter(p=>p.early.min&&!p.early.rim),models),noEarly:evaluate(test.filter(p=>!p.early.min),models),finishing:finishing.summary};
 return {players,summary};
}
module.exports={run,load,matched,features,fit,forecast,loss,anchors,select,solve};
if(require.main===module)console.log(JSON.stringify(run(load(...process.argv.slice(2))).summary,null,2));
