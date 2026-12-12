// Research-only PBP extractor. No public file writes, no grades, no network. Local checkout inputs only.
function validateManifest(m,season){
 if(m.schemaVersion!==1||m.season!==season||m.available!==true||!Number.isSafeInteger(m.modulo)||m.modulo<=0||!Number.isSafeInteger(m.gamesInSource)||!Number.isSafeInteger(m.gamesVerified)||m.gamesVerified<0||m.gamesVerified>m.gamesInSource)throw Error("Invalid manifest");
 return {season,modulo:m.modulo,gamesInSource:m.gamesInSource,gamesVerified:m.gamesVerified,gameCoverage:m.gamesInSource?m.gamesVerified/m.gamesInSource:null,partial:m.gamesVerified<m.gamesInSource||m.sampleIsPartial===true,method:m.method,limitation:m.limitation??m.warnings??null};
}

function rosterIndex(roster,season){
 if(roster.rosterSeason!==season||!Array.isArray(roster.players)||!roster.teams)throw Error("Roster mismatch");
 const m=new Map();for(const p of roster.players){const id=String(p[0]),t=String(p[2]);if(!/^\d+$/.test(id)||!Object.hasOwn(roster.teams,t))throw Error("Invalid roster identity");if(!m.has(id))m.set(id,new Set());m.get(id).add(t);}return m;
}

function validShard(s,m,i){
 if(s.schemaVersion!==1||s.season!==m.season||s.shard!==i||s.modulo!==m.modulo||!s.players||Array.isArray(s.players)||typeof s.players!=="object")throw Error("Shard schema or season mismatch");
 for(const id of Object.keys(s.players))if(!/^\d+$/.test(id)||!Number.isSafeInteger(Number(id))||Number(id)%m.modulo!==i)throw Error("Invalid shard identity");
}

