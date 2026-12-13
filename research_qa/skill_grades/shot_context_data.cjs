// Season-to-date marginal shooting counts. No proprietary model outputs.
'use strict';
const assert=require('node:assert/strict');
const {readGit}=require('./national_run.cjs');
const {extractReport}=require('./synergy_extract.cjs');
const audit=require('./synergy_audit.cjs');
const snapshots=[
 {pin:'cd146cfaa274c3e3bba2c4c3067eae1fa1b21dff',through:'2026-12-07',test:'2026-12-09',partial:true},
 {pin:'d38a5bdf82c9f00fb18b07d4f9dc1ed2e08a2db1',through:'2026-12-08',test:'2026-12-10',partial:true},
 {pin:'c0efe5f9223b52dedc66060a86fdbd369d82bba5',through:'2026-12-09',test:'2026-12-11'},
 {pin:'e4d71d726cb5a88cef166ea96064e8c9bde6547c',through:'2026-12-10'}
];
const families={
 creation:['Stationary','Off of Movement','Off the Dribble'],
 assisted:['Assisted','Unassisted'],
 contest:['0+ Feet','4+ Feet','6+ Feet','10+ Feet'],
 play:['Cut','Hand Off','Isolation','Off Screen','Offensive Rebounds','P&R Ball Handler','P&R Roll Man','Post-Up','Spot Up','Transition']
};
function descriptors(){
 return Object.entries(families).flatMap(([family,names])=>names.flatMap(name=>
  (family==='contest'?[3]:[2,3]).map(value=>({family,name,value,key:name+'/'+value}))));
}
const key=p=>p.id+':'+p.teamId;
function load(root,syn,observer={}){
 let index;
 const logs=[];
 const input=require('./shot_making_data.cjs').load(root,syn,{
  index(i){index=i;},
  log(s){
   observer.log?.(s);
   assert.deepEqual(s.fields.slice(17,21),['fgm','fga','threePm','threePa']);
   for(const [id,rs] of Object.entries(s.players))for(const r of rs)logs.push({id,team:r[3],date:r[2],game:r[1],
    two:{a:r[18]-r[20],k:r[17]-r[19]},three:{a:r[20],k:r[19]}});
  }
 });
 const ids=new Map(input.people.map(p=>[p.id+':'+p.team,key(p)]));
 assert.equal(ids.size,input.people.length);
 const views=snapshots.map(info=>{
  const evidence={},seen=new Set();
  observer.snapshot?.(info,index);
  for(const p of input.people)evidence[key(p)]={box:{2:{a:0,k:0},3:{a:0,k:0}},splits:{}};
  for(const r of logs){
   const id=ids.get(r.id+':'+r.team);
   if(!id||r.date>info.through)continue;
   const game=id+':'+r.game;assert.ok(!seen.has(game));seen.add(game);
   for(const [v,t] of [[2,r.two],[3,r.three]]){
    assert.ok(Number.isSafeInteger(t.a)&&Number.isSafeInteger(t.k)&&t.a>=t.k&&t.k>=0);
    const b=evidence[id].box[v];b.a+=t.a;b.k+=t.k;
   }
  }
  for(const [family,names] of Object.entries(families))for(const name of names){
   if(info.partial&&['creation','assisted'].includes(family))continue;
   const dir=family==='play'?'Play Types':family==='contest'?'3PT Contest':'Shot Creation';
   const path='Player Offense/'+dir+'/'+name+'.csv';
   const {rows}=extractReport(readGit(syn,info.pin,path).text,path,index,2027,audit,observer.extractOptions);
   observer.report?.(info,name,rows);
   for(const r of rows){
    const splits=evidence[r.athlete_id+':'+r.team_id].splits;
    for(const v of family==='contest'?[3]:[2,3]){
     const x=r.shooting[v===2?'two':'three'];
     if(x?.attempts>0)splits[name+'/'+v]={a:x.attempts,k:x.makes};
    }
   }
  }
  return {...info,evidence};
 });
 return {...input,views};
}
module.exports={families,descriptors,load,key,snapshots};
