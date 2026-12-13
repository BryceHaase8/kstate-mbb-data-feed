// Research only. Estimate self-generated attempts per 40, conditional on role.
'use strict';
const assert=require('node:assert/strict');
const {grade}=require('./shooting_grades_v02.cjs');
const {solve}=require('./rim_pressure_v01.cjs');
const sum=(a,f)=>a.reduce((s,p)=>s+f(p),0);
const hold=p=>Number(p.key.split(':')[0])%128>=96;
function subset(p,r){
 const t=r?.shots;
 return t&&t.makes<=p.k&&t.attempts-t.makes<=p.a-p.k?t.attempts:null;
}
function profile(p){
 const r=p.reports,x={};
 const solo=subset(p,r.solo),pull=subset(p,r.pull);
 if(pull!==null)x.pull=pull;
 if(r.iso&&subset(p,r.iso)!==null)x.iso=r.iso.n;
 for(const name of ['drive','pick','post']){
  const report=r[name];
  if(!report)continue;
  const labels={drive:['At Rim','Floater','Jumper'],pick:['At Rim','Midrange','3PA'],post:['Layup/Dunk','Hook','Jumper']}[name];
  for(const label of labels){
   const freq=report.rates['Ball Handler FGA '+label+' Freq'];
   // Continuous intensity proxy. Never pool actions or add to shot totals.
   if(Number.isFinite(freq))x[name+'/'+label]=report.n*freq/100;
  }
 }
 return {...p,x,solo};
}
function fit(rows){
 const a=rows.filter(p=>p.min>0&&p.solo!==null);
 const minutes=sum(a,p=>p.min),mu=sum(a,p=>40*p.solo)/minutes;
 // Poisson between-player rate variance after subtracting count noise.
 const variance=sum(a,p=>p.min*(40*p.solo/p.min-mu)**2-40*mu)/minutes;
 assert(variance>0);
 const prior=40*mu/variance;
 const cols=[];
 for(const key of new Set(a.flatMap(p=>Object.keys(p.x)))){
  const obs=a.filter(p=>key in p.x);
  if(obs.length<30)continue;
  const m=sum(obs,p=>p.min),mean=sum(obs,p=>40*p.x[key])/m;
  const sd=Math.sqrt(sum(obs,p=>p.min*(40*p.x[key]/p.min-mean)**2)/m);
  if(sd>0)cols.push({key,mean,sd});
 }
 const model={mu,prior,cols};
 const mat=cols.map((_,i)=>Array.from({length:cols.length+1},(_,j)=>i===j?minutes/10:0));
 for(const p of a){
  const z=features(p,model);z.push(40*p.solo/p.min-mu);
  mat.forEach((row,i)=>z.forEach((v,j)=>row[j]+=p.min*z[i]*v));
 }
 model.beta=solve(mat);
 const ref=a.filter(p=>p.min>=100).map(p=>forecast(p,model).rate).sort((a,b)=>a-b);
 const points=[[0,0],...[[.05,20],[.25,40],[.5,55],[.75,70],[.9,85],[.97,95],[.995,99]]
  .map(([q,g])=>[ref[Math.floor(q*(ref.length-1))],g])];
 points.push([2*points.at(-1)[0]-points.at(-2)[0],100]);
 assert(points.every(([v],i)=>!i||v>points[i-1][0]));
 return {...model,points};
}
function features(p,m){
 return m.cols.map(({key,mean,sd})=>p.min&&key in p.x?
  Math.max(-3,Math.min(3,(40*p.x[key]/p.min-mean)/sd)):0);
}
function forecast(p,m){
 const z=features(p,m),terms={};
 m.cols.forEach(({key},i)=>{if(p.min&&key in p.x)terms[key]=z[i]*m.beta[i];});
 const context=Math.max(0,m.mu+sum(Object.values(terms),v=>v));
 const w=p.min/(p.min+m.prior);
 // The context estimate replaces a share of the direct estimate. Both
 // describe the same shots, so the evidence weight is applied just once.
 const direct=p.min&&p.solo!==null;
 const raw=direct?40*p.solo/p.min:null;
 const estimate=direct?w*raw+(1-w)*context:context;
 const rate=m.mu+w*(estimate-m.mu);
 return {rate,terms,raw,context,evidence:direct?'direct':Object.keys(terms).length?'indirect':'population',
  limited:!direct||p.min<100};
}
function score(rows,m){
 const players=rows.map(p=>{
  const r=forecast(p,m),g=grade(r.rate,m);
  assert(Number.isInteger(g)&&g>=0&&g<=100);
  return {key:p.key,name:p.name,minutes:p.min,...r,grade:g};
 });
 const sorted=players.slice().sort((a,b)=>a.rate-b.rate);
 for(let i=0,j;i<sorted.length;i=j){
  j=i+1;while(j<sorted.length&&sorted[j].rate===sorted[i].rate)j++;
  for(let k=i;k<j;k++)sorted[k].percentile=Math.round(50*(i+j)/sorted.length);
 }
 return players;
}
function run([early,current]){
 const a=early.map(profile),b=current.map(profile);
 const m=fit(a.filter(p=>!hold(p))),players=score(b,m);
 const prev=new Map(a.map(p=>[p.key,p]));
 assert.equal(new Set(players.map(p=>p.key)).size,a.length);
 const tests=[];
 let revised=0,excluded=0;
 for(const p of b){
  const q=prev.get(p.key);
  assert(q);
  if(p.min===q.min&&p.reports.solo?.shots?.attempts!==q.reports.solo?.shots?.attempts)revised++;
  if(!hold(p)||!q.min||p.min<=q.min||q.solo===null||p.solo===null)continue;
  const n=p.solo-q.solo;
  const makes=p.reports.solo.shots.makes-q.reports.solo.shots.makes;
  if(n<0||makes<0||makes>n||makes>p.k-q.k||n-makes>p.a-q.a-(p.k-q.k)){excluded++;continue;}
  tests.push({min:p.min-q.min,y:40*n/(p.min-q.min),model:forecast(q,m).rate,
   simple:(40*q.solo+m.prior*m.mu)/(q.min+m.prior),population:m.mu});
 }
 const rmse=k=>tests.length?Math.sqrt(sum(tests,t=>t.min*(t.y-t[k])**2)/sum(tests,t=>t.min)):null;
 const grades=players.map(p=>p.grade).sort((a,b)=>a-b);
 const count=f=>players.filter(f).length;
 return {players,model:m,summary:{n:players.length,direct:count(p=>p.evidence==='direct'),
  indirect:count(p=>p.evidence==='indirect'),population:count(p=>p.evidence==='population'),
  limited:count(p=>p.limited),highLimited:count(p=>p.limited&&p.grade>=90),
  distribution:[0,.1,.25,.5,.75,.9,1].map(q=>grades[Math.floor(q*(grades.length-1))]),
  revised,excluded,test:tests.length,rmse:['population','simple','model'].map(rmse)}};
}
module.exports={profile,fit,forecast,score,run};
if(require.main===module)console.log(run(require('./shot_creation_data.cjs').load(...process.argv.slice(2))).summary);
