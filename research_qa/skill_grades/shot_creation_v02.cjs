'use strict';
const assert=require('node:assert/strict');
const V=require('./shot_creation_v01.cjs'),review=require('./shot_creation_review.cjs');
const {grade}=require('./shooting_grades_v02.cjs');
const load=(root,syn)=>require('./shot_creation_data.cjs').load(root,syn,review.extra);
const held=p=>Number(p.key.split(':')[0])%128>=96;
function profile(p){
 const q=V.profile(p);
 for(const name of ['postShots','transition','rebound']){
  const t=p.reports[name]?.shots;
  if(!t||!p.a||t.makes>p.k||t.attempts-t.makes>p.a-p.k)continue;
  if(name==='postShots')q.x.postShots=t.attempts;
  else q[name]=t.attempts/p.a;
 }
 return q;
}
function fit(early){
 const train=early.filter(p=>!held(p));
 const model=V.fit(train.map(profile));
 // Retain the original grade knots for direct comparisons.
 model.points=V.fit(train.map(V.profile)).points;
 return model;
}
function predict(p,m){
 const q=profile(p),r=V.forecast(q,m);
 const weight=p.min/(p.min+m.prior);
 const routes=['iso','drive','pick','post'].filter(k=>Object.keys(r.terms)
  .some(name=>name.startsWith(k)&&q.x[name]>0));
 // Exposure shares are uncertainty proxies. Do not infer joint events.
 const risk=Math.max(q.transition||0,q.rebound||0);
 // Protect the larger of the context estimate and observed post shot pace.
 // The latter is only a safeguard against deductions, never added to raw attempts.
 const postPace=p.min?40*(q.x.postShots||0)/p.min:0;
 const unsupported=r.raw===null?0:Math.max(0,r.raw-Math.max(r.context,postPace));
 const discount=weight**2*risk*unsupported;
 // Allow corroborated post workload to inform the estimate even at high minutes.
 // Only use the positive marginal prediction, capped at the context gap.
 const postSupport=r.raw===null?0:weight**2*(q.x.postShots||0)/(p.a||1)*
  Math.max(0,Math.min(r.terms.postShots||0,r.context-r.raw));
 const rate=r.evidence==='population'?m.points.find(([,g])=>g===55)[0]:r.rate-discount+postSupport;
 const g=grade(rate,m);
 assert(Number.isFinite(rate)&&rate>=0&&Number.isInteger(g)&&g>=0&&g<=100);
 return {...r,rate,grade:g,routes,discount,postSupport,transition:q.transition??null,rebound:q.rebound??null};
}
function score(current,m){
 const players=current.map(p=>({key:p.key,name:p.name,minutes:p.min,...predict(p,m)}));
 const sorted=players.slice().sort((a,b)=>a.rate-b.rate);
 for(let i=0,j;i<sorted.length;i=j){
  j=i+1;while(j<sorted.length&&sorted[j].rate===sorted[i].rate)j++;
  for(let k=i;k<j;k++)sorted[k].percentile=Math.round(50*(i+j)/sorted.length);
 }
 return players;
}
function check([early,current],m,old){
 const by=new Map(current.map(p=>[p.key,p]));
 let n=0,min=0,a=0,b=0;
 for(const p of early.filter(held)){
  const t=by.get(p.key),u=profile(p),v=profile(t),d=t.min-p.min;
  if(!p.min||d<=0||u.solo===null||v.solo===null)continue;
  const y=v.solo-u.solo,k=t.reports.solo.shots.makes-p.reports.solo.shots.makes;
  if(k<0||k>y||k>t.k-p.k||y-k>t.a-p.a-t.k+p.k)continue;
  n++;min+=d;
  a+=d*(40*y/d-V.forecast(V.profile(p),old).rate)**2;
  b+=d*(40*y/d-predict(p,m).rate)**2;
 }
 return {n,old:Math.sqrt(a/min),now:Math.sqrt(b/min)};
}
function run(data){
 const [early,current]=data,m=fit(early),old=V.run(data);
 const players=score(current,m),by=new Map(players.map(p=>[p.key,p]));
 assert.equal(by.size,current.length);
 for(const p of old.players)by.get(p.key).previous=p.grade;
 const count=f=>players.filter(f).length;
 const roles={};
 for(const [role,rows] of Object.entries(review.review(data).roles)){
  const a=rows.map(p=>by.get(p.key)),median=f=>a.map(f).sort((x,y)=>x-y)[Math.floor((a.length-1)/2)];
  roles[role]=[a.length,median(p=>p.previous),median(p=>p.grade),a.filter(p=>p.grade>=90).length];
 }
 const postModel={...m, beta:m.beta.map((v,i)=>m.cols[i].key==='postShots'?0:v)};
 const postRows=current.filter(p=>p.reports.postShots?.shots?.attempts&&p.min);
 const postEffect=postRows.map(p=>by.get(p.key).grade-predict(p,postModel).grade);
 const summary={postUp:postEffect.filter(v=>v>0).length,postDown:postEffect.filter(v=>v<0).length,n:players.length,up:count(p=>p.grade>p.previous),down:count(p=>p.grade<p.previous),
  neutral:count(p=>p.evidence==='population'),supported:count(p=>p.postSupport>0),discounted:count(p=>p.discount>0),
  multiple:count(p=>p.routes.length>=2),limitedHigh:count(p=>p.limited&&p.grade>=90),roles,test:check(data,m,old.model)};
 return {players,model:m,summary};
}
module.exports={load,fit,profile,predict,score,run};
if(require.main===module)console.log(run(load(...process.argv.slice(2))).summary);
