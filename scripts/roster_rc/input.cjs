'use strict';
const fs=require('fs'),assert=require('node:assert/strict'),build=require('./box.cjs');
const read=p=>JSON.parse(fs.readFileSync(p));
const m=read('public/portal_game_logs_2027/manifest.json');
assert(m.season===2027&&m.shards===128&&/^202[67]-\d\d-\d\d$/.test(m.latestGameDate));
function extract(dir,names,year,cut){
 const by=new Set(Object.values(names)),ids=new Map(Object.entries(names).map(([i,n])=>[n,i]));
 const stats={};let count=0;
 const shards=Array.from({length:128},(_,i)=>{
  const doc=read(dir+'/games_'+String(i).padStart(3,'0')+'.json');
  assert(doc.shard===i&&doc.fields.length===25);
  for(const [id,rs] of Object.entries(doc.players)){
   doc.players[id]=rs.filter(r=>r[0]===year&&r[2]<=cut);
   for(const r of doc.players[id]){
    count++;
    if(!r[9]||!by.has(r[3])||!by.has(r[4]))continue;
    const v=stats[id+':'+ids.get(r[3])]??=Array(12).fill(0);
    [1,+r[8],r[9],r[12],r[15],r[18]+.475*r[22],r[20],r[22],r[23],r[24],r[14],r[10]].forEach((x,j)=>v[j]+=x);
   }
  }
  return doc;
 });
 if(year===2027)assert.equal(count,m.playerGameRows);
 const b=build(shards,names,cut,year);
 for(const [id,p] of Object.entries(b.people))p.extra=stats[id];
 return b;
}
const hist=read('public/research_team_context.json').teams['2026'];
const names=Object.fromEntries(Object.entries(hist).map(([id,x])=>[id,x.name]));
const prior=extract('research_data/staged/portal_game_logs',names,2026,'2025-12-23');
const live=extract('public/portal_game_logs_2027',read('data/roster_2027_advanced.json').teams,2027,m.latestGameDate);
fs.writeFileSync('boxes.json',JSON.stringify({prior,live}));
