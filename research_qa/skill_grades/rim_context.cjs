// Classify only verified rim events. Ambiguous identical signatures remain unknown.
'use strict';
const {execFileSync}=require('node:child_process');
const {gunzipSync}=require('node:zlib');
const {parseCSV}=require('./extract.cjs');
const assert=require('node:assert/strict');
const PIN='f83b6961d06270bcdd20068c131fa5a612df60ce';
function rawKey(r,rim=true){
 if(!['DunkShot','LayUpShot','TipShot','Shot','JumpShot'].includes(r.type_text)||+r.score_value!==2||
    !r.coordinate_x||!r.coordinate_y)return null;
 const x=+r.coordinate_x,y=+r.coordinate_y;
 if(!Number.isFinite(x+y)||(Math.hypot(Math.abs(x)-41.75,y)<5)!==rim)return null;
 return [r.athlete_id_1,r.team_id,Number(r.scoring_play==='TRUE'),x<0?-y:y,47-Math.abs(x),r.scoring_play==='TRUE'?r.athlete_id_2||'':''].join(':');
}
function classify(events,verified,rim=true,label=r=>r.type_text){
 const groups=new Map();
 for(const r of events){
  const key=rawKey(r,rim);
  if(!key)continue;
  const g=groups.get(key)??[];
  g.push(label(r));groups.set(key,g);
 }
 const counts=new Map();
 for(const r of verified)counts.set(r.key,(counts.get(r.key)||0)+1);
 return verified.map(r=>{
  const g=groups.get(r.key);
  return g?.length===counts.get(r.key)&&new Set(g).size===1?g[0]:'unknown';
 });
}
function observer(root,onRim){
 const dates=new Map(),games=new Map(),people=new Map();
 return {
  log(s){for(const a of Object.values(s.players))for(const r of a)dates.set(r[1],r[2]);},
  shots(s,rows){
   for(const {athlete_id:id,team_id:team} of rows){
    for(const [g,t,,,made,x,y,assist,z] of s.players[id]){
     if(t!==team||z!=='Rim')continue;
     if(!games.has(g))games.set(g,[]);
     games.get(g).push({key:[id,t,made,x,y,assist||''].join(':'),player:id+':'+t,made});
    }
   }
  },
  finishing(rows){for(const p of rows)people.set(p.id+':'+p.teamId,p);},
  finish(){
   const ids=[...games.keys()];
   const stats={};
   for(const p of people.values()){
    p.first={a:0,k:0};p.second={a:0,k:0};p.mix={};
   }
   for(const [g,events] of gameEvents(root,ids)){
    const rows=games.get(g),types=classify(events,rows);
    const date=dates.get(g);assert.ok(date);
    rows.forEach(({player,made},i)=>{
     const p=people.get(player),type=types[i];
     onRim?.(player,date,type,made);
     const bucket=date<='2026-11-12'?p.first:date<='2026-11-21'?p.second:null;
     for(const x of [stats[type]??={a:0,k:0},p.mix[type]??={a:0,k:0},bucket]){
      if(!x)continue;
      x.a++;x.k+=made;
      if(x===bucket&&!['unknown','Shot'].includes(type))x.known=(x.known||0)+1;
      if(x===bucket&&type==='DunkShot')x.dunks=(x.dunks||0)+1;
     }
    });
   }
   for(const p of people.values()){
    assert.equal(p.early.a,p.first.a+p.second.a);assert.equal(p.early.k,p.first.k+p.second.k);
    p.early.known=(p.first.known||0)+(p.second.known||0);
    p.early.dunks=(p.first.dunks||0)+(p.second.dunks||0);
    p.all={a:p.early.a+p.late.a,k:p.early.k+p.late.k,known:p.early.a+p.late.a-(p.mix.unknown?.a||0)-(p.mix.Shot?.a||0),dunks:p.mix.DunkShot?.a||0};
   }
   return {people:[...people.values()],stats};
  }
 };
}
function* gameEvents(root,ids){
   assert.ok(ids.every(id=>/^\d+$/.test(id)));
   const input=ids.map(g=>PIN+':data/advanced_2027_pbp/games/'+g+'.csv.gz\n').join('');
   const buf=execFileSync('git',['-C',root,'cat-file','--batch'],{input,maxBuffer:256*1024*1024});
   let pos=0;
   for(const g of ids){
    const end=buf.indexOf(10,pos),head=buf.toString('ascii',pos,end);
    assert.match(head,/^[a-f0-9]{40} blob \d+$/);
    const size=Number(head.split(' ')[2]);
    const events=parseCSV(gunzipSync(buf.subarray(end+1,end+1+size)).toString());
    pos=end+size+2;
    assert.ok(events.every(r=>r.game_id===g));
    yield [g,events];
   }
}
module.exports={observer,classify,gameEvents};
