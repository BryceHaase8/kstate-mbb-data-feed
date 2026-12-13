'use strict';
const assert=require('node:assert/strict');
const V=require('./off_ball_v01.cjs');
const load=(root,syn)=>V.load(root,syn,true);
// Reuse the v0.1 estimator with one unit per assisted field goal.
function baskets(people){
 return people.map(p=>({...p,logs:p.logs.map(g=>{
  assert(Number.isInteger(g.assistedMakes)&&g.assistedMakes>=0&&g.assistedMakes<=g.made);
  return {...g,assisted:g.assistedMakes};
 })}));
}
const fit=people=>({...V.fit(baskets(people),false,true),target:'assistedMakesPer40'});
function score(people,model,date){
 assert.equal(model.target,'assistedMakesPer40');
 return V.score(baskets(people),model,date).map(({t:{points,...t},value,...p})=>
  ({...p,t:{...t,assistedMakes:points},expectedAssistedMakesPer40:value}));
}
function review(people,panel){
 const h=baskets(people),old=V.run(people),now=V.run(h,true);
 const date='2026-12-09',held=p=>Number(p.key.split(':')[0])%128>=96;
 const total=a=>a.reduce((s,p)=>s+(held(p)?0:V.stats(p,date).points),0);
 const ratio=total(people)/total(h);
 const before=V.score(people,old.model,date),after=V.score(h,now.model,date);
 let w=0;
 const errors=[0,0,0,0];
 people.forEach((p,i)=>{
  if(!held(p)||!before[i].t.matched)return;
  const next=a=>V.stats(a[i],'2026-12-11','2026-12-10');
  const {matched:m,points}=next(people);
  if(!m)return;
  w+=m;
  const y=40*next(h).points/m,z=40*points/m;
  const a=before[i].value,b=after[i].value;
  [a/ratio-y,b-y,a-z,b*ratio-z].forEach((d,j)=>errors[j]+=m*d*d);
 });
 const rows=now.players.filter(p=>!p.limited);
 const styles={};
 for(const k of ['movement','stationary','tie']){
  const grades=rows.filter(({actions:{movement:m,stationary:s}})=>
   m?.n>=10&&s?.n>=10&&(m.n>s.n?'movement':m.n<s.n?'stationary':'tie')===k)
   .map(p=>p.grade).sort((a,b)=>a-b);
  styles[k]=[grades.length,grades[Math.floor((grades.length-1)/2)]];
 }
 const overlap={};
 if(panel)for(const k of ['shooting','threat','finishing']){
  const pool=rows.filter(p=>panel[p.key][k].exposure>0);
  const avg=f=>pool.reduce((s,p)=>s+f(p),0)/pool.length;
  overlap[k]=[pool.length,...[old,now].map(r=>{
   const grades=new Map(r.players.map(p=>[p.key,p.grade]));
   const x=p=>grades.get(p.key),y=p=>panel[p.key][k].grade,u=avg(x),v=avg(y);
   return avg(p=>(x(p)-u)*(y(p)-v))/Math.sqrt(avg(p=>(x(p)-u)**2)*avg(p=>(y(p)-v)**2));
  })];
 }
 return {...now.summary,styles,overlap,commonRMSE:errors.map(e=>Math.sqrt(e/w)),
  active:now.model.keys.filter(k=>now.model.beta[k]>0)};
}
module.exports={load,fit,score,review};
if(require.main===module){
 const [root,syn,flag]=process.argv.slice(2);
 const panel=flag==='--overlap'?require('./synergy_pass.cjs').run(
  require('./synergy_panel.cjs').panel(require('./synergy_pass_data.cjs').load(root,syn))).players:null;
 console.log(review(load(root,syn),panel));
}
