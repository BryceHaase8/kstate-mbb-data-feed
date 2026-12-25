// Private research matrix. Counts only, no efficiency, identity labels or grades.
'use strict';
const fs=require('node:fs'),assert=require('node:assert/strict');
const {readGit}=require(process.env.RESEARCH+'/national_run.cjs'),audit=require(process.env.RESEARCH+'/synergy_audit.cjs');
const aliases=require(process.env.RESEARCH+'/team_aliases.cjs'),{extractReport}=require(process.env.RESEARCH+'/synergy_extract.cjs');
const [root,syn,dir]=process.argv.slice(2);
const reports={
 drive:'Drives/All Drives',handler:'Ball Screen Handler/All PnR',roll:'Ball Screen Screener/Screen and Roll',
 pop:'Ball Screen Screener/Screen and Pop',catchDrive:'Drives/Drive Starts Catch',
 iso:'Play Types/Isolation',post:'Post Ups/All Posts',cut:'Play Types/Cut',
 handoff:'Play Types/Hand Off',offScreen:'Play Types/Off Screen',spot:'Play Types/Spot Up',
 stationary:'Shot Creation/Stationary',movement:'Shot Creation/Off of Movement',
 dribble:'Shot Creation/Off the Dribble',screen:'Ball Screen Screener/All Screens',
 crash:'Play Types/Offensive Rebounds',transition:'Play Types/Transition'};
const stamp="12",sp=process.argv[6];{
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
 const defense={guard:'Matchups/Guards',wing:'Matchups/Wings',big:'Matchups/Bigs',
  drivesFaced:'Actions/Drives',screensFaced:'Actions/Screens',postFaced:'Actions/Post Ups',isoFaced:'Actions/Isolation'};
 for(const [label,path] of Object.entries({catchDrive:reports.catchDrive,iso:reports.iso,dribble:reports.dribble,stationary:reports.stationary,movement:reports.movement})){
  const file='Player '+(label in defense?'Defense':'Offense')+'/'+path+'.csv';
  const raw=new Map();if(label==="dribble")for(const row of audit.parse(readGit(syn,sp,file).text).rows){const m=idx.get(audit.norm(row.Team)+":"+audit.norm(row.Player));if(m?.size===1){const id=[...m.values()][0];raw.set(id.athlete_id+":"+id.team_id,row)}}
  const {rows}=extractReport(readGit(syn,sp,file).text,file,idx,2027,audit,{proveZeroThree:true});
  assert(rows.length>100,file);
  for(const r of rows){
   const p=out[r.athlete_id+':'+r.team_id];
   assert(p&&!(label in p));
   p[label]=r.opportunity.count;
   if(label==="dribble"){let row=raw.get(r.athlete_id+":"+r.team_id);for(let [k,c] of [["freq","%Time"],["pps","PPS"],["ppsRank","PPS Percentile"]])if(row[c]?.trim() && Number.isFinite(+row[c]))p[k]=+row[c]}
   if(v4&&['tight','gap4','gap6','gap10'].includes(label)&&r.shooting?.three){
    p[label+'3']=r.shooting.three.attempts;
    p[label+'Made']=r.shooting.three.makes;
   }
   if(v4&&label==='transition'&&r.shooting?.all){
    p.breakShots=r.shooting.all.attempts;
    p.breakMade=r.shooting.all.makes;
   }
   if(['catchDrive','post','screen','drive','handler'].includes(label)){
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
   if(label==="movement"&&r.shooting?.three)p.moveMade=r.shooting.three.makes;
  }
 }
 fs.writeFileSync(dir+'/extra'+stamp+'.json',JSON.stringify(out),{mode:0o600});
}
