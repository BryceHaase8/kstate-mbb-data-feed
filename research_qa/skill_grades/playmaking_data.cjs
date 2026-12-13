'use strict';
const assert=require('node:assert/strict');
const {readGit}=require('./national_run.cjs'),audit=require('./synergy_audit.cjs');
const aliases=require('./team_aliases.cjs'),pbp=require('./pbp_extract.cjs');
const {snapshots}=require('./shot_context_data.cjs');
const paths={drive:'Drives/All Drives',pick:'Ball Screen Handler/All PnR',post:'Post Ups/All Posts'};
function load(root,syn){
 const ep=file=>readGit(root,'f83b6961d06270bcdd20068c131fa5a612df60ce',file).text;
 const roster=JSON.parse(ep('data/roster_2027_advanced.json'));
 const idx=aliases.aliasIndex(roster,2027,audit.indexRoster,aliases.aliases,audit.norm);
 const people=new Map(),teams=new Map(),games=new Map(),history=new Map();
 for(const r of require('./extract.cjs').parseCSV(ep('data/current_player_season_stats.csv'))){
  if(+r.season!==2026||!(+r.minutes>0)||!r.ast?.trim()||!Number.isSafeInteger(+r.ast)||+r.ast<0)continue;
  history.set(r.athlete_id,history.has(r.athlete_id)?null:{min:+r.minutes,ast:+r.ast});
 }
 for(const [id,name,t] of roster.players){
  const p={key:id+':'+t,name,team:roster.teams[t],h:history.get(String(id)),logs:[],reports:{}};
  people.set(p.key,p);teams.set(id+':'+p.team,p);
 }
 assert.equal(people.size,roster.players.length);
 for(const [kind,prefix] of [['game_logs','games'],['shots','shots']]){
  const path='public/portal_'+kind+'_2027/',m=JSON.parse(ep(path+'manifest.json'));
  assert.equal(m.season,2027);assert(m.modulo>0);
  for(let i=0;i<m.modulo;i++){
   const s=JSON.parse(ep(path+prefix+'_'+String(i).padStart(3,'0')+'.json'));
   pbp.validShard(s,m,i);
   if(kind==='game_logs')assert.equal(s.fields[12],'ast');
   for(const [id,list] of Object.entries(s.players))for(const r of list){
    if(kind==='game_logs'){
     const p=teams.get(id+':'+r[3]);if(!p||!r[9])continue;
     const g={date:r[2],min:r[9],ast:r[12],rim:0,three:0,linked:0};
     assert(Number.isFinite(g.min)&&g.min>0&&Number.isSafeInteger(g.ast)&&g.ast>=0);
     const key=p.key+':'+r[1];assert(!games.has(key));games.set(key,g);p.logs.push(g);
    }else if(r[4]&&r[7]&&String(r[7])!==id){
     const g=games.get(r[7]+':'+r[1]+':'+r[0]);if(!g)continue;
     g.linked++;g.rim+=+(r[8]==='Rim');g.three+=+(r[3]===3);
    }
   }
  }
 }
 for(const v of snapshots)for(const [name,path] of Object.entries(paths)){
  const file='Player Offense/'+path+'.csv';
  const {rows}=require('./synergy_extract.cjs').extractReport(readGit(syn,v.pin,file).text,file,idx,2027,audit);
  for(const r of rows){
   const p=people.get(r.athlete_id+':'+r.team_id),out=p.reports[v.through]??={};
   const rates={};
   for(const [k,t] of Object.entries(r.rates))if(/^Pass To (Screener |Other )?[23]PA Freq$/.test(k))rates[k]=t.value;
   out[name]={n:r.opportunity.count,rates};
  }
 }
 return [...people.values()];
}
module.exports={load};
