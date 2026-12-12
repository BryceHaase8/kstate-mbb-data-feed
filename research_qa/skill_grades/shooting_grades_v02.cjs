// DI-only experimental v0.2. Do not commit private player outputs or fitted parameters.
'use strict';
const Z=['Corner 3','Above Break 3','Deep 3'];
const REPORTS=['Stationary','Off of Movement','Off the Dribble'].map(s=>'Player Offense/Shot Creation/'+s+'.csv');
const count=x=>Number.isSafeInteger(x)&&x>=0;
const valid=(a,k)=>count(a)&&count(k)&&k<=a;
const clamp=(x,l,h)=>Math.max(l,Math.min(h,x));
const key=(p)=>p.id+':'+p.teamId;
function indexed(rows){const m=new Map();for(const r of rows){if(r.season!==2027)throw Error('wrong season');const k=r.athlete_id+':'+r.team_id;if(m.has(k))throw Error('duplicate context key');m.set(k,r);}return m;}
function shotContext(p,s){
 if(!s||!valid(s.three_pa,s.three_pm)||!p.current3PA||!valid(p.current3PA,p.current3PM))return null;
 const bins=Z.map(z=>s.zones?.[z]);
 if(bins.some(b=>!b||!valid(b.attempts,b.makes))||bins.reduce((n,b)=>n+b.attempts,0)!==s.three_pa||bins.reduce((n,b)=>n+b.makes,0)!==s.three_pm)return null;
 const conflict=s.three_pm>p.current3PM||s.three_pa-s.three_pm>p.current3PA-p.current3PM;
 return {status:conflict?'conflict':s.three_pa===p.current3PA?'equal_counts':'possible_subset',bins,attempts:s.three_pa,deepShare:s.three_pa>0?bins[2].attempts/s.three_pa:null};
}
function totals(contexts){return Z.map((_,i)=>contexts.reduce((a,c)=>({attempts:a.attempts+c.bins[i].attempts,makes:a.makes+c.bins[i].makes}),{attempts:0,makes:0}));}
function correction(c,all){
 if(c?.status!=='equal_counts'||!c.attempts)return null;
 const rest=all.map((b,i)=>({attempts:b.attempts-c.bins[i].attempts,makes:b.makes-c.bins[i].makes}));
 if(rest.some(b=>!valid(b.attempts,b.makes)||b.attempts===0))return null;
 const n=rest.reduce((v,b)=>v+b.attempts,0),k=rest.reduce((v,b)=>v+b.makes,0);
 const expected=c.bins.reduce((v,b,i)=>v+b.attempts*rest[i].makes/rest[i].attempts,0);
 return c.attempts*k/n-expected;
}
function tailScale(a,max=Infinity){
 const points=a.points.map(x=>x.slice()),last=points.at(-1),prev=points.at(-2);
 last[1]=99;
 const end=Math.min(max,last[0]+(last[0]-prev[0]));
 if(!(end>last[0]))throw Error('invalid upper anchor');
 points.push([end,100]);return {...a,points};
}
function grade(x,a){if(x===null)return null;if(!Number.isFinite(x))throw Error('nonfinite grade input');if(x<=0)return 0;
 for(let i=1;i<a.points.length;i++){const [lo,g]=a.points[i-1],[hi,h]=a.points[i];if(x<=hi)return Math.round(clamp(hi===lo?h:g+(h-g)*(x-lo)/(hi-lo),0,100));}return 100;}
