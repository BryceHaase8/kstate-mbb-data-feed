// Research only: ESPN-aligned temporal shooting and volume projections. No grades, publication or fitted coefficients committed.
'use strict';
const mean=a=>a.length?a.reduce((s,x)=>s+x,0)/a.length:null;
const clip=(x,a,b)=>Math.max(a,Math.min(b,x));
const num=x=>x==null||String(x).trim()===''||/^NA$/i.test(String(x))?null:Number(x);
const count=x=>Number.isSafeInteger(x)&&x>=0;
function prepare(rows,roster){
 const teams=new Set(Object.keys(roster.teams)), grouped=new Map(),qa={input:rows.length,invalid:0,outsideDI:0,ambiguousSeason:0,retained:0};
 for(const r of rows){
  const y=num(r.season),id=String(r.athlete_id),team=String(r.team_id);
  if(!teams.has(team)){qa.outsideDI++;continue}
  const v={season:y,id,team,name:r.player_name,m:num(r.minutes),a:num(r.three_pa),k:num(r.three_pm),fa:num(r.fta),fk:num(r.ftm),fga:num(r.fga)};
  if(!/^\d+$/.test(id)||!Number.isInteger(y)||y<2023||y>2027||!Number.isFinite(v.m)||v.m<0||![v.a,v.k,v.fa,v.fk,v.fga].every(count)||v.k>v.a||v.fk>v.fa||v.a>v.fga){qa.invalid++;continue}
  const key=id+':'+y;if(!grouped.has(key))grouped.set(key,[]);grouped.get(key).push(v)
 }
 const by=new Map();for(const ls of grouped.values()){if(ls.length!==1){qa.ambiguousSeason+=ls.length;continue}const v=ls[0];if(!by.has(v.id))by.set(v.id,[]);by.get(v.id).push(v);qa.retained++}
 for(const ls of by.values())ls.sort((a,b)=>a.season-b.season);
 return {by,qa};
}
function evidence(ls,year,decay){
 const s={m:0,a:0,k:0,fa:0,fk:0,fga:0};let last=null;
 for(const v of ls){if(v.season>year||v.m<=0)continue;last=v;const w=decay**(year-v.season);for(const k of Object.keys(s))s[k]+=w*v[k]}
 return {...s,last};
}
function pairs(by){
 const out=[];for(const ls of by.values())for(const t of ls){if(t.season>2026||t.m<100)continue;const prev=ls.find(x=>x.season===t.season-1);if(!prev||prev.m<100)continue;out.push({ls,year:t.season-1,t,prev,transfer:prev.team!==t.team})}return out;
}
function predict(e,p){
 const ft=(e.fk+p.ftK*p.ftMu)/(e.fa+p.ftK);
 const prior=clip(p.mu+p.slope*(ft-p.ftMu),.10,.65);
 return (e.k+p.k*prior)/(e.a+p.k);
}
function volume(e,p){return (40*e.a+p.rate*p.minutes)/(e.m+p.minutes)}
function mae(rows,fn,target){return mean(rows.map(r=>Math.abs(fn(r)-target(r))))}
function train(by){
 const all=pairs(by),tr=all.filter(r=>r.t.season===2024),va=all.filter(r=>r.t.season===2025),te=all.filter(r=>r.t.season===2026);
 if(!tr.length||!va.length||!te.length)throw Error('Missing temporal cohort');
 const shoot=arr=>arr.filter(r=>r.t.a>0),target=r=>r.t.k/r.t.a,rateTarget=r=>40*r.t.a/r.t.m;
 const mu=tr.reduce((s,r)=>s+r.t.k,0)/tr.reduce((s,r)=>s+r.t.a,0);
 const ftMu=tr.reduce((s,r)=>s+r.prev.fk,0)/tr.reduce((s,r)=>s+r.prev.fa,0);
 const rate=40*tr.reduce((s,r)=>s+r.t.a,0)/tr.reduce((s,r)=>s+r.t.m,0);
 let best=null,bestV=null;
 for(const decay of [.5,.75,1]){
  const val=va.map(r=>({...r,e:evidence(r.ls,r.year,decay)}));
  for(const k of [25,50,100,200,400])for(const ftK of [20,50,100])for(const slope of [0,.15,.3,.45]){
   const p={mu,ftMu,k,ftK,slope,decay},loss=mae(shoot(val),r=>predict(r.e,p),target);
   if(!best||loss<best.loss)best={...p,loss}
  }
  for(const minutes of [0,50,100,200,400,800]){
   const p={rate,minutes,decay},loss=mae(val,r=>volume(r.e,p),rateTarget);
   if(!bestV||loss<bestV.loss)bestV={...p,loss}
  }
 }
 const evalGroup=(label,arr)=>{const s=shoot(arr);const f=r=>predict(evidence(r.ls,r.year,best.decay),best),g=r=>volume(evidence(r.ls,r.year,bestV.decay),bestV);
  return {label,shootN:s.length,volumeN:arr.length,shoot:{raw:mae(s,r=>r.prev.a?r.prev.k/r.prev.a:mu,target)*100,pooled:mae(s,()=>mu,target)*100,model:mae(s,f,target)*100},volume:{raw:mae(arr,r=>40*r.prev.a/r.prev.m,rateTarget),pooled:mae(arr,()=>rate,rateTarget),model:mae(arr,g,rateTarget)}}};
 return {shoot:best,threat:bestV,counts:{train:tr.length,validation:va.length,holdout:te.length},evaluation:[evalGroup('all',te),evalGroup('transfer',te.filter(r=>r.transfer)),evalGroup('same_team',te.filter(r=>!r.transfer)),evalGroup('prior_0_49',te.filter(r=>r.prev.a<50)),evalGroup('prior_50_plus',te.filter(r=>r.prev.a>=50))]};
}
function projections(by,roster,model){
 const out=[];
 for(const p of roster.players){const id=String(p[0]),team=String(p[2]),ls=by.get(id)||[],cur=ls.find(r=>r.season===2027&&r.team===team),filtered=ls.filter(r=>r.season<2027||r.team===team);
  const e=evidence(filtered,2027,model.shoot.decay),v=evidence(filtered,2027,model.threat.decay);
  const shoot=e.a+e.fa>0?predict(e,model.shoot):null,threat=v.m>0?volume(v,model.threat):null;
  out.push({id,team,name:p[1],current:cur?{minutes:cur.m,threeM:cur.k,threeA:cur.a,ftM:cur.fk,ftA:cur.fa,rate:cur.m>0?40*cur.a/cur.m:null}:null,shoot,threat,effectiveThreeAttempts:e.a,effectiveFTAttempts:e.fa,effectiveMinutes:v.m,historySeasons:filtered.filter(r=>r.season<2027&&r.m>0).length,scope:'experimental next-observation projection; no grade'});
 }
 return out;
}
function run(rows,roster){const {by,qa}=prepare(rows,roster),model=train(by),players=projections(by,roster,model);return {qa,model,players};}
module.exports={prepare,evidence,pairs,predict,volume,train,projections,run};
if(require.main===module){const fs=require('node:fs'),{parseCSV}=require('./extract.cjs');const [csv,roster]=process.argv.slice(2);if(!csv||!roster)throw Error('Usage: node espn_shooting_research.cjs STATS.csv ROSTER.json');console.log(JSON.stringify(run(parseCSV(fs.readFileSync(csv,'utf8')),JSON.parse(fs.readFileSync(roster,'utf8')))));}
