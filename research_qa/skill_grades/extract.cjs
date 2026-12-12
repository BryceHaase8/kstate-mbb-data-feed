function parseCSV(s){
 s=s.replace(/^\uFEFF/,"").replace(/^sep=,\r?\n/,"");
 const rows=[];let row=[],field="",q=false;
 for(let i=0;i<s.length;i++){const c=s[i];if(q){if(c==='"'){if(s[i+1]==='"'){field+='"';i++;}else q=false;}else field+=c;}else if(c==='"'&&field===""){q=true;}else if(c===","){row.push(field);field="";}else if(c==="\n"){row.push(field.replace(/\r$/,""));rows.push(row);row=[];field="";}else field+=c;}
 if(q)throw Error("Unclosed CSV quote");if(field.length||row.length){row.push(field.replace(/\r$/,""));rows.push(row);}
 const h=rows.shift();if(!h||new Set(h).size!==h.length)throw Error("Invalid header");return rows.filter(r=>!(r.length===1&&!r[0])).map(r=>{if(r.length!==h.length)throw Error("CSV row width mismatch");return Object.fromEntries(h.map((k,i)=>[k,r[i]]));});
}

function validateHeaders(rows){
 if(!rows.length)throw Error("No data");
 const required=["season","athlete_id","team_id","player_name","team_name","minutes","fgm","fga","two_pm","two_pa","three_pm","three_pa","ftm","fta","ast","tov","oreb","dreb","blk","stl","gp"];
 for(const k of required)if(!Object.hasOwn(rows[0],k))throw Error("Missing column: "+k);
}

function extract(rows, roster, season) {
 if(!Number.isInteger(season)||roster.rosterSeason!==season||!Array.isArray(roster.players)||!roster.teams)throw Error("Roster season/schema mismatch");
 const rosterKeys=new Set(), athleteIds=new Set();
 for(const p of roster.players){if(!Array.isArray(p)||p.length<3||!p[0]||!Object.hasOwn(roster.teams,String(p[2])))throw Error("Invalid DI roster row");rosterKeys.add(`${p[0]}:${p[2]}`);athleteIds.add(String(p[0]));}
 const fields=["fgm","fga","two_pm","two_pa","three_pm","three_pa","ftm","fta","ast","tov","oreb","dreb","blk","stl","gp"];
 const number=(x)=>x===null||x===undefined||String(x).trim()===""||String(x).trim()==="NA"?null:Number(x);
 const count=(x)=>{const n=number(x);return Number.isSafeInteger(n)&&n>=0?n:null;};
 const rate=(a,b,m=1)=>a!==null&&b!==null&&b>0?a/b*m:null;
 const output=[],seen=new Set(),duplicates=new Set(),issues={},quarantined=[];
 const issue=(s)=>{issues[s]=(issues[s]||0)+1;};
 for(const r of rows){
  const yr=Number(r.season),id=String(r.athlete_id??""),team=String(r.team_id??"");
  if(!Number.isInteger(yr)||yr>season||!id||!team){issue("invalid_identity");continue;}
  if(!athleteIds.has(id)|| (yr===season&&!rosterKeys.has(`${id}:${team}`))){issue("outside_current_DI_roster");continue;}
  const key=`${yr}:${id}:${team}`;
  if(seen.has(key)){duplicates.add(key);issue("duplicate_key");continue;}seen.add(key);
  const n=Object.fromEntries(fields.map(f=>[f,count(r[f])]));
  let minutes=number(r.minutes);if(minutes===null||!Number.isFinite(minutes)||minutes<0){minutes=null;issue("invalid_minutes");}
  for(const f of fields)if(n[f]===null)issue("missing_or_invalid_"+f);
  for(const [m,a] of [["fgm","fga"],["two_pm","two_pa"],["three_pm","three_pa"],["ftm","fta"]]){
   if(n[m]!==null&&n[a]!==null&&n[m]>n[a]){n[m]=null;n[a]=null;issue("invalid_"+m+"_gt_"+a);}
  }
  for(const [total,a,b] of [["fgm","two_pm","three_pm"],["fga","two_pa","three_pa"]]){
   if([n[total],n[a],n[b]].every(x=>x!==null)&&n[total]!==n[a]+n[b]){n[total]=null;n[a]=null;n[b]=null;issue("inconsistent_"+total+"_split");}
  }
  output.push({key,season:yr,athlete_id:id,team_id:team,player_name:r.player_name,team_name:r.team_name,minutes,...n,three_pct:rate(n.three_pm,n.three_pa),ft_pct:rate(n.ftm,n.fta),three_attempt_share:rate(n.three_pa,n.fga),three_pa_per40:rate(n.three_pa,minutes,40),oreb_per40:rate(n.oreb,minutes,40),dreb_per40:rate(n.dreb,minutes,40),ast_per40:rate(n.ast,minutes,40),tov_per40:rate(n.tov,minutes,40),blk_per40:rate(n.blk,minutes,40),stl_per40:rate(n.stl,minutes,40)});
 }
 const clean=output.filter(x=>!duplicates.has(x.key));
 const current=clean.filter(x=>x.season===season),covered=new Set(current.map(x=>`${x.athlete_id}:${x.team_id}`));
 for(const k of duplicates)quarantined.push(k);
 return {rows:clean,qa:{season,roster_keys:rosterKeys.size,roster_athletes:athleteIds.size,current_rows:current.length,missing_current_roster_keys:rosterKeys.size-covered.size,history_rows:clean.length-current.length,issues,duplicate_keys:quarantined}};
}

