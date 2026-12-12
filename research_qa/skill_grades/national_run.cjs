// Read-only national skill evidence run. No production writes or publication.
'use strict';
const {execFileSync}=require('node:child_process');
const {createHash}=require('node:crypto');
const assert=require('node:assert/strict');
const PIN={season:2027,espn:'f83b6961d06270bcdd20068c131fa5a612df60ce',synergy:'e4d71d726cb5a88cef166ea96064e8c9bde6547c'};
const KINDS=['shots','onoff','positions'];
const COUNTS=['fga','fgm','three_pa','three_pm'];
const count=x=>Number.isSafeInteger(x)&&x>=0;
function readGit(root,revision,path){
  const git=(...args)=>execFileSync('git',['-C',root,...args],{maxBuffer:128*1024*1024});
  assert.match(revision,/^[0-9a-f]{40}$/); assert(!path.includes('\0'));
  const oid=git('rev-parse','--verify',revision+':'+path).toString().trim();
  const bytes=git('cat-file','blob',oid);
  const actual=createHash('sha1').update('blob '+bytes.length+'\0').update(bytes).digest('hex');
  assert.equal(actual,oid,'Blob mismatch '+path);
  return {text:new TextDecoder('utf-8',{fatal:true}).decode(bytes),oid};
}
function shotStatus(e,s){
  if(!e||!s||!COUNTS.every(k=>count(e[k])&&count(s[k])))return 'not_comparable';
  // Compare disjoint outcomes, not merely nested cumulative counts.
  function parts(x){return [x.three_pm,x.three_pa-x.three_pm,x.fgm-x.three_pm,x.fga-x.three_pa-x.fgm+x.three_pm];}
  const a=parts(e),b=parts(s);
  if([...a,...b].some(x=>!count(x)))return 'invalid_counts';
  if(b.some((x,i)=>x>a[i]))return 'outcome_conflict';
  if(count(e.gp)&&count(s.games)&&s.games>e.gp)return 'game_count_conflict';
  return b.every((x,i)=>x===a[i])?'equal':'possible_subset';
}
function summary(db){
  const buckets={},reports={},counts={},sources={espn:0,history:0,shots:0,onoff:0,positions:0,synergy:0,allThreeWithShots:0};
  let minutes=0,unknownMinutes=0,onoffGameConflict=0,onoffMinutesConflict=0;
  const newBucket=()=>({players:0,espn:0,shots:0,onoff:0,synergy:0,minutes:0,shotCoveredMinutes:0,synergyCoveredMinutes:0});
  for(const p of db.profiles){
    const e=p.espn,s=p.pbp?.shots,o=p.pbp?.onoff,ns=Object.keys(p.synergy).length;
    const m=Number.isFinite(e?.minutes)&&e.minutes>=0?e.minutes:null;
    const b=buckets[m===null?'unknown':m===0?'0':m<100?'1-99':m<300?'100-299':'300+']??=newBucket();
    b.players++;if(e){sources.espn++;b.espn++;}if(p.coverage.historyRows>0)sources.history++;
    if(s){sources.shots++;b.shots++;}if(o){sources.onoff++;b.onoff++;}if(p.pbp?.positions)sources.positions++;
    if(ns){sources.synergy++;b.synergy++;}if(e&&s&&ns)sources.allThreeWithShots++;
    if(m===null)unknownMinutes++;else {minutes+=m;b.minutes+=m;if(s)b.shotCoveredMinutes+=m;if(ns)b.synergyCoveredMinutes+=m;}
    const status=shotStatus(e,s);counts[status]=(counts[status]||0)+1;
    if(o&&e){if(count(e.gp)&&o.games>e.gp)onoffGameConflict++;if(m!==null&&o.verifiedBoxMinutes>m+1)onoffMinutesConflict++;}
    for(const [name,r] of Object.entries(p.synergy)){
      const q=reports[name]??={players:0,opportunities:0,threeCountPlayers:0,threeAttempts:0,threeMakes:0,threeOutcomeExceedsESPN:0};
      q.players++;q.opportunities+=r.opportunity.count;
      const t=r.shooting.three;if(t){q.threeCountPlayers++;q.threeAttempts+=t.attempts;q.threeMakes+=t.makes;
        if(count(e?.three_pa)&&count(e?.three_pm)&&(t.makes>e.three_pm||t.attempts-t.makes>e.three_pa-e.three_pm))q.threeOutcomeExceedsESPN++;
      }
    }
  }
  return {rosterKeys:db.profiles.length,sources,minutes,unknownMinutes,buckets,shotReconciliation:counts,onoffGameConflict,onoffMinutesConflict,reports,interpretation:'Coverage means any evidence, not completeness. Possible subset is not event-level proof. Synergy differences are review flags only; source dates and definitions may differ.'};
}
function run(espnRoot,synergyRoot,modules=requireModules(),read=readGit){
  const {e,a,c,s,p,u}=modules, blobs={espn:{},synergy:{}};
  const get=(kind,path)=>{const x=read(kind==='espn'?espnRoot:synergyRoot,PIN[kind],path);blobs[kind][path]=x.oid;return x.text;};
  const season=PIN.season,roster=JSON.parse(get('espn','data/roster_2027_advanced.json'));
  const er=e.parseCSV(get('espn','data/current_player_season_stats.csv'));e.validateHeaders(er);const E=e.extract(er,roster,season);
  const idx=c.aliasIndex(roster,season,a.indexRoster,c.aliases,a.norm),S=[],synergyQA=[];
  assert.equal(a.paths.length,56);assert.equal(new Set(a.paths).size,56);
  for(const path of a.paths){const raw=get('synergy',path),audit=a.auditReport(raw,idx,season),x=s.extractReport(raw,path,idx,season,a);assert.equal(audit.rows,x.qa.rows);assert.equal(x.rows.length,x.qa.retained);S.push(...x.rows);synergyQA.push({path,audit,extraction:x.qa});}
  const m=Object.fromEntries(KINDS.map(k=>[k,JSON.parse(get('espn',`public/portal_${k}_${season}/manifest.json`))]));
  for(const k of KINDS){p.validateManifest(m[k],season);assert.equal(m[k].modulo,128);}
  const P=[],pbpQA=[];for(let i=0;i<128;i++){const shards=KINDS.map(k=>JSON.parse(get('espn',`public/portal_${k}_${season}/${k}_${String(i).padStart(3,'0')}.json`)));const x=p.extractPBP(...shards,m,roster,i);P.push(...x.rows);pbpQA.push({shard:i,...x.qa});}
  const provenance={espn:{revision:PIN.espn,scope:'full pinned'},pbp:{revision:PIN.espn,scope:'384 pinned shards'},synergy:{revision:PIN.synergy,scope:'56 pinned reports'}};
  const db=u.unify(roster,season,E.rows,P,S,provenance);
  const national=summary(db);
  return {schemaVersion:1,season,provenance,blobs,espnQA:{...E.qa,duplicate_keys_count:E.qa.duplicate_keys.length,duplicate_keys:undefined},synergyQA,pbpQA,manifests:Object.fromEntries(KINDS.map(k=>[k,p.validateManifest(m[k],season)])),unifiedQA:db.qa,national,modelReady:false,releaseReady:false,remaining:['individual alias review','source freshness for daily runs','Synergy field semantics and overlapping samples','game-level reconciliation','historical ESPN/Torvik alignment','chronological model validation']};
}
function requireModules(){return {e:require('./extract.cjs'),a:require('./synergy_audit.cjs'),c:require('./team_aliases.cjs'),s:require('./synergy_extract.cjs'),p:require('./pbp_extract.cjs'),u:require('./unify.cjs')};}
function selfTest(){
  const e={fga:20,fgm:10,three_pa:10,three_pm:5,gp:4};
  assert.equal(shotStatus(e,{...e,games:4}),'equal');
  assert.equal(shotStatus(e,{fga:10,fgm:5,three_pa:5,three_pm:3,games:2}),'possible_subset');
  assert.equal(shotStatus(e,{fga:14,fgm:6,three_pa:8,three_pm:2}),'outcome_conflict');
  assert.equal(shotStatus(e,{...e,games:5}),'game_count_conflict');
  assert.equal(shotStatus(e,{...e,three_pm:11}),'invalid_counts');
  assert.equal(shotStatus(e,null),'not_comparable');
  assert.equal(shotStatus(e,{...e,fga:0}),'invalid_counts');
  const db={profiles:[{espn:{...e,minutes:120},pbp:{shots:{...e,games:4}},synergy:{R:{opportunity:{count:10},shooting:{three:{attempts:7,makes:6}}}},coverage:{historyRows:1}},{espn:null,pbp:null,synergy:{},coverage:{historyRows:0}}]};
  const q=summary(db);assert.equal(q.sources.allThreeWithShots,1);assert.equal(q.buckets.unknown.players,1);assert.equal(q.reports.R.threeOutcomeExceedsESPN,1);assert.equal(q.unknownMinutes,1);assert.equal(q.minutes,120);
  return '12 synthetic assertions passed';
}
if(require.main===module){const [a,b]=process.argv.slice(2);if(a==='--self-test')console.log(selfTest());else{if(!a||!b)throw Error('Usage: node national_run.cjs ESPN_GIT_ROOT SYNERGY_GIT_ROOT > /tmp/skill-national-qa.json');console.log(JSON.stringify(run(a,b),null,2));}}
module.exports={run,readGit,shotStatus,summary,selfTest};
