'use strict';
// Offline public ESPN feed builder. Run in a checkout of kstate-mbb-data-feed.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const parseBox=require('./espn-box.cjs'),createRates=require('./rate-core.cjs');
const fields=['gp','minutes','fga','fgm','fta','tov','ast','oreb','dreb','pf'];
const fingerprint=r=>JSON.stringify(fields.map(k=>r[k]??null));
const rateKeys=['usage','astPct','orebPct','drebPct'];
function shotSummary(rows,manifest,id){
 if(!rows?.length)return null;
 assert(rows.every(r=>Array.isArray(r)&&r.length===9&&[0,1].includes(r[4])),'invalid shot row');
 const names=['Rim','Short Paint','Midrange'],counts=names.map(n=>rows.filter(r=>r[8]===n));
 return [rows.length,...counts.flatMap(a=>[a.length,a.filter(r=>r[4]===1).length]),!!manifest.sampleIsPartial||!manifest.complete||!!manifest.playerCoverageFlags?.[id]];
}
async function build({factual,onoff,shots,shotManifest,logs,snapshot,box}){
 const keys=[...rateKeys,'pf30'],data={season:2027,metricNames:keys};
 const w={PORTAL_RESEARCH_FEED:factual,PortalOnOff:{getPlayer:async id=>onoff[id]},PortalGamesESPN:{gameSummary:parseBox}};
 const core=createRates(w),records={};let eligible=0,covered=0,full=0,partial=0,estimated=0,shotCount=0;
 const members=Object.entries(factual.players).flatMap(([id,p])=>{const r=(p.seasons||[]).find(r=>Number(r.season)===2027)||(Number(p.latest?.season)===2027?p.latest:null);return r&&Number(r.gp)>0&&/^\d+$/.test(id)&&/^\d+$/.test(String(r.teamId))?[[id,r]]:[];});
 let cursor=0;
 async function worker(){while(cursor<members.length){const [id,r]=members[cursor++];const minutes=r.minutes==null?Number(r.gp)*Number(r.mpg||0):Number(r.minutes);const pf=r.pf==null||!(minutes>0)?null:30*Number(r.pf)/minutes;
 const p={espnAthleteId:id},e=[null,null,null,Number(r.gp),minutes,[null,null,null,null,pf]];
 let result=await core.resolveAdvancedEntry(p,data,e,false,{logs,snapshot,box});result=await core.withBoxFallback(p,data,result,{logs,snapshot,box});
 const rates=result[5].slice(0,4),shot=shotSummary(shots[id],shotManifest,id);assert(rates.every(v=>v===null||Number.isFinite(v)&&v>=0&&v<=100));
 if(minutes>0){eligible++;if(rates.every(Number.isFinite))covered++;}if(result._advancedSample){if(result._advancedSample.partial)partial++;else full++;}if(result._boxFallback?.keys?.length)estimated++;if(shot)shotCount++;
 records[id+':'+r.teamId]=[fingerprint(r),rates,result._advancedSample||null,result._boxFallback||null,shot];
 }}
 await Promise.all(Array.from({length:8},worker));
 return {schemaVersion:1,season:2027,method:'portal-profile-rates-20261221-v1',generatedAt:new Date().toISOString(),factualGeneratedAt:factual.generatedAt||null,count:members.length,coverage:{eligible,allRates:covered,full,partial,estimated,shotCount},players:records};
}
async function run(root,out,cacheDir){
 const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),'utf8'));
 const factual=read('public/portal_factual_data.json'),onoff={},shots={},logShards=[];
 const shotManifest=read('public/portal_shots_2027/manifest.json'),onManifest=read('public/portal_onoff_2027/manifest.json');
 assert(shotManifest.available&&onManifest.available&&[shotManifest,onManifest].every(m=>m.schemaVersion===1&&m.season===2027&&m.modulo===128));
 const shotFields='gameId,teamId,opponentId,shotValue,made,courtX,courtY,assistId,zone';
 for(let i=0;i<128;i++){const shard=String(i).padStart(3,'0');for(const [dir,prefix,target] of [['portal_onoff_2027','onoff',onoff],['portal_shots_2027','shots',shots],['portal_game_logs_2027','games',null]]){
  const d=read('public/'+dir+'/'+prefix+'_'+shard+'.json');assert(d.schemaVersion===1&&d.season===2027&&d.modulo===128&&d.shard===i&&d.players);assert(Object.keys(d.players).every(id=>/^\d+$/.test(id)&&Number(id)%128===i));if(prefix==='shots')assert(d.fields.join(',')===shotFields);if(target)Object.assign(target,d.players);else {assert(d.fields.length===25);logShards[i]=d;}
 }}
 fs.mkdirSync(cacheDir,{recursive:true});const snapCache=new Map(),boxCache=new Map();let active=0,queue=[],attempted=0,failed=0;
 function limit(task){return new Promise((resolve,reject)=>{queue.push({task,resolve,reject});pump();});}
 function pump(){while(active<8&&queue.length){const {task,resolve,reject}=queue.shift();active++;Promise.resolve().then(task).then(resolve,reject).finally(()=>{active--;pump();});}}
 function snapshot(id){if(!/^\d{8,11}$/.test(id))return null;if(!snapCache.has(id)){let result=null;try{const d=read('data/advanced_2027_verified_games/'+id+'.json');if(d.schemaVersion===1&&d.season===2027&&String(d.gameId)===id&&d.qa?.lineupVerified===true&&d.lineup){result={lineup:Object.fromEntries(Object.entries(d.lineup).map(([id,p])=>[id,{boxMinutes:p.boxMinutes,stats:{on:{minutes:p.stats?.on?.minutes}}}]))};}}catch(e){if(e.code!=='ENOENT')throw e;}snapCache.set(id,result);}return snapCache.get(id);}
 function box(id){if(!/^\d{8,11}$/.test(id))return null;if(!boxCache.has(id))boxCache.set(id,limit(async()=>{const file=path.join(cacheDir,id+'.json');try{const d=JSON.parse(fs.readFileSync(file));if(d.gameId===id&&d.home&&d.away&&/^final/i.test(d.status))return d;}catch(e){if(e.code!=='ENOENT')console.warn('Ignoring invalid cached box',id);}
 attempted++;for(let i=0;i<2;i++)try{const res=await fetch('https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/summary?event='+id,{signal:AbortSignal.timeout(12000)});if(!res.ok)throw Error('HTTP '+res.status);const raw=await res.json(),comp=raw?.header?.competitions?.[0];if(String(comp?.id||raw?.header?.id||'')!==id||comp?.status?.type?.completed!==true)throw Error('Not final matching game');const d=parseBox(raw,id);if(!d.home||!d.away||!d.completeBox)throw Error('Incomplete box');const compact={gameId:id,status:'Final',home:d.home,away:d.away};fs.writeFileSync(file,JSON.stringify(compact));return compact;}catch(e){if(i===0)await new Promise(r=>setTimeout(r,400));}failed++;return null;
 }));return boxCache.get(id);}
 const result=await build({factual,onoff,shots,shotManifest,logs:id=>logShards[Number(id)%128],snapshot,box});
 assert(result.count>=4000&&result.count===Object.keys(result.players).length,'incomplete national population');assert(result.coverage.allRates>=.85*result.coverage.eligible,'rate coverage below release gate');assert(attempted===0||failed/attempted<=.10,'box request failure rate too high');assert(result.coverage.shotCount>=.90*Number(shotManifest.playersWithShots),'shot coverage regression');
 result.coverage.boxRequests=attempted;result.coverage.boxFailures=failed;fs.mkdirSync(path.dirname(out),{recursive:true});fs.writeFileSync(out,JSON.stringify(result)+'\n');console.log(JSON.stringify({count:result.count,coverage:result.coverage,bytes:fs.statSync(out).size}));
}
module.exports={build,run,fingerprint,shotSummary};if(require.main===module)run(process.argv[2]||'.',process.argv[3]||'public/player_table_inputs_2027.json',process.argv[4]||'.cache/player-table-boxes').catch(e=>{console.error(e);process.exitCode=1;});