function extractPBP(shots,onoff,positions,manifests,roster,i){
 const season=manifests.shots.season;
 for(const k of ["shots","onoff","positions"])validateManifest(manifests[k],season);
 validShard(shots,manifests.shots,i);validShard(onoff,manifests.onoff,i);validShard(positions,manifests.positions,i);
 if(JSON.stringify(shots.fields)!==JSON.stringify(["gameId","teamId","opponentId","shotValue","made","courtX","courtY","assistId","zone"]))throw Error("Unknown shot fields");
 const idx=rosterIndex(roster,season),out=new Map(),qa={shotPlayers:0,shotRows:0,acceptedShots:0,unmatchedShots:0,invalidShotRows:0,quarantinedShotGames:0,shotKeys:0,onoffPlayers:0,onoffKeys:0,onoffRejected:0,positionPlayers:0,positionKeys:0,positionRejected:0};
 const record=(id,team)=>{const key=season+":"+id+":"+team;if(!out.has(key))out.set(key,{key,season,athlete_id:id,team_id:team,shots:null,onoff:null,positions:null});return out.get(key);};
 const zones=["Rim","Short Paint","Midrange","Corner 3","Above Break 3","Deep 3"];
 const count=x=>Number.isSafeInteger(x)&&x>=0;
 const rate=(a,b)=>a!==null&&b!==null&&b>0?a/b:null;
 for(const [id,list] of Object.entries(shots.players)){
  qa.shotPlayers++;if(!Array.isArray(list))throw Error("Invalid shot list");
  const grouped=new Map();
  for(const a of list){qa.shotRows++;if(!Array.isArray(a)||a.length!==9||typeof a[0]!=="string"||typeof a[1]!=="string"){qa.invalidShotRows++;throw Error("Unidentifiable shot row; shard rejected");}
   const [g,t,opp,value,made,x,y,assist,z]=a;const k=t+":"+g;if(!grouped.has(k))grouped.set(k,{g,t,rows:[],bad:false});const group=grouped.get(k);
   if(!idx.get(id)?.has(t)){qa.unmatchedShots++;continue;}
   if(!g||!opp||![2,3].includes(value)||![0,1].includes(made)||!Number.isFinite(x)||!Number.isFinite(y)||!zones.includes(z)||(value===2)!==zones.slice(0,3).includes(z)||(assist!==null&&(typeof assist!=="string"||!made))){group.bad=true;qa.invalidShotRows++;continue;}group.rows.push(a);
  }
  for(const {g,t,rows,bad} of grouped.values()){
   if(bad){qa.quarantinedShotGames++;continue;}if(!rows.length)continue;
   const p=record(id,t);if(!p.shots){p.shots={games:new Set(),fga:0,fgm:0,three_pa:0,three_pm:0,zones:Object.fromEntries(zones.map(z=>[z,{attempts:0,makes:0}])),assisted_makes:0};qa.shotKeys++;}
   p.shots.games.add(g);for(const a of rows){const [, , ,value,made,,,assist,z]=a;const s=p.shots;s.fga++;s.fgm+=made;if(value===3){s.three_pa++;s.three_pm+=made;}s.zones[z].attempts++;s.zones[z].makes+=made;if(assist!==null)s.assisted_makes++;qa.acceptedShots++;}
  }
 }
 function sideValid(s){if(!s||!Number.isFinite(s.minutes)||s.minutes<0||!s.off||!s.def)return false;for(const v of [s.off,s.def]){for(const k of ["fga","fgm","twoA","twoM","threeA","threeM","fta","ftm","oreb","dreb","tov"])if(!count(v[k]))return false;if(v.fgm>v.fga||v.twoM>v.twoA||v.threeM>v.threeA||v.ftm>v.fta||v.fga!==v.twoA+v.threeA||v.fgm!==v.twoM+v.threeM)return false;for(const z of ["rim","paint","mid","corner","above","deep"]){const a=v[z+"A"],m=v[z+"M"];if(a!==undefined&&!count(a)||m!==undefined&&!count(m)||m!==undefined&&(a===undefined||m>a))return false;}}return true;}
 function rawSide(s){const v=s.def;return {minutes:s.minutes,opponent_fga:v.fga,opponent_fgm:v.fgm,opponent_rim_a:v.rimA??null,opponent_rim_m:v.rimM??null,opponent_tov:v.tov,team_oreb:s.off.oreb,team_dreb:s.off.dreb,opponent_oreb:v.oreb,opponent_dreb:v.dreb};}
 for(const [id,s] of Object.entries(onoff.players)){qa.onoffPlayers++;if(!s||!Array.isArray(s.teamIds)||s.teamIds.length!==1||!idx.get(id)?.has(String(s.teamIds[0]))||!count(s.games)||!s.games||!Number.isFinite(s.verifiedBoxMinutes)||s.verifiedBoxMinutes<0||!sideValid(s.on)||!sideValid(s.off)){qa.onoffRejected++;continue;}const p=record(id,String(s.teamIds[0]));p.onoff={games:s.games,verifiedBoxMinutes:s.verifiedBoxMinutes,on:rawSide(s.on),off:rawSide(s.off),interpretation:"descriptive_unadjusted"};qa.onoffKeys++;}
 for(const [id,s] of Object.entries(positions.players)){qa.positionPlayers++;const team=idx.get(id);if(!team||team.size!==1||!Array.isArray(s)||s.length!==5||!Array.isArray(s[0])||s[0].length!==5||s[0].some(x=>!Number.isFinite(x)||x<0)||!Number.isFinite(s[1])||s[1]<=0||Math.abs(s[0].reduce((a,b)=>a+b,0)-s[1])>.002||!Number.isFinite(s[2])||s[2]<0||!count(s[3])||!s[3]){qa.positionRejected++;continue;}const t=[...team][0],p=out.get(season+":"+id+":"+t);if(!p?.onoff||Math.abs(p.onoff.on.minutes-s[1])>.002||p.onoff.games!==s[3]){qa.positionRejected++;continue;}p.positions={minutes:s[0],total:s[1],verifiedBoxMinutes:s[2],games:s[3],interpretation:"heuristic_role_not_tracking"};qa.positionKeys++;}
 const rows=[...out.values()].map(p=>{if(p.shots){const s=p.shots;const rim=s.zones.Rim,paint=s.zones["Short Paint"],mid=s.zones.Midrange;s.games=s.games.size;s.rim_fg_pct=rate(rim.makes,rim.attempts);s.rim_attempt_share=rate(rim.attempts,s.fga);s.midrange_makes=paint.makes+mid.makes;s.midrange_attempts=paint.attempts+mid.attempts;s.midrange_fg_pct=rate(s.midrange_makes,s.midrange_attempts);s.three_pct=rate(s.three_pm,s.three_pa);s.assisted_make_share=rate(s.assisted_makes,s.fgm);}return p;});
 return {rows,qa};
}

