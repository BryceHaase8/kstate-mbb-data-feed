'use strict';
const V=require('./security_v01.cjs'),{first,last}=require('./decision_data.cjs');
const {positions}=require('./playmaking_review.cjs');
const sum=(a,f)=>a.reduce((s,r)=>s+f(r),0);
const held=p=>Number(p.key.split(':')[0])%128>=96;
const median=a=>a.slice().sort((x,y)=>x-y)[Math.floor((a.length-1)/2)];
function histories(people,m){
 const rows=people.filter(p=>p.h).map(p=>{
  const t=V.stats(p,'2026-11-21'),y=V.stats(p,first,'2026-11-21');
  const neutral=V.margin({...p,h:[0,0,0,0,0]},t,m);
  return {held:held(p),min:t[0],w:y[0],y:y[0]?40*(V.expected(y,m.b)-y[2])/y[0]:0,
   neutral,delta:V.margin(p,t,m)-neutral};
 }).filter(r=>r.min&&r.w);
 return [rows.filter(r=>!r.held),rows.filter(r=>r.held),rows.filter(r=>r.held&&r.min<100)].map(a=>({
  n:a.length,rmse:[0,.5,1,1.5].map(k=>Math.sqrt(sum(a,r=>r.w*(r.y-r.neutral-k*r.delta)**2)/sum(a,r=>r.w)))}));
}
function actionCheck(people,m){
 const rows=people.filter(held).map(p=>{
  const t=V.stats(p,first),y=V.stats(p,'2026-12-11',last);
  if(!t[0]||!y[0])return null;
  const q=V.score([p],m,first)[0];
  return {w:y[0],y:40*(V.expected(y,m.b)-y[2])/y[0],base:q.base,full:q.value,
   z:V.context(p,first,m).z*t[0]/(t[0]+100)};
 }).filter(Boolean);
 return [0,.5,1].map(k=>[0,5,10].map(b=>Math.sqrt(sum(rows,r=>r.w*(r.y-r.base-k*(r.full-r.base)-b*r.z)**2)/sum(rows,r=>r.w))));
}
function foulAudit(root){
 const ids=require('node:child_process').execFileSync('git',['-C',root,'ls-tree','-r','--name-only',
  'f83b6961d06270bcdd20068c131fa5a612df60ce:data/advanced_2027_pbp/games'],{encoding:'utf8'})
  .trim().split('\n').map(f=>f.split('.')[0]);
 let events=0,hits=0;
 for(const [,rows] of require('./rim_context.cjs').gameEvents(root,ids))for(const r of rows){
  events++;
  if(/offensive\s+foul|charge\b|charging|illegal\s+screen|player.control\s+foul/i.test(r.type_text+' '+r.text))hits++;
 }
 return {events,hits};
}
function review(people,pos){
 const {players,model}=V.run(people);
 const neutral=V.score(people.map(p=>({...p,h:p.h?[0,0,0,0,0]:null})),model);
 const profiles=players.map((p,i)=>{
  const a=people[i],guard=['G','PG','SG'].includes(pos.get(p.key));
  const r=a.reports[last]?.pick;
  const pass=r?sum(Object.entries(r.mix),([label,f])=>label.startsWith('Pass To')?r.n*f:0):null;
  const matched=a.events.filter(e=>e.date<=last);
  return {...p,guard,neutral:neutral[i].grade,passVolume:p.minutes&&pass!==null?40*pass/p.minutes:null,
   matchedGames:matched.length};
 });
 const pool=profiles.filter(p=>p.minutes>=100),guards=pool.filter(p=>p.guard);
 const groups={handlers:guards.filter(p=>p.passVolume>=4),low:guards.filter(p=>p.passVolume!==null&&p.passVolume<1),
  post:pool.filter(p=>p.actions.post?.opportunities>=20),screen:pool.filter(p=>p.actions.screen?.opportunities>=20)};
 const summary={history:histories(people,model),action:actionCheck(people,model),
  shifted:pool.filter(p=>Math.abs(p.grade-p.neutral)>=15).length,
  roles:Object.fromEntries(Object.entries(groups).map(([k,a])=>{
   const matched=a.filter(p=>p.tov===p.attributed&&p.matchedGames);
   return [k,{n:a.length,grade:median(a.map(p=>p.grade)),without:median(a.map(p=>p.without)),
    matched:matched.length,badPass40:40*sum(matched,p=>p.pass)/sum(matched,p=>p.minutes)}];
  }))};
 return {profiles,summary};
}
module.exports={review,histories,actionCheck,foulAudit};
if(require.main===module)console.log(foulAudit(process.argv[2]),JSON.stringify(review(require('./security_data.cjs').load(...process.argv.slice(2)),positions(process.argv[2])).summary));
