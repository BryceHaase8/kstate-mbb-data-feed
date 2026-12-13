'use strict';
const assert=require('node:assert/strict');
const V=require('./playmaking_v01.cjs'),trial=require('./playmaking_shrinkage_trial.cjs');
const {readGit}=require('./national_run.cjs'),{snapshots}=require('./shot_context_data.cjs');
function positions(root){
 const pos=new Map();
 const csv=readGit(root,'f83b6961d06270bcdd20068c131fa5a612df60ce','data/current_player_season_stats.csv').text;
 for(const r of require('./extract.cjs').parseCSV(csv))if(+r.season===2027)pos.set(r.athlete_id+':'+r.team_id,r.position);
 return pos;
}
const quant=(a,q)=>a.slice().sort((x,y)=>x-y)[Math.floor((a.length-1)*q)];
function review(people,pos){
 const {model,players}=V.run(people);
 const off=V.score(people,{...model,beta:[0,...model.beta.slice(1)]});
 // Stress test only. Flip one recorded assist to a miss, holding route
 // intensities and minutes fixed. Remove its linked destination if known.
 const minus=V.score(people.map(p=>{
  const eligible=p.logs.filter(g=>g.date<=snapshots.at(-1).through&&g.ast>0)
   .sort((a,b)=>b.date.localeCompare(a.date));
  const g=eligible[0];if(!g)return p;
  const t={...g,ast:g.ast-1};
  if(g.linked===g.ast){
   t.linked--;if(t.rim)t.rim--;else if(t.three)t.three--;
  }else t.linked=-1;
  return {...p,logs:p.logs.map(x=>x===g?t:x)};
 }),model);
 const rows=players.map((r,i)=>{
  assert(r.key===off[i].key&&r.key===minus[i].key);
  const x={...r,pos:pos.get(r.key),history:!!people[i].h,without:off[i].grade,minus:minus[i].grade,
   sensitive:r.recheck&&minus[i].grade<90};
  // Average the destination intensities within each complete route family.
  for(const k of ['pick','drive','post']){
   const values=Object.entries(r.signals).filter(([s])=>s.startsWith(k+'/')).map(([,v])=>v);
   if(values.length===(k==='pick'?4:2))x[k]=values.reduce((s,v)=>s+v,0)/values.length;
  }
  return x;
 });
 const pool=rows.filter(r=>r.evidence==='current');
 const top=(a,k)=>{const b=a.filter(p=>p[k]>0),cut=quant(b.map(p=>p[k]),.9);return b.filter(p=>p[k]>=cut);};
 const pickMedian=quant(pool.map(p=>p.pick).filter(Number.isFinite),.5);
 const big=pool.filter(p=>['C','PF','F'].includes(p.pos));
 const groups={pool,handler:top(pool,'pick'),secondary:top(pool.filter(p=>p.pick<=pickMedian),'drive'),
  post:top(big,'post'),sparse:rows.filter(p=>p.recheck)};
 const summary={};
 for(const [k,a] of Object.entries(groups)){
  assert(a.length);
  summary[k]=[a.length,quant(a.map(p=>p.grade),.5),a.filter(p=>p.grade>=90).length,
   a.filter(p=>p.grade>p.without).length,a.filter(p=>p.grade<p.without).length,
   a.filter(p=>p.grade>=90&&p.minus<90).length];
 }
 // Same held-player diagnostic as v0.1, varying only passing weight.
 const view=snapshots[2];
 const sensitivity=[0,1,2,4].map(factor=>{
  const forecast=V.score(people,{...model,beta:[factor*model.beta[0],...model.beta.slice(1)]},view);
  let minutes=0,error=0;
  people.forEach((p,i)=>{
   if(Number(p.key.split(':')[0])%128<96)return;
   for(const g of p.logs)if(g.date===view.test){
    minutes+=g.min;error+=g.min*(40*g.ast/g.min-forecast[i].rate)**2;
   }
  });
  return Math.sqrt(error/minutes);
 });
 const delta=rows.map(p=>Math.abs(p.grade-p.without));
 return {rows,groups,summary:{sensitivity,groups:summary,synergyMoved:delta.filter(Boolean).length,max:Math.max(...delta),
  sparseHistory:groups.sparse.filter(p=>p.history).length,trial:trial.run(people).checks}};
}
module.exports={positions,review};
if(require.main===module)console.log(review(require('./playmaking_data.cjs').load(...process.argv.slice(2)),positions(process.argv[2])).summary);