function percentile(players,field,out){const pool=players.map(p=>p[field]).filter(Number.isFinite).sort((a,b)=>a-b);for(const p of players){const x=p[field];if(x===null){p[out]=null;continue;}let lo=0,hi=pool.length;while(lo<hi){const m=(lo+hi)>>1;if(pool[m]<x)lo=m+1;else hi=m;}const left=lo;hi=pool.length;while(lo<hi){const m=(lo+hi)>>1;if(pool[m]<=x)lo=m+1;else hi=m;}p[out]=Math.round(100*(left+(lo-left)/2)/pool.length);}}
function run(rows,roster,pbp,synergy,base,v01){
 const old=v01.gradeRun(rows,roster,base),{by}=base.prepare(rows,roster),b=indexed(pbp),reports=new Map();
 for(const s of synergy){if(s.season!==2027||!REPORTS.includes(s.report))throw Error('unexpected Synergy row');const k=s.athlete_id+':'+s.team_id+':'+s.report;if(reports.has(k))throw Error('duplicate report');reports.set(k,s);}
 const contexts=new Map(old.players.map(p=>[key(p),shotContext(p,b.get(key(p))?.shots)]));
 const all=totals([...contexts.values()].filter(c=>c?.status==='equal_counts'));
 const scale={shoot:tailScale(old.scale.shoot,1),threat:tailScale(old.scale.threat)};
 const players=old.players.map(p=>{
  const ls=(by.get(p.id)||[]).filter(x=>x.season<2027||x.team===p.teamId),cur=ls.find(x=>x.season===2027),e=base.evidence(ls,2027,old.model.shoot.decay);
  const c=contexts.get(key(p)),delta=correction(c,all);
  // Replace current-season makes, never add a second set of attempts. Context is experimental: no historical context calibration.
  const adjusted=delta!==null&&cur?.m>0?base.predict({...e,k:e.k-cur.k+clamp(cur.k+delta,0,cur.a)},old.model.shoot):p.ability;
  const shoot=p.shoot===null?null:adjusted,threat=p.threat===null?null:adjusted*p.rate;
  const splits=Object.fromEntries(REPORTS.map(r=>{const t=reports.get(key(p)+':'+r)?.shooting?.three;
    const ok=t&&valid(t.attempts,t.makes)&&t.attempts>0&&valid(p.current3PA,p.current3PM)&&t.makes<=p.current3PM&&t.attempts-t.makes<=p.current3PA-p.current3PM;
    return [r.split('/').at(-1).replace('.csv',''),ok?{attempts:t.attempts,makes:t.makes,fgPct:t.makes/t.attempts}:null];}));
  return {...p,shootV02:shoot,threatV02:threat,shootGradeV02:grade(shoot,scale.shoot),threatGradeV02:grade(threat,scale.threat),
   shootTailOnly:grade(p.shoot,scale.shoot),threatTailOnly:grade(p.threat,scale.threat),
   contextStatus:c?.status??'unavailable',contextApplied:delta!==null&&cur?.m>0,contextDeltaMakes:delta,
   deepShare:c&&c.status!=='conflict'?c.deepShare:null,deepAttempts:c&&c.status!=='conflict'?c.bins[2].attempts:null,context3PA:c&&c.status!=='conflict'?c.attempts:null,
   currentAttemptShare:cur?.fga>0?cur.a/cur.fga:null,synergySplits:splits,
   threatAbilityEvidence:p.shootConfidence,threatVolumeEvidence:p.threatConfidence,
   threatInterpretation:'standardized ability times projected attempts per 40; not observed gravity'};
 });
 percentile(players,'shootV02','shootPercentileV02');percentile(players,'threatV02','threatPercentileV02');
 for(const p of players){
  if((p.shoot===null)!==(p.shootV02===null)||(p.threat===null)!==(p.threatV02===null))throw Error('coverage changed');
  if(!p.contextApplied&&(p.shoot!==p.shootV02||Math.abs((p.threat??0)-(p.threatV02??0))>1e-12))throw Error('fallback changed');
  if(p.shootV02!==null&&(p.shootV02<0||p.shootV02>1))throw Error('invalid ability');
 }
 const summary={roster:players.length,context:{},contextApplied:players.filter(p=>p.contextApplied).length,synergyAny:players.filter(p=>Object.values(p.synergySplits).some(Boolean)).length,deepEvidence:players.filter(p=>p.deepShare!==null).length,grades:{}};
 for(const p of players)summary.context[p.contextStatus]=(summary.context[p.contextStatus]||0)+1;
 for(const s of ['shoot','threat']){const eligible=players.filter(p=>p[s+'Grade']!==null);const changes=eligible.map(p=>p[s+'GradeV02']-p[s+'Grade']);summary.grades[s]={n:eligible.length,old100:eligible.filter(p=>p[s+'Grade']===100).length,new100:eligible.filter(p=>p[s+'GradeV02']===100).length,tailOnly100:eligible.filter(p=>p[s+'TailOnly']===100).length,contextGradeChanged:eligible.filter(p=>p[s+'GradeV02']!==p[s+'TailOnly']).length,meanAbsChange:changes.reduce((a,v)=>a+Math.abs(v),0)/eligible.length,maxAbsChange:Math.max(...changes.map(Math.abs))};}
 return {summary,holdoutUnchanged:old.holdout,players,scope:'experimental; current cross-sectional context only, not independent predictive validation'};
}
function selfTest(){
 const check=(x,m)=>{if(!x)throw Error(m);};
 const p={current3PA:10,current3PM:4},s={three_pa:10,three_pm:4,zones:Object.fromEntries(Z.map((z,i)=>[z,{attempts:[2,5,3][i],makes:[1,2,1][i]}]))};
 const c=shotContext(p,s);check(c.status==='equal_counts','match');check(shotContext({...p,current3PM:3},s).status==='conflict','conflict');check(shotContext({...p,current3PA:12,current3PM:5},s).status==='possible_subset','subset');check(shotContext(p,{...s,three_pm:3})===null,'arithmetic');
 const all=totals([c,c]);check(Math.abs(correction(c,all))<1e-12,'identical mix');check(correction(c,totals([c]))===null,'no self benchmark');check(correction({...c,status:'possible_subset'},all)===null,'partial gate');
 const a=tailScale({points:[[0,0],[.4,95],[.5,100]]},1);check(grade(.5,a)===99&&grade(.6,a)===100&&grade(null,a)===null,'tail');check(grade(.45,a)>=95&&grade(.45,a)<99,'monotonic');return '9 assertions passed';
}
module.exports={run,selfTest,shotContext,correction,tailScale,grade,REPORTS};
if(require.main===module){
 const fs=require('node:fs'),path=require('node:path'),base=require('./espn_shooting_research.cjs'),v01=require('./shooting_grades_v01.cjs'),e=require('./extract.cjs'),p=require('./pbp_extract.cjs'),s=require('./synergy_extract.cjs'),a=require('./synergy_audit.cjs'),c=require('./team_aliases.cjs'),{readGit}=require('./national_run.cjs');
 const [root,synergyRoot,espnPin,synergyPin]=process.argv.slice(2);
 if(root==='--self-test')console.log(selfTest());else{
 if(!root||!synergyRoot||!espnPin||!synergyPin)throw Error('Usage: node shooting_grades_v02.cjs ESPN_ROOT SYNERGY_ROOT ESPN_PIN SYNERGY_PIN');
 const get=(r,rev,f)=>readGit(r,rev,f).text,ep=f=>get(root,espnPin,f),sy=f=>get(synergyRoot,synergyPin,f);
 const roster=JSON.parse(ep('data/roster_2027_advanced.json')),rows=e.parseCSV(ep('data/current_player_season_stats.csv')),m=JSON.parse(ep('public/portal_shots_2027/manifest.json'));
 p.validateManifest(m,2027);const pbp=[],syn=[],idx=c.aliasIndex(roster,2027,a.indexRoster,c.aliases,a.norm);
 for(let i=0;i<m.modulo;i++){const shot=JSON.parse(ep('public/portal_shots_2027/shots_'+String(i).padStart(3,'0')+'.json')),empty={schemaVersion:1,season:2027,shard:i,modulo:m.modulo,players:{}};pbp.push(...p.extractPBP(shot,empty,empty,{shots:m,onoff:m,positions:m},roster,i).rows);}
 for(const r of REPORTS)syn.push(...s.extractReport(sy(r),r,idx,2027,a).rows);
 console.log(JSON.stringify(run(rows,roster,pbp,syn,base,v01)));
 }}