function selfTest(){
 const season=2027,manifest={schemaVersion:1,season,available:true,modulo:128,gamesInSource:2,gamesVerified:1,sampleIsPartial:true},m={shots:manifest,onoff:manifest,positions:manifest},r={rosterSeason:season,teams:{1:"A"},players:[["128","X","1"]]},base={schemaVersion:1,season,shard:0,modulo:128,players:{}},fields=["gameId","teamId","opponentId","shotValue","made","courtX","courtY","assistId","zone"];
 const shot=(list)=>({...base,fields,players:{128:list}});
 const a=["g","1","2",2,1,0,0,null,"Short Paint"],b=["g","1","2",2,0,0,0,null,"Midrange"],c=["g","1","2",3,1,0,0,"129","Corner 3"];
 const x=extractPBP(shot([a,b,c]),base,base,m,r,0);if(x.rows[0].shots.midrange_attempts!==2||x.rows[0].shots.midrange_fg_pct!==.5||x.rows[0].shots.rim_fg_pct!==null||x.rows[0].shots.three_pct!==1)throw Error("zone test");
 if(extractPBP(shot([a,["g","1","2",3,0,0,0,null,"Rim"]]),base,base,m,r,0).rows.length!==0)throw Error("game quarantine test");
 if(extractPBP(shot([["g","2","1",2,1,0,0,null,"Rim"]]),base,base,m,r,0).rows.length!==0)throw Error("DI/team gating test");
 let failed=false;try{extractPBP({...shot([a]),season:2026},base,base,m,r,0)}catch{failed=true}if(!failed)throw Error("season gate");
 return "4 synthetic assertions passed";
}
if(require.main===module){const fs=require('node:fs'),path=require('node:path');const [root,rosterFile,seasonText]=process.argv.slice(2);if(root==='--self-test')console.log(selfTest());else{if(!root||!rosterFile||!seasonText)throw Error('Usage: node pbp_extract.cjs REPO_ROOT ROSTER.json SEASON');const season=Number(seasonText),kinds=['shots','onoff','positions'],read=(k,f)=>JSON.parse(fs.readFileSync(path.join(root,'public','portal_'+k+'_'+season,f),'utf8')),m=Object.fromEntries(kinds.map(k=>[k,read(k,'manifest.json')])),r=JSON.parse(fs.readFileSync(rosterFile,'utf8'));for(const k of kinds){validateManifest(m[k],season);if(m[k].modulo!==m.shots.modulo)throw Error('Modulo disagreement');}const rows=[],qa=[];for(let i=0;i<m.shots.modulo;i++){const s=kinds.map(k=>read(k,k+'_'+String(i).padStart(3,'0')+'.json'));const x=extractPBP(...s,m,r,i);rows.push(...x.rows);qa.push({shard:i,...x.qa});}console.log(JSON.stringify({season,manifests:Object.fromEntries(kinds.map(k=>[k,validateManifest(m[k],season)])),rows,qa}));}}
module.exports={validateManifest,rosterIndex,validShard,extractPBP,selfTest};
