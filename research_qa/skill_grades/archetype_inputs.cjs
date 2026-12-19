// Private research matrix. Counts only, no efficiency, identity labels or grades.
'use strict';
const fs=require('node:fs'),assert=require('node:assert/strict');
const {readGit}=require('./national_run.cjs'),audit=require('./synergy_audit.cjs');
const aliases=require('./team_aliases.cjs'),{extractReport}=require('./synergy_extract.cjs');
const [root,syn,dir]=process.argv.slice(2);
const reports={
 drive:'Drives/All Drives',handler:'Ball Screen Handler/All PnR',roll:'Ball Screen Screener/Screen and Roll',
 pop:'Ball Screen Screener/Screen and Pop',catchDrive:'Drives/Drive Starts Catch',
 iso:'Play Types/Isolation',post:'Post Ups/All Posts',cut:'Play Types/Cut',
 handoff:'Play Types/Hand Off',offScreen:'Play Types/Off Screen',spot:'Play Types/Spot Up',
 stationary:'Shot Creation/Stationary',movement:'Shot Creation/Off of Movement',
 dribble:'Shot Creation/Off the Dribble',screen:'Ball Screen Screener/All Screens',
 crash:'Play Types/Offensive Rebounds',transition:'Play Types/Transition'};
for(const [stamp,ep,sp] of [['10','f83b6961d06270bcdd20068c131fa5a612df60ce','e4d71d726cb5a88cef166ea96064e8c9bde6547c'],
 ['12',process.argv[6]||'18f2a5ae04298512fd460d8a055edeec38719d36',process.argv[7]||'e006e239741996346332f9e7346333bb2e419d51']]){
 const read=file=>JSON.parse(readGit(root,ep,file).text);
 const roster=process.argv[5]?JSON.parse(fs.readFileSync(process.argv[5])):read('data/roster_2027_advanced.json');
 const v4=process.argv[8];
 if(v4==='2026-12-07'&&stamp==='12')for(const k of ['stationary','movement','dribble'])delete reports[k];
 if(v4)Object.assign(reports,{gap4:'3PT Contest/4+ Feet',gap6:'3PT Contest/6+ Feet',gap10:'3PT Contest/10+ Feet',tight:'3PT Contest/0+ Feet',rejectL:'Ball Screen Handler/Rejects Left',rejectR:'Ball Screen Handler/Rejects Right',left:'Drives/Left Drives',right:'Drives/Right Drives'});
 const box={min:9,ast:12,three:20,fga:18,oreb:23};
 if(v4)Object.assign(box,{threeMade:19,stl:13,blk:14,tov:15,pf:16,fta:22,dreb:24});
 const cutoff=v4&&stamp==='12'?v4:'2026-12-'+stamp;
 if(v4&&stamp==='12')assert.equal(read('public/portal_game_logs_2027/manifest.json').latestGameDate,cutoff);
 const idx=aliases.aliasIndex(roster,2027,audit.indexRoster,aliases.aliases,audit.norm);
 const out={},keys=new Map();
 for(const [id,,team] of roster.players){
  const k=id+':'+team;
  keys.set(id+':'+roster.teams[team],k);
  out[k]=Object.fromEntries(Object.keys(box).map(k=>[k,0]));
 }
 assert.equal(keys.size,roster.players.length);assert(keys.size>=5500);
 for(let i=0;i<128;i++){
  const shard=read('public/portal_game_logs_2027/games_'+String(i).padStart(3,'0')+'.json');
  for(const [id,rows] of Object.entries(shard.players))for(const r of rows){
   const p=out[keys.get(id+':'+r[3])];
   if(!p||r[2]>cutoff||!r[9])continue;
   for(const [k,j] of Object.entries(box))p[k]+=r[j];
  }
 }
 if(v4&&stamp==='12'){
  const zones={'Corner 3':'corner','Above Break 3':'above','Deep 3':'deep','Midrange':'mid'};
  for(let i=0;i<128;i++){
   const shard=read('public/portal_shots_2027/shots_'+String(i).padStart(3,'0')+'.json');
   assert.equal(shard.season,2027);
   for(const [id,shots] of Object.entries(shard.players))for(const [,team,,value,made,x,y,,zone] of shots){
    const p=out[id+':'+team];
    if(!p)continue;
    p.located=(p.located||0)+1;
    if(value===3)p.located3=(p.located3||0)+1;
    if(!(zone in zones)||zone==='Deep 3'&&(!Number.isFinite(y)||y>40))continue;
    const z=zones[zone];
    p[z]=(p[z]||0)+1;
    p[z+'Made']=(p[z+'Made']||0)+made;
   }
  }
 }
 const defense={guard:'Matchups/Guards',wing:'Matchups/Wings',big:'Matchups/Bigs',
  drivesFaced:'Actions/Drives',screensFaced:'Actions/Screens',postFaced:'Actions/Post Ups',isoFaced:'Actions/Isolation'};
 for(const [label,path] of Object.entries({...reports,...defense})){
  const file='Player '+(label in defense?'Defense':'Offense')+'/'+path+'.csv';
  const {rows}=extractReport(readGit(syn,sp,file).text,file,idx,2027,audit,{proveZeroThree:true});
  assert(rows.length>100,file);
  for(const r of rows){
   const p=out[r.athlete_id+':'+r.team_id];
   assert(p&&!(label in p));
   p[label]=r.opportunity.count;
   if(v4&&['tight','gap4','gap6','gap10'].includes(label)&&r.shooting?.three){
    p[label+'3']=r.shooting.three.attempts;
    p[label+'Made']=r.shooting.three.makes;
   }
   if(v4&&label==='transition'&&r.shooting?.all){
    p.breakShots=r.shooting.all.attempts;
    p.breakMade=r.shooting.all.makes;
   }
   if(['post','screen','drive','handler'].includes(label)){
    // Only combine destinations within one report. Missing cells offer no positive evidence.
    const rates=Object.entries(r.rates).filter(([k])=>/^Pass( To .+)? Freq$/.test(k));
    const passes=rates.map(([,v])=>p[label]*v.value/100);
    if(passes.length&&passes.every(v=>Math.abs(v-Math.round(v))<=.000501*p[label])){
     const n=passes.reduce((s,v)=>s+Math.round(v),0);
     if(n<=p[label])p[label+'Pass']=n;
    }
   }
   if(v4&&label==='handler'){
    for(const [key,zone] of Object.entries({pnrRim:'At Rim',pnrMid:'Midrange',pnrThree:'3PA'})){
     const n=p.handler*r.rates['Ball Handler FGA '+zone+' Freq']?.value/100;
     if(Math.abs(n-Math.round(n))<=.000501*p.handler)p[key]=Math.round(n);
    }
   }
   if(["stationary","movement","dribble"].includes(label)&&r.shooting?.three)p[label+"3"]=r.shooting.three.attempts;
  }
 }
 fs.writeFileSync(dir+'/roles'+stamp+'.json',JSON.stringify(out),{mode:0o600});
}
