'use strict';
const assert=require('node:assert/strict');
const {readGit}=require('./national_run.cjs'),audit=require('./synergy_audit.cjs');
const aliases=require('./team_aliases.cjs'),pbp=require('./pbp_extract.cjs');
const {snapshots}=require('./shot_context_data.cjs');
const paths={drive:'Drives/All Drives',pick:'Ball Screen Handler/All PnR',post:'Post Ups/All Posts'};
function load(root,syn,observer={},versions=[snapshots[0],snapshots.at(-1)]){
 const ep=file=>JSON.parse(readGit(root,'f83b6961d06270bcdd20068c131fa5a612df60ce',file).text);
 const roster=ep('data/roster_2027_advanced.json');
 const idx=aliases.aliasIndex(roster,2027,audit.indexRoster,aliases.aliases,audit.norm);
 const people=new Map(),teams=new Map(),seen=new Set();
 for(const [id,name,t] of roster.players){
  const p={key:id+':'+t,name,team:roster.teams[t],logs:[],reports:{}};
  people.set(p.key,p);teams.set(id+':'+p.team,p);
 }
 assert.equal(people.size,roster.players.length);
 const path='public/portal_game_logs_2027/',m=ep(path+'manifest.json');
 assert.equal(m.season,2027);assert(m.modulo>0);
 for(let i=0;i<m.modulo;i++){
  const s=ep(path+'games_'+String(i).padStart(3,'0')+'.json');
  pbp.validShard(s,m,i);
  assert.deepEqual([9,12,15,18,22].map(j=>s.fields[j]),['minutes','ast','tov','fga','fta']);
  for(const [id,list] of Object.entries(s.players))for(const r of list){
   const p=teams.get(id+':'+r[3]);if(!p||!r[9])continue;
   const key=p.key+':'+r[1];assert(!seen.has(key));seen.add(key);
   const values=[9,12,15,18,22].map(j=>r[j]);assert(values.every(x=>Number.isFinite(x)&&x>=0));
   p.logs.push([r[2],...values]);
   observer.game?.(p,r);
  }
 }
 for(const v of versions)for(const [role,name] of Object.entries(paths)){
  const file='Player Offense/'+name+'.csv';
  const {rows}=require('./synergy_extract.cjs').extractReport(readGit(syn,v.pin,file).text,file,idx,2027,audit);
  for(const r of rows){
   const p=people.get(r.athlete_id+':'+r.team_id),out=p.reports[v.through]??={};
   const mix={},ppc={};
   for(const [k,t] of Object.entries(r.rates))if(/^(Ball Handler FGA |Pass To ).+ Freq$/.test(k)){
    const label=k.slice(0,-5);
    mix[label]=t.value/100;ppc[label]=r.rates[label+' PPC']?.value;
   }
   if(Object.keys(mix).length!==(role==='pick'?7:5))continue;
   const turnover=r.rates['Turnover Freq']?.value,foul=r.rates['Foul Freq']?.value;
   const total=Object.values(mix).reduce((a,b)=>a+b,0)+(turnover??0)/100+(foul??0)/100;
   if(total>1.005||turnover==null||foul==null)continue;
   out[role]={n:r.opportunity.count,mix,ppc,turnover,foul,unclassified:Math.max(0,1-total)};
  }
 }
 return [...people.values()];
}
module.exports={load,roles:Object.keys(paths),first:snapshots[0].through,last:snapshots.at(-1).through};
