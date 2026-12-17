// Private snapshot scoring. Stage one file per skill group, never print players.
'use strict';
const fs=require('node:fs'),v8=require('node:v8'),assert=require('node:assert/strict');
const [dir,group]=process.argv.slice(2);
const baseline=process.env.GRADE_BASE||dir;
const load=(name,newer=false)=>v8.deserialize(fs.readFileSync((newer?dir:baseline)+(newer?'/refresh/':'/')+name+'.bin'));
const expected=JSON.parse(fs.readFileSync(baseline+'/inputs.json'));
const dates=['2026-12-10',process.env.GRADE_DATE||'2026-12-12'];
function save(id,a,b,moderate){
 const asMap=rows=>{
  const m=Object.fromEntries(rows.map(p=>[p.key,p.grade]));
  assert.equal(Object.keys(m).length,rows.length);
  for(const k of Object.keys(m))assert(Number.isInteger(m[k])&&m[k]>=0&&m[k]<=100);
  return m;
 };
 const old=asMap(a),next=asMap(b);
 const keys=Object.keys(expected);
 assert.equal(Object.keys(old).length,keys.length);
 const mismatch=keys.filter(k=>old[k]!==expected[k].grades[id-1]).length;
 console.log(id,'baseline differences',mismatch,'changed',keys.filter(k=>next[k]!==old[k]).length);
 assert.equal(mismatch,0);
 const values=moderate?moderate.map(asMap):[old,next];
 fs.writeFileSync(dir+'/refresh/grade'+id+'.json',JSON.stringify(values),{mode:0o600});
}
if(group==='shots'){
 const panel=require('./synergy_panel.cjs'),pass=require('./synergy_pass.cjs');
 const archive=load('panel'),fit=pass.run(archive),old=load('pass-temp');
 const frozen=panel.freezePanel(old);
 function score(x){
  const out={};
  const prior=process.env.OPPORTUNITY_RESEARCH==='1'?require('./opportunity_shoot.cjs').fit(x.rows,x.roster):null;
  const preview={};
  for(const r of panel.panel(x,frozen).rows){
   const q=pass.score(r,fit.models[r.skill][r.f]);
   if(prior&&r.skill==='shooting'&&!r.date){
    const value=q.value+prior.adjustment(r.k);
    preview[r.k]=panel.rating(r.skill,value,archive.scales);
   }
   (out[r.skill]??=[]).push({key:r.k,grade:panel.rating(r.skill,q.value,archive.scales)});
  }
  if(prior)fs.writeFileSync(dir+'/refresh/'+(x===old?'before':'after')+'.json',JSON.stringify(preview),{mode:0o600});
  return out;
 }
 const a=score(old),fresh=load('pass',true);
 // Retain frozen coefficients. Bring in prior seasons for new roster members.
 for(const k of ['finishing','pressure','mid']){
  Object.assign(frozen.models[k].h,fresh.models[k].h);
 }
 const b=score(fresh);
 for(const [i,s] of ['shooting','threat','finishing','mid','making','pressure'].entries())save(i+1,a[s],b[s]);
}
if(group==='actions'){
 for(const [i,[k,name]] of [['cr2','shot_creation_v02'],['play','playmaking_v01'],['vsel','shot_selection_v02'],
  ['dm2','decision_v03'],['sec','security_v02'],['off2','off_ball_v02']].entries()){
  const mod=require('./'+name+'.cjs'),old=load(k),next=load(k,true);
  const m=mod.fit(i===0?old[0]:old);
  function score(a,j){
   const date=dates[j];
   if(i===0)return mod.score(a[1],m);
   if(i===1)return mod.score(a,m,{through:date,pin:j?require('./interior_v01.cjs').latest.pin:require('./shot_context_data.cjs').snapshots.at(-1).pin});
   if(i===2)return (j?require(require('node:path').resolve(dir,'refresh/modules/shot_selection_v02.cjs')):mod).score(a,m);
   return mod.score(a,m,date);
  }
  save(i+7,score(old,0),score(next,1));
 }
}
if(group==='roles'){
 const U=require('./role_usage_v02.cjs'),C=require('./scale_review.cjs');
 const data=[false,true].map(t=>({screen:load('sr',t),post:load('post',t),minutes:load('off2',t)}));
 const model=U.fit(data[0]),candidate=C.fitCandidate('screen',data[0]);
 const [a,b]=data.map((d,i)=>U.score(d,model,dates[i]));
 save(13,a.screen,b.screen,data.map((d,i)=>C.scoreCandidate(d,candidate,dates[i])));
 save(14,a.post,b.post);
 for(const [id,k,skill,name] of [[15,'pdnew','perimeter','perimeter_v02'],[16,'int','interior','interior_v01']]){
  const mod=require('./'+name+'.cjs'),a=load(k),m=mod.fit(a),c=C.fitCandidate(skill,a);
  const data=[a,process.env.GRADE_DATE?load(k,true):a];
  save(id,...dates.map((d,j)=>mod.score(data[j],m,d)),dates.map((d,j)=>C.scoreCandidate(data[j],c,d)));
 }
}