function runTests(){
 const check=(v,msg)=>{if(!v)throw Error(msg);};
 const roster={rosterSeason:2027,teams:{"1":"A","2":"B"},players:[["10","A","1"],["11","B","2"]]};
 const row={season:"2027",athlete_id:"10",team_id:"1",player_name:"A",team_name:"A",minutes:"100",fgm:"15",fga:"30",two_pm:"10",two_pa:"20",three_pm:"5",three_pa:"10",ftm:"0",fta:"0",ast:"7",tov:"2",oreb:"3",dreb:"4",blk:"1",stl:"2",gp:"5"};
 const r=extract([row,{...row,season:"2026",team_id:"2"},{...row,athlete_id:"999"},{...row,team_id:"2"}],roster,2027);
 check(r.rows.length===2,"roster gating/history");check(r.rows[0].three_pct===.5&&r.rows[0].ft_pct===null,"zero opportunities");check(r.qa.missing_current_roster_keys===1,"missing roster coverage");
 check(extract([row,row],roster,2027).rows.length===0,"duplicate quarantine");
 check(extract([{...row,three_pm:"11"}],roster,2027).rows[0].three_pct===null,"invalid counts");
 check(extract([{...row,three_pa:"NA"}],roster,2027).rows[0].three_pct===null,"missing not zero");
 check(extract([{...row,fga:"40"}],roster,2027).rows[0].three_attempt_share===null,"inconsistent split");
 check(parseCSV('a,b\n"hello, world","a""b"\n')[0].b==='a"b',"CSV quotes");
 let mismatch=false;try{extract([row],roster,2026);}catch{mismatch=true;}check(mismatch,"season guard");
 return "8 synthetic assertions passed";
}

// Read-only inputs. Output goes to stdout; no repository or public-file writes.
if (require.main === module) {
  const fs = require("node:fs");
  const [statsPath, rosterPath, seasonText] = process.argv.slice(2);
  if (statsPath === "--self-test") { console.log(runTests()); }
  else {
    if (!statsPath || !rosterPath || !seasonText) throw Error("Usage: node extract.cjs STATS.csv ROSTER.json SEASON");
    const rows = parseCSV(fs.readFileSync(statsPath, "utf8"));
    validateHeaders(rows);
    console.log(JSON.stringify(extract(rows, JSON.parse(fs.readFileSync(rosterPath, "utf8")), Number(seasonText))));
  }
}
module.exports = {parseCSV, validateHeaders, extract, runTests};
