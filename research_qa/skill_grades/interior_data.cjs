'use strict';
const assert=require('node:assert/strict');
const D=require('./perimeter_data.cjs'),{latest}=require('./perimeter_validation.cjs');
const {readGit}=require('./national_run.cjs'),{validShard}=require('./pbp_extract.cjs');
const actions=['post','big'];
function load(root,syn,versions=[...D.snapshots,latest]){
 const a=D.load(root,syn,versions,{post:'Actions/Post Ups',big:'Matchups/Bigs'});
 const map=new Map(a.map(p=>{p.logs=[];return [p.key.split(':')[0]+':'+p.team,p];}));
 const read=f=>JSON.parse(readGit(root,'f83b6961d06270bcdd20068c131fa5a612df60ce','public/portal_game_logs_2027/'+f+'.json').text);
 const m=read('manifest'),seen=new Set();
 assert.equal(m.season,2027);
 for(let i=0;i<m.modulo;i++){
  const s=read('games_'+String(i).padStart(3,'0'));
  validShard(s,m,i);
  assert.deepEqual([9,16].map(j=>s.fields[j]),['minutes','pf']);
  for(const [id,list] of Object.entries(s.players))for(const r of list){
   const p=map.get(id+':'+r[3]);
   if(!p||!r[9]||!Number.isInteger(r[16])||r[16]<0)continue;
   const key=p.key+':'+r[1];assert(!seen.has(key));seen.add(key);
   p.logs.push({date:r[2],min:r[9],pf:r[16]});
  }
 }
 return a;
}
module.exports={load,actions,latest};
