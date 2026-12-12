// Research-only join. Distinguishes missing observations from zeros; no grade publication.
function unify(roster,season,espn,pbp,synergy,provenance){
 if(roster.rosterSeason!==season||!Array.isArray(roster.players)||!roster.teams)throw Error("Roster schema/season mismatch");
 if(!Number.isInteger(season)||!provenance||!["espn","pbp","synergy"].every(k=>typeof provenance[k]?.revision==="string"&&typeof provenance[k]?.scope==="string"))throw Error("Missing source provenance");
 const profiles=new Map(),byAthlete=new Map(),qa={rosterKeys:0,espnCurrent:0,espnHistorical:0,pbp:0,synergyReportRows:0,synergyPlayers:0,allThree:0,shotBoxCompared:0,shotBoxExceeds:0,shotBoxExact:0,shotBoxPartial:0,shotBoxUnavailable:0,missingAll:0};
 for(const p of roster.players){const id=String(p[0]),team=String(p[2]),key=season+":"+id+":"+team;if(!/^\d+$/.test(id)||!Object.hasOwn(roster.teams,team))throw Error("Invalid DI roster key");if(profiles.has(key))throw Error("Duplicate roster key");profiles.set(key,{key,season,athlete_id:id,team_id:team,espn:null,pbp:null,synergy:{},coverage:{}});if(!byAthlete.has(id))byAthlete.set(id,[]);}
 const seen=new Set();function validate(r,source){const key=r.season+":"+r.athlete_id+":"+r.team_id;if(r.key!==key||typeof r.athlete_id!=="string"||typeof r.team_id!=="string")throw Error("Invalid source key: "+source);return key;}
 for(const r of espn){const k=validate(r,"espn");if(seen.has(k))throw Error("Duplicate ESPN key");seen.add(k);if(r.season===season){const p=profiles.get(k);if(!p)throw Error("Non-roster current ESPN key");p.espn=r;qa.espnCurrent++;}else{if(!Number.isInteger(r.season)||r.season>=season||!byAthlete.has(r.athlete_id))throw Error("Invalid historical key");byAthlete.get(r.athlete_id).push(r);qa.espnHistorical++;}}
 seen.clear();for(const r of pbp){const k=validate(r,"pbp");if(r.season!==season||!profiles.has(k)||seen.has(k))throw Error("PBP key/season or duplicate");seen.add(k);profiles.get(k).pbp=r;qa.pbp++;}
 seen.clear();for(const r of synergy){const k=validate(r,"synergy");if(r.season!==season||!profiles.has(k)||typeof r.report!=="string"||!r.report||seen.has(k+"|"+r.report))throw Error("Synergy key/season/report or duplicate");seen.add(k+"|"+r.report);Object.defineProperty(profiles.get(k).synergy,r.report,{value:r,enumerable:true});qa.synergyReportRows++;}
 for(const p of profiles.values()){
  const e=p.espn,s=p.pbp?.shots,ns=Object.keys(p.synergy).length;const hist=byAthlete.get(p.athlete_id);
  p.coverage={espn:e?"present":"not_observed",pbpShots:s?"present":"not_observed",pbpOnOff:p.pbp?.onoff?"present":"not_observed",pbpPositions:p.pbp?.positions?"present":"not_observed",synergyReports:ns,historyRows:hist.length,shotBoxComparison:"not_comparable"};
  if(ns)qa.synergyPlayers++;if(e&&p.pbp&&ns)qa.allThree++;if(!e&&!p.pbp&&!ns)qa.missingAll++;
  if(s&&e&&["fga","fgm","three_pa","three_pm"].every(k=>Number.isSafeInteger(e[k])&&e[k]>=0&&Number.isSafeInteger(s[k])&&s[k]>=0)){
   qa.shotBoxCompared++;const ks=["fga","fgm","three_pa","three_pm"];const exceed=ks.some(k=>s[k]>e[k]);const exact=ks.every(k=>s[k]===e[k]);p.coverage.shotBoxComparison=exceed?"pbp_exceeds_espn_review":exact?"season_totals_equal":"pbp_subset_of_espn";if(exceed)qa.shotBoxExceeds++;else if(exact)qa.shotBoxExact++;else qa.shotBoxPartial++;p.coverage.shotAttemptCoverage=e.fga>0&&!exceed?s.fga/e.fga:null;
  }else qa.shotBoxUnavailable++;
 }
 qa.rosterKeys=profiles.size;
 return {schemaVersion:1,season,provenance,qa,profiles:[...profiles.values()],history:[...byAthlete.entries()].filter(([id,rs])=>rs.length).map(([athlete_id,rows])=>({athlete_id,rows:rows.sort((a,b)=>a.season-b.season||a.team_id.localeCompare(b.team_id))})),modelReady:false};
}
function selfTest(){
 const roster={rosterSeason:2027,teams:{1:"A"},players:[["1","A","1"],["2","B","1"]]},p=Object.fromEntries(["espn","pbp","synergy"].map(k=>[k,{revision:"test",scope:"sample"}])),e={key:"2027:1:1",season:2027,athlete_id:"1",team_id:"1",fga:10,fgm:5,three_pa:2,three_pm:1},b={key:e.key,season:2027,athlete_id:"1",team_id:"1",shots:{fga:8,fgm:4,three_pa:2,three_pm:1}},s={key:e.key,season:2027,athlete_id:"1",team_id:"1",report:"test"};
 const r=unify(roster,2027,[e,{...e,key:"2026:1:9",season:2026,team_id:"9"}],[b],[s],p);
 if(r.qa.allThree!==1||r.profiles.length!==2||r.qa.espnHistorical!==1||r.profiles[1].espn!==null||r.profiles[0].coverage.shotAttemptCoverage!==.8)throw Error("merge/missing/history");
 if(unify(roster,2027,[e],[{...b,shots:{...b.shots,fga:11}}],[s],p).qa.shotBoxExceeds!==1)throw Error("exceeds flag");
 let failed=0;for(const args of [[[e,e],[b],[s]],[[e],[b],[s,s]],[[e],[{...b,team_id:"2"}],[s]]]){try{unify(roster,2027,...args,p)}catch{failed++}}if(failed!==3)throw Error("duplicate and key gates");
 return "5 synthetic assertions passed";
}
if(require.main===module){const fs=require('node:fs');const [r,e,p,s,meta]=process.argv.slice(2);if(r==='--self-test')console.log(selfTest());else{if(!meta)throw Error('Usage: node unify.cjs ROSTER.json ESPN.json PBP.json SYNERGY.json PROVENANCE.json');const read=x=>JSON.parse(fs.readFileSync(x,'utf8')),roster=read(r),espn=read(e),pbp=read(p),synergy=read(s);if(espn.qa?.season!==roster.rosterSeason||pbp.season!==roster.rosterSeason||synergy.season!==roster.rosterSeason)throw Error('Input season mismatch');console.log(JSON.stringify(unify(roster,roster.rosterSeason,espn.rows,pbp.rows,synergy.rows,read(meta))));}}
module.exports={unify,selfTest};
