'use strict';
const assert=require('node:assert/strict');
const {readGit}=require('./national_run.cjs'),audit=require('./synergy_audit.cjs');
const aliases=require('./team_aliases.cjs'),pbp=require('./pbp_extract.cjs');
const {snapshots}=require('./shot_context_data.cjs');
const paths={cut:'Play Types/Cut',screen:'Play Types/Off Screen',handoff:'Play Types/Hand Off',
 spot:'Play Types/Spot Up',movement:'Shot Creation/Off of Movement'};
function load(root,syn,review=false){
 const ep=file=>JSON.parse(readGit(root,'f83b6961d06270bcdd20068c131fa5a612df60ce',file).text);
 const roster=ep('data/roster_2027_advanced.json');
 const idx=aliases.aliasIndex(roster,2027,audit.indexRoster,aliases.aliases,audit.norm);
 const people=new Map(),teams=new Map(),games=new Map();
 for(const [id,name,t] of roster.players){
  const p={key:id+':'+t,name,team:roster.teams[t],logs:[],reports:{}};
  people.set(p.key,p);teams.set(id+':'+p.team,p);
 }
 assert.equal(people.size,roster.players.length);
 for(const [kind,prefix] of [['game_logs','games'],['shots','shots']]){
  const path='public/portal_'+kind+'_2027/',m=ep(path+'manifest.json');
  assert.equal(m.season,2027);assert(m.modulo>0);
  for(let i=0;i<m.modulo;i++){
   const s=ep(path+prefix+'_'+String(i).padStart(3,'0')+'.json');
   pbp.validShard(s,m,i);
   if(kind==='game_logs')assert.deepEqual([9,10,17,18].map(j=>s.fields[j]),['minutes','pts','fgm','fga']);
   for(const [id,list] of Object.entries(s.players))for(const r of list){
    if(kind==='game_logs'){
     const p=teams.get(id+':'+r[3]);if(!p||!r[9])continue;
     const g={date:r[2],min:r[9],pts:r[10],k:r[17],a:r[18],made:0,attempts:0,assisted:0,assistedMakes:0};
     assert([g.min,g.pts,g.k,g.a].every(n=>Number.isFinite(n)&&n>=0));
     const key=p.key+':'+r[1];assert(!games.has(key));games.set(key,g);p.logs.push(g);
    }else{
     const g=games.get(id+':'+r[1]+':'+r[0]);if(!g)continue;
     g.attempts++;g.made+=r[4];
     if(r[4]&&r[7]&&String(r[7])!==id&&games.has(r[7]+':'+r[1]+':'+r[0])){g.assisted+=r[3];g.assistedMakes++;}
    }
   }
  }
 }
 const reports=review?{...paths,stationary:"Shot Creation/Stationary"}:paths;
 for(const v of snapshots)for(const [role,name] of Object.entries(reports)){
  if(v.partial&&name.startsWith("Shot Creation"))continue;
  const file='Player Offense/'+name+'.csv';
  const {rows}=require('./synergy_extract.cjs').extractReport(readGit(syn,v.pin,file).text,file,idx,2027,audit);
  for(const r of rows){
   const p=people.get(r.athlete_id+':'+r.team_id),out=p.reports[v.through]??={};
   const n=r.opportunity.count,rate=r.rates[name.startsWith("Shot Creation")?'PPS':'PPP']?.value;
   if(!Number.isFinite(rate))continue;
   out[role]={n,rate,shots:r.shooting.all};
  }
 }
 return [...people.values()];
}
module.exports={load,snapshots,roles:Object.keys(paths)};
