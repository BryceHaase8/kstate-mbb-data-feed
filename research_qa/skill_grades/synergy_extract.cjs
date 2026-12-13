// Research only. No grades. Output is local/stdout; never commit player-level output.
function extractReport(csv,path,idx,season,audit,options={}){
 const {headers,rows}=audit.parse(csv);
 const family=path.split("/").slice(0,-1).join("/");
 const denom=family.includes("Play Types")?"Poss":family.includes("3PT Contest")||family.includes("Shot Creation")?"Total Shots":family.includes("Ball Screen")?"Total Picks":family==="Player Offense/Drives"?"Total Drives":family==="Player Offense/Post Ups"?"Total Posts":family.startsWith("Player Defense/")?"Total Chances":null;
 if(!denom||!headers.includes(denom)||!headers.includes("Player")||!headers.includes("Team"))throw Error("Unexpected report schema: "+path);
 const canon=s=>s.toLowerCase().replace(/\s/g,""),cols=new Map(headers.map(h=>[canon(h),h]));if(cols.size!==headers.length)throw Error("Duplicate normalized columns");
 const num=x=>x===undefined||x===null||String(x).trim()===""||/^(NA|N\/A|--|-)$/i.test(String(x).trim())?null:Number(x);
 const isCount=x=>Number.isSafeInteger(x)&&x>=0;
 const identity=r=>{const m=idx.get(audit.norm(r.Team)+":"+audit.norm(r.Player));return m?.size===1?[...m.values()][0]:null;};
 const ids=new Map(),raw=new Map();for(const r of rows){const key=audit.norm(r.Team)+":"+audit.norm(r.Player);raw.set(key,(raw.get(key)||0)+1);const id=identity(r);if(id){const k=id.athlete_id+":"+id.team_id;ids.set(k,(ids.get(k)||0)+1);}}
 const out=[],qa={rows:rows.length,retained:0,unresolved:0,duplicate:0,missingOpportunity:0,invalidOpportunity:0,invalidFields:0,rowsWithInvalidFields:0,excludedFields:headers.filter(h=>/Percentile|^Rank$|^Jersey #$|^SSQ$|^SSM$/i.test(h))};
 for(const r of rows){
  const id=identity(r);if(!id){qa.unresolved++;continue;}
  if(raw.get(audit.norm(r.Team)+":"+audit.norm(r.Player))>1||ids.get(id.athlete_id+":"+id.team_id)>1){qa.duplicate++;continue;}
  const d=num(r[denom]);if(d===null||d===0){qa.missingOpportunity++;continue;}if(!isCount(d)){qa.invalidOpportunity++;continue;}
  let bad=false;const invalid=()=>{qa.invalidFields++;bad=true;};
  const shooting={};
  for(const [label,p] of [["all",""],["two","2 "],["three","3 "]]){
   const get=k=>num(r[cols.get(canon(p+k))]);let m=get("FG Made");const a=get("FG Att"),miss=get("FG Miss"),pct=get("FG%");
   // Opt in only for the selection study. Never infer zero from a blank alone.
   if(options.proveZeroThree&&family==="Player Offense/3PT Contest"&&label==="three"&&m===null&&a>0&&
      String(r[cols.get(canon("3 FG Made"))]??"").trim()===""){
    const field=k=>num(r[cols.get(canon(k))]);
    const total=field("FG Att"),missed=field("FG Miss"),made=field("FG Made");
    const allMissed=missed===total&&(made===null||made===0);
    const twoOnly=shooting.two&&made===shooting.two.makes&&total===a+shooting.two.attempts&&missed===total-made;
    if(isCount(total)&&a<=total&&(allMissed||twoOnly))m=0;
   }
   if([m,a,miss].some(n=>n!==null&&!isCount(n))||m!==null&&a!==null&&m>a||miss!==null&&a!==null&&miss>a||m!==null&&a!==null&&miss!==null&&m+miss!==a||pct!==null&&(!Number.isFinite(pct)||pct<0||pct>100)||a>0&&m!==null&&pct!==null&&Math.abs(100*m/a-pct)>.051){invalid();continue;}
   if(a!==null&&m!==null)shooting[label]={makes:m,attempts:a,misses:miss,conversion:a>0?m/a:null};
  }
  if(shooting.all&&shooting.two&&shooting.three&&(shooting.all.makes!==shooting.two.makes+shooting.three.makes||shooting.all.attempts!==shooting.two.attempts+shooting.three.attempts)){invalid();}
  const rates={};for(const h of headers){if(/Percentile/i.test(h)||/FG%|eFG%|SSQ|SSM/i.test(h))continue;const x=num(r[h]);if(x===null)continue;
   if((options.includeTouch&&h==="%Time Touch")||/ Freq$| %Time$|^%Time$|^%SF$|^%BLK$|^TO%$|^%FT$|^Score%$|^2 FG Rate$|^3 FG Rate$|^3PA\/FGA$/i.test(h)){if(!Number.isFinite(x)||x<0||x>100)invalid();else rates[h]={value:x,unit:"reported_percentage",denominator:null};}
   else if(/ PPC$|^PPP$|^PPS$|^FTA\/FGA$/i.test(h)){if(!Number.isFinite(x)||x<0)invalid();else rates[h]={value:x,unit:"reported_rate",denominator:null};}
  }
  if(bad){qa.rowsWithInvalidFields++;continue;}
  out.push({key:season+":"+id.athlete_id+":"+id.team_id,season,...id,report:path,opportunity:{field:denom,count:d},shooting,rates,evidenceGroup:family,overlapPolicy:"do_not_sum_across_reports",defensiveAttribution:family.startsWith("Player Defense/")?"descriptive":null});qa.retained++;
 }
 return {rows:out,qa};
}
function selfTest(audit){
 const idx=audit.indexRoster({rosterSeason:2027,teams:{1:"A"},players:[["10","X","1"],["11","Y","1"]]},2027);
 const p="Player Offense/Shot Creation/Assisted.csv",h="Player,Team,Total Shots,FG Made,FG Att,FG Miss,FG%,3 FG Made,3 FG Att,3 FG Miss,3 FG%,%Time,SSQ,Rank";
 const test=body=>extractReport(h+"\n"+body,p,idx,2027,audit);
 const row="X,A,10,5,10,5,50,2,4,2,50,25,1.2,1";
 let r=test(row);if(r.rows.length!==1||r.rows[0].shooting.three.conversion!==.5||r.rows[0].rates["%Time"].denominator!==null||r.rows[0].rates.SSQ)throw Error("counts and rate policy");
 if(test(row+"\n"+row).rows.length!==0)throw Error("duplicate quarantine");
 if(test(row.replace("X,A,10","X,A,0")).rows.length!==0)throw Error("zero exposure");
 if(test(row.replace("5,10,5,50","5,10,4,50")).rows.length!==0)throw Error("arithmetic quarantine");
 if(test(row.replace("X,A","Z,A")).rows.length!==0)throw Error("unmatched identity");
 if(test("Y,A,10,0,0,0,,0,0,0,,0,,2").rows[0].shooting.three.conversion!==null)throw Error("zero attempt conversion");
 return "6 synthetic assertions passed";
}
if(require.main===module){const fs=require('node:fs'),path=require('node:path'),a=require('./synergy_audit.cjs'),c=require('./team_aliases.cjs');const [root,rosterFile,seasonText]=process.argv.slice(2);if(root==='--self-test')console.log(selfTest(a));else{if(!root||!rosterFile||!seasonText)throw Error('Usage: node synergy_extract.cjs SYNERGY_ROOT ROSTER.json SEASON');const season=Number(seasonText);if(season!==2027)throw Error('School alias crosswalk requires season review');const idx=c.aliasIndex(JSON.parse(fs.readFileSync(rosterFile,'utf8')),season,a.indexRoster,c.aliases,a.norm),rows=[],qa=[];for(const p of a.paths){const x=extractReport(fs.readFileSync(path.join(root,p),'utf8'),p,idx,season,a);rows.push(...x.rows);qa.push({path:p,...x.qa});}console.log(JSON.stringify({season,rows,qa}));}}
module.exports={extractReport,selfTest};
