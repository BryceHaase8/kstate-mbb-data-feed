'use strict';
const assert=require('node:assert/strict');
const V=require('./shot_creation_v01.cjs'),{grade}=require('./shooting_grades_v02.cjs');
const extra={postShots:'Play Types/Post-Up',catch:'Drives/Drive Starts Catch',transition:'Play Types/Transition',
 rebound:'Play Types/Offensive Rebounds',tight:'3PT Contest/0+ Feet',spot:'Play Types/Spot Up'};
const quant=(x,q)=>x.slice().sort((a,b)=>a-b)[Math.floor((x.length-1)*q)];
function review(data){
 const {players,model}=V.run(data);
 const rows=data[1].map((p,i)=>{
  const r=players[i],q=V.profile(p);
  assert.equal(r.key,p.key);
  const metrics={},floor={};
  for(const name of ['postShots','iso','pick','post','catch','pull','transition','rebound','tight','spot']){
   const t=p.reports[name];
   if(!t||!p.min)continue;
   if(['pick','post','catch'].includes(name)){metrics[name]=40*t.n/p.min;continue;}
   const s=t.shots;
   if(!s||s.makes>p.k||s.attempts-s.makes>p.a-p.k||!s.attempts)continue;
   metrics[name]=['transition','rebound','spot'].includes(name)?s.attempts/p.a:
    40*(name==='iso'?t.n:s.attempts)/p.min;
   if(['transition','rebound'].includes(name)&&r.evidence==='direct'){
    // Maximum possible overlap by outcome, one report at a time.
    const u=p.reports.solo.shots;
    const overlap=Math.min(s.makes,u.makes)+Math.min(s.attempts-s.makes,u.attempts-u.makes);
    floor[name]=grade(V.forecast({...q,solo:q.solo-overlap},model).rate,model);
    assert(floor[name]<=r.grade);
   }
  }
  return {...r,team:p.team,metrics,floor,fga:40*p.a/p.min};
 });
 const pool=rows.filter(r=>!r.limited);
 const top=(a,k)=>{const b=a.filter(p=>p.metrics[k]>0),cut=quant(b.map(p=>p.metrics[k]),.9);
  return b.filter(p=>p.metrics[k]>=cut);};
 const low=(a,k)=>a.filter(p=>p.metrics[k]>0&&p.metrics[k]<=quant(pool.map(p=>p.metrics[k]).filter(Boolean),.5));
 const roles={};
 // Use the separate Post-Up play-type report for actual shot workload.
 for(const k of ['postShots','iso','pick','post','transition','rebound'])roles[k]=top(pool,k);
 roles.secondary=low(top(pool,'catch'),'pick');
 roles.limited=top(pool.filter(p=>p.fga<=quant(pool.map(p=>p.fga),.5)),'tight');
 roles.spot=low(top(pool,'spot'),'pull');
 const summary={};
 for(const [k,a] of Object.entries({pool,...roles})){
  assert(a.length);
  const g=a.map(p=>p.grade);
  summary[k]=[a.length,...[.25,.5,.75].map(q=>quant(g,q)),a.filter(p=>p.grade>=90).length];
  if(['transition','rebound'].includes(k))summary[k].push(a.filter(p=>p.grade>=90&&p.floor[k]<90).length);
 }
 return {summary,roles};
}
module.exports={review,extra};
if(require.main===module)console.log(review(require('./shot_creation_data.cjs').load(...process.argv.slice(2),extra)).summary);
