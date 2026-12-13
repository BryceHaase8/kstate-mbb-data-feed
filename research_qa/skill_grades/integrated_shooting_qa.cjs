// Aggregate-only paired DI diagnostics. Local Git roots, no player exports.
'use strict';
const assert=require('node:assert/strict');
const v4=require('./shooting_grades_v04.cjs'),{REPORTS}=v4;
const [root,synergyRoot]=process.argv.slice(2);
const espnPin='f83b6961d06270bcdd20068c131fa5a612df60ce';
const synergyPin='e4d71d726cb5a88cef166ea96064e8c9bde6547c';
 const base=require('./espn_shooting_research.cjs'),v01=require('./shooting_grades_v01.cjs'),v02=require('./shooting_grades_v02.cjs'),e=require('./extract.cjs'),p=require('./pbp_extract.cjs'),s=require('./synergy_extract.cjs'),a=require('./synergy_audit.cjs'),c=require('./team_aliases.cjs'),{readGit}=require('./national_run.cjs');
 const ep=f=>readGit(root,espnPin,f).text,sy=f=>readGit(synergyRoot,synergyPin,f).text;
 const roster=JSON.parse(ep('data/roster_2027_advanced.json')),rows=e.parseCSV(ep('data/current_player_season_stats.csv')),m=JSON.parse(ep('public/portal_shots_2027/manifest.json'));
 p.validateManifest(m,2027);const pbp=[],syn=[],idx=c.aliasIndex(roster,2027,a.indexRoster,c.aliases,a.norm);
 for(let i=0;i<m.modulo;i++){const shot=JSON.parse(ep('public/portal_shots_2027/shots_'+String(i).padStart(3,'0')+'.json')),empty={schemaVersion:1,season:2027,shard:i,modulo:m.modulo,players:{}};pbp.push(...p.extractPBP(shot,empty,empty,{shots:m,onoff:m,positions:m},roster,i).rows);}
 for(const r of REPORTS)syn.push(...s.extractReport(sy(r),r,idx,2027,a).rows);
const baseline=v01.gradeRun(rows,roster,base);
const run=(shots,reports)=>v4.run(rows,roster,shots,reports,base,{gradeRun:()=>baseline},v02);
const full=run(pbp,syn), P=full.players;
const only=run([],syn), creation=run([],syn.filter(x=>v02.REPORTS.includes(x.report))),
      contest=run([],syn.filter(x=>!v02.REPORTS.includes(x.report)));
const count=fn=>P.filter(fn).length;
const qa={espnPin,synergyPin,rows:rows.length,shards:m.modulo,pbp:pbp.length,syn:syn.length,
 profiles:P.length,applied:full.summary.applied,pbpUsed:count(x=>x.contextApplied),
 both:count(x=>x.contextApplied&&x.synergyApplied),status:{},zones:{},clipped:0};
const id=x=>x.id+':'+x.teamId;
assert.equal(new Set(P.map(id)).size,P.length);
const shots=new Map(pbp.map(r=>[r.athlete_id+':'+r.team_id,r.shots]));
for(const [i,x] of P.entries()){
 for(const y of [only,creation,contest])assert.equal(id(x),id(y.players[i]));
 qa.status[x.contextStatus]=(qa.status[x.contextStatus]||0)+1;
 const ds=[creation,contest].map(y=>y.players[i].ensembleDeltaMakes).filter(Number.isFinite);
 assert.equal(x.synergyApplied,ds.length>0);
 if(x.contextApplied){
  assert.equal(x.contextStatus,'equal_counts');
  ds.push(x.contextDeltaMakes);
  for(const z of ['Corner 3','Above Break 3','Deep 3']){
   const n=shots.get(id(x)).zones[z].attempts;
   const zone=qa.zones[z]??={players:0,attempts:0};
   zone.players+=Number(n>0);zone.attempts+=n;
  }
 }
 if(x.synergyApplied){
  assert.ok(Math.abs(ds.reduce((s,d)=>s+d,0)/ds.length-x.ensembleDeltaMakes)<1e-10);
  const k=x.current3PM+x.ensembleDeltaMakes;
  qa.clipped+=Number(k<0||k>x.current3PA);
 }
}
function compare(a,b){
 const d=a.map((v,i)=>{assert.equal(v===null,b[i]===null);return v===null?null:v-b[i]}).filter(Number.isFinite);
 const mean=f=>+(d.reduce((s,x)=>s+f(x),0)/d.length).toFixed(5);
 return [d.filter(x=>x>0).length,d.filter(x=>x<0).length,mean(x=>x),mean(Math.abs),Math.max(...d.map(Math.abs))];
}
for(const f of ['shoot','threat']){
 const g=f+'Grade',scale=v02.tailScale(baseline.scale[f],f==='shoot'?1:Infinity);
 const grades=P.map(x=>x[g+'V04']),prev=P.map(x=>x[g+'V02']);
 const espn=P.map(x=>x[f+'TailOnly']),sy=only.players.map(x=>x[g+'V04']);
 for(const x of P){
  assert.equal(x[g+'V04'],v02.grade(x[f+'V04'],scale));
  if(!x.synergyApplied)assert.equal(x[f+'V04'],x[f+'V02']);
  if(!x.contextApplied)assert.equal(x[g+'V02'],x[f+'TailOnly']);
 }
 function dist(arr){
  const a=arr.filter(Number.isFinite).sort((a,b)=>a-b);
  assert.ok(a.every(x=>Number.isInteger(x)&&x>=0&&x<=100));
  return [a.length,...[0,.1,.25,.5,.75,.9,1].map(q=>a[Math.floor(q*(a.length-1))]),a.filter(x=>x===100).length];
 }
 qa[f]={ref:scale.n,v02:dist(prev),v04:dist(grades),adjusted:count(x=>x.synergyApplied&&x[g+'V04']!==null),
 synergy:compare(grades,prev),location:compare(grades,sy),both:compare(grades,espn),
 locationOnly:compare(prev,espn),synergyOnly:compare(sy,espn),
 creationOnly:compare(creation.players.map(x=>x[g+'V04']),espn),
 contestOnly:compare(contest.players.map(x=>x[g+'V04']),espn)};
}
qa.raw=full.summary.signedCorrections;
qa.withAttempts=count(x=>x.current3PA>0);
qa.noLocationPositive=count(x=>x.current3PA>0&&x.contextStatus==='unavailable');
qa.overlapOpposite=count((x,i)=>x.contextApplied&&x.synergyApplied&&x.contextDeltaMakes*only.players[i].ensembleDeltaMakes<0);
qa.noContext=count(x=>!x.contextApplied&&!x.synergyApplied);
for(const x of P){
 if(x.contextStatus!=='equal_counts')assert.equal(x.contextApplied,false);
 if(x.shootV04!==null&&x.threatV04!==null)assert.equal(x.threatV04,x.shootV04*x.rate);
}
assert.deepEqual(qa.shoot.synergyOnly.slice(0,2),[189,322]);
assert.deepEqual(qa.threat.synergyOnly.slice(0,2),[24,41]);
// Distributions: n,min,p10,p25,p50,p75,p90,max,100s.
// Changes: up,down,mean signed,mean absolute,max absolute (graded pairs).
console.log(JSON.stringify(qa,null,2));
