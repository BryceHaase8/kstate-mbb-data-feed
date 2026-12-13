'use strict';
const D=require('./decision_data.cjs'),audit=require('./synergy_audit.cjs');
const {readGit}=require('./national_run.cjs'),aliases=require('./team_aliases.cjs');
const {execFileSync}=require('node:child_process');
const pin='f83b6961d06270bcdd20068c131fa5a612df60ce';
function classify(text){
 const s=String(text).toLowerCase().replace(/\s+/g,' ').trim();
 if(/\bbad pass turnover$/.test(s))return 'pass';
 if(/\blost ball turnover$/.test(s))return 'lost';
 return 'other';
}
function load(root,syn){
 const games=new Map(),ep=f=>readGit(root,pin,f).text;
 const people=D.load(root,syn,{game(p,r){
  if(!games.has(r[1]))games.set(r[1],new Map());
  games.get(r[1]).set(p.key,{p,date:r[2],tov:r[15],types:[]});
 }});
 const roster=JSON.parse(ep('data/roster_2027_advanced.json'));
 const idx=aliases.aliasIndex(roster,2027,audit.indexRoster,aliases.aliases,audit.norm);
 const by=new Map(people.map(p=>[p.key,p])),history=new Map();
 for(const r of require('./extract.cjs').parseCSV(ep('data/current_player_season_stats.csv'))){
  if(+r.season!==2026||!(+r.minutes>0))continue;
  const h=['minutes','ast','tov','fga','fta'].map(k=>r[k]?.trim()?Number(r[k]):NaN);
  if(h.every(v=>Number.isFinite(v)&&v>=0))history.set(r.athlete_id,history.has(r.athlete_id)?null:h);
 }
 for(const p of people){p.h=history.get(p.key.split(':')[0])||null;p.events=[];}
 const paths={iso:'Play Types/Isolation',screen:'Ball Screen Screener/All Screens'};
 for(const v of require('./shot_context_data.cjs').snapshots.filter(v=>[D.first,D.last].includes(v.through))){
  for(const [k,name] of Object.entries(paths)){
   const file='Player Offense/'+name+'.csv';
   const {rows}=require('./synergy_extract.cjs').extractReport(readGit(syn,v.pin,file).text,file,idx,2027,audit);
   for(const r of rows){
    const p=by.get(r.athlete_id+':'+r.team_id),out=p.reports[v.through]??={};
    const turnover=r.rates[k==='iso'?'TO%':'Turnover Freq']?.value;
    if(turnover!=null)out[k]={n:r.opportunity.count,turnover};
   }
  }
 }
 const ids=execFileSync('git',['-C',root,'ls-tree','-r','--name-only',pin+':data/advanced_2027_pbp/games'],{encoding:'utf8'})
  .split('\n').map(f=>f.split('.')[0]).filter(id=>games.has(id));
 for(const [id,events] of require('./rim_context.cjs').gameEvents(root,ids)){
  const group=games.get(id);
  for(const r of events)if(/turnover/i.test(r.type_text)){
   group.get(r.athlete_id_1+':'+r.team_id)?.types.push(classify(r.text));
  }
  for(const {p,date,tov,types} of group.values())if(types.length===tov)p.events.push({date,types});
 }
 return people;
}
module.exports={classify,load};
