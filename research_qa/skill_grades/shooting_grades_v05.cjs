// DI research. Same fitted model and historical reference as v0.4.
// Supply complete estimates before context correction so small samples use it too.
'use strict';
const assert=require('node:assert/strict');
const base=require('./espn_shooting_research.cjs');
const v01=require('./shooting_grades_v01.cjs');
const v02=require('./shooting_grades_v02.cjs');
const v04=require('./shooting_grades_v04.cjs');

function complete(p,model){
 const rate=p.rate??model.threat.rate;
 const shootingEvidence=p.effective3PA>0?'observed_threes':
   p.effectiveFTA>0&&model.shoot.slope!==0?'free_throw_only':'population_only';
 const volumeEvidence=p.currentMinutes>0?'current_minutes':
   p.priorMinutes>0?'history_only':'population_only';
 return {...p,rate,shoot:p.ability,threat:p.ability*rate,shootingEvidence,volumeEvidence,
   shootConfidence:p.shoot===null?'very_low':p.shootConfidence,
   threatConfidence:p.threat===null?'very_low':p.threatConfidence};
}

function run(rows,roster,pbp,syn){
 const prior=v01.gradeRun(rows,roster,base);
 const evaluate=b=>v04.run(rows,roster,pbp,syn,base,{gradeRun:()=>b},v02).players;
 const old=evaluate(prior);
 const all=evaluate({...prior,players:prior.players.map(p=>complete(p,prior.model))});
 assert.equal(all.length,roster.players.length);
 assert.equal(new Set(all.map(p=>p.id+':'+p.teamId)).size,all.length);
 const players=all.map((p,i)=>{
   const prev=old[i];
   assert.deepEqual([p.id,p.teamId],[prev.id,prev.teamId]);
   assert.equal(p.threatV04,p.shootV04*p.rate);
   for(const f of ['shoot','threat']){
     const g=f+'GradeV04';
     assert.ok(Number.isInteger(p[g])&&p[g]>=0&&p[g]<=100);
     if(prev[g]!==null)assert.equal(p[g],prev[g]);
   }
   return {id:p.id,teamId:p.teamId,name:p.name,team:p.team,
     shootGrade:p.shootGradeV04,threatGrade:p.threatGradeV04,
     shootingProbability:p.shootV04,attemptsPer40:p.rate,makesPer40:p.threatV04,
     shootingEvidence:p.shootingEvidence,volumeEvidence:p.volumeEvidence,
     abilityConfidence:p.shootConfidence,volumeConfidence:p.threatConfidence,
     currentMinutes:p.currentMinutes,current3PA:p.currentMinutes>0?p.current3PA:null,
     effective3PA:p.effective3PA,effectiveFTA:p.effectiveFTA,
     locationUsed:p.contextApplied,synergyUsed:p.synergyApplied};
 });
 const count=fn=>players.filter(fn).length;
 const summary={profiles:players.length,zeroCurrentWithMinutes:count(p=>p.current3PA===0),
   noCurrentMinutes:count(p=>p.current3PA===null),zeroEffective:count(p=>!p.effective3PA),
   bothPopulation:count(p=>p.volumeEvidence==='population_only'&&p.shootingEvidence==='population_only')};
 for(const f of ['shootingEvidence','volumeEvidence','abilityConfidence','volumeConfidence']){
   summary[f]={};
   for(const p of players)summary[f][p[f]]=(summary[f][p[f]]||0)+1;
 }
 for(const f of ['shoot','threat']){
   const grades=players.map(p=>p[f+'Grade']).sort((a,b)=>a-b);
   summary[f]={added:old.filter(p=>p[f+'GradeV04']===null).length,
     quantiles:[0,.1,.25,.5,.75,.9,1].map(q=>grades[Math.floor(q*(grades.length-1))])};
 }
 return {players,summary};
}
module.exports={run,complete};
if(require.main===module){
 const [root,synergyRoot]=process.argv.slice(2);
 const {REPORTS}=v04;
const espnPin='f83b6961d06270bcdd20068c131fa5a612df60ce';
const synergyPin='e4d71d726cb5a88cef166ea96064e8c9bde6547c';
 const e=require('./extract.cjs'),p=require('./pbp_extract.cjs'),s=require('./synergy_extract.cjs'),a=require('./synergy_audit.cjs'),c=require('./team_aliases.cjs'),{readGit}=require('./national_run.cjs');
 const ep=f=>readGit(root,espnPin,f).text,sy=f=>readGit(synergyRoot,synergyPin,f).text;
 const roster=JSON.parse(ep('data/roster_2027_advanced.json')),rows=e.parseCSV(ep('data/current_player_season_stats.csv')),m=JSON.parse(ep('public/portal_shots_2027/manifest.json'));
 p.validateManifest(m,2027);const pbp=[],syn=[],idx=c.aliasIndex(roster,2027,a.indexRoster,c.aliases,a.norm);
 for(let i=0;i<m.modulo;i++){const shot=JSON.parse(ep('public/portal_shots_2027/shots_'+String(i).padStart(3,'0')+'.json')),empty={schemaVersion:1,season:2027,shard:i,modulo:m.modulo,players:{}};pbp.push(...p.extractPBP(shot,empty,empty,{shots:m,onoff:m,positions:m},roster,i).rows);}
 for(const r of REPORTS)syn.push(...s.extractReport(sy(r),r,idx,2027,a).rows);
 console.log(JSON.stringify(run(rows,roster,pbp,syn).summary,null,2));
}
