'use strict';
const assert=require('node:assert/strict');
const {readGit}=require('./national_run.cjs'),audit=require('./synergy_audit.cjs');
const aliases=require('./team_aliases.cjs'),{extractReport}=require('./synergy_extract.cjs');
const espn='f83b6961d06270bcdd20068c131fa5a612df60ce';
const dates=[
 ['c0efe5f9223b52dedc66060a86fdbd369d82bba5','2026-12-09'],
 ['e4d71d726cb5a88cef166ea96064e8c9bde6547c','2026-12-10']
];
const paths={solo:'Shot Creation/Unassisted',pull:'Shot Creation/Off the Dribble',
 iso:'Play Types/Isolation',drive:'Drives/All Drives',pick:'Ball Screen Handler/All PnR',post:'Post Ups/Post 12 or Less'};
function load(root,syn,extra={}){
 const logs=[],ep=file=>JSON.parse(readGit(root,espn,file).text);
 const roster=ep('data/roster_2027_advanced.json');
 const idx=aliases.aliasIndex(roster,2027,audit.indexRoster,aliases.aliases,audit.norm);
 const pbp=require('./pbp_extract.cjs');
 const dir='public/portal_game_logs_2027/',manifest=ep(dir+'manifest.json');
 assert.equal(manifest.season,2027);assert.ok(manifest.modulo>0);
 for(let i=0;i<manifest.modulo;i++){
  const s=ep(dir+'games_'+String(i).padStart(3,'0')+'.json');
  pbp.validShard(s,manifest,i);
  assert.deepEqual(s.fields.slice(17,19),['fgm','fga']);
  for(const [id,rs] of Object.entries(s.players))for(const r of rs)logs.push({id,r});
 }
 return dates.map(([pin,through])=>{
  const rows=new Map(),teams=new Map(),seen=new Set();
  for(const [id,name,t] of roster.players){
   const p={key:id+':'+t,name,team:roster.teams[t],min:0,a:0,k:0,reports:{}};
   rows.set(p.key,p);teams.set(id+':'+roster.teams[t],p);
  }
  for(const {id,r} of logs){
   const p=teams.get(id+':'+r[3]);
   if(!p||r[2]>through)continue;
   const game=p.key+':'+r[1];assert(!seen.has(game));seen.add(game);
   p.min+=r[9];p.k+=r[17];p.a+=r[18];
  }
  for(const [label,path] of Object.entries({...extra,...paths})){
   const file='Player Offense/'+path+'.csv';
   for(const r of extractReport(readGit(syn,pin,file).text,file,idx,2027,audit).rows){
    const p=rows.get(r.athlete_id+':'+r.team_id);
    const rates={};
    for(const [key,v] of Object.entries(r.rates))if(key.endsWith(' Freq')||key==='TO%')rates[key]=v.value;
    p.reports[label]={n:r.opportunity.count,shots:r.shooting.all,rates};
   }
  }
  assert.equal(rows.size,roster.players.length);
  return [...rows.values()];
 });
}
module.exports={load};
