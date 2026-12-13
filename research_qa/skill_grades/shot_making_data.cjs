// Pinned DI adapter. Outcome and assist ID must not enter the event link.
'use strict';
const assert=require('node:assert/strict');
const {gameEvents}=require('./rim_context.cjs');
const {readGit}=require('./national_run.cjs');
const {extractReport}=require('./synergy_extract.cjs');
const audit=require('./synergy_audit.cjs'),aliases=require('./team_aliases.cjs');
const contest=require('./shooting_grades_v04.cjs').REPORTS.slice(3);
const SYN='e4d71d726cb5a88cef166ea96064e8c9bde6547c';
function type(r){
 if(r.type_text!=='JumpShot')return r.type_text;
 if(/\bfloat(?:er|ing)\b/i.test(r.text))return 'floating';
 if(/\bpull[ -]?up\b/i.test(r.text))return 'pullup';
 if(/\bstep[ -]?back\b/i.test(r.text))return 'stepback';
 return 'jump';
}
function link(events,shots){
 const groups=new Map(),counts=new Map();
 for(const r of events){
  if(!['DunkShot','LayUpShot','TipShot','Shot','JumpShot'].includes(r.type_text)||!r.coordinate_x||!r.coordinate_y)continue;
  const x=+r.coordinate_x,y=+r.coordinate_y;
  const key=[r.athlete_id_1,r.team_id,+r.score_value,x<0?-y:y,47-Math.abs(x)].join(':');
  const g=groups.get(key)??[];g.push(type(r));groups.set(key,g);
 }
 const keys=shots.map(s=>[s.id,s.teamId,s.value,s.x,s.y].join(':'));
 for(const k of keys)counts.set(k,(counts.get(k)||0)+1);
 return keys.map(k=>{
  const g=groups.get(k);
  return g?.length===counts.get(k)&&new Set(g).size===1?g[0]:'unknown';
 });
}
function load(root,syn,observer={}){
 const people=new Map(),dates=new Map(),games=new Map();
 let index,allFga=0;
 require('./finishing_v01.cjs').load(root,syn,{
  history(roster,by){
   index=aliases.aliasIndex(roster,2027,audit.indexRoster,aliases.aliases,audit.norm);
   for(const [id,name,t] of roster.players){
    const h={a:0,k:0,fa:0,fk:0};
    for(const r of by.get(String(id))||[])if(r.season<2027&&r.m>0)
     for(const key of Object.keys(h))h[key]+=r[key];
    people.set(id+':'+t,{id:String(id),teamId:String(t),name,team:roster.teams[t],h,contest:{},shots:[]});
   }
  },
  log(s){observer.log?.(s);for(const rows of Object.values(s.players))for(const r of rows)dates.set(r[1],r[2]);},
  shots(s,rows){
   for(const r of rows){
    const p=people.get(r.athlete_id+':'+r.team_id);
    allFga+=r.shots.fga;
    for(const [g,t,opp,value,made,x,y,,zone] of s.players[p.id]){
     if(t!==p.teamId)continue;
     assert.ok(dates.has(g));
     const shot={id:p.id,teamId:t,date:dates.get(g),opp,value,made,x,y,zone};
     if(!games.has(g))games.set(g,[]);
     games.get(g).push(shot);p.shots.push(shot);
    }
    assert.equal(p.shots.length,r.shots.fga);
    assert.equal(p.shots.reduce((n,x)=>n+x.made,0),r.shots.fgm);
   }
  }
 });
 for(const [g,events] of gameEvents(root,[...games.keys()])){
  const shots=games.get(g),types=link(events,shots);
  shots.forEach((s,i)=>{s.type=types[i];});
 }
 observer.index?.(index);
 for(const path of contest){
  const {rows}=extractReport(readGit(syn,SYN,path).text,path,index,2027,audit);
  for(const r of rows){
   const three=r.shooting.three;
   if(three?.attempts)people.get(r.athlete_id+':'+r.team_id).contest[path]=three;
  }
 }
 return {people:[...people.values()],games:games.size,allFga};
}
module.exports={load,link};
