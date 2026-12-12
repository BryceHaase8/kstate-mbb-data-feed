// DI-only, research QA only. No published output or raw data writes.
function parse(s){
 s=s.replace(/^\uFEFF/,"").replace(/^sep=,\r?\n/,"");
 let rows=[],r=[],f="",q=false;
 for(let i=0;i<s.length;i++){let c=s[i];if(q){if(c==='"'){if(s[i+1]==='"'){f+='"';i++;}else q=false;}else f+=c;}else if(c==='"'&&f==="")q=true;else if(c===","){r.push(f);f="";}else if(c==="\n"){r.push(f.replace(/\r$/,""));rows.push(r);r=[];f="";}else f+=c;}
 if(q)throw Error("Unclosed quote");if(f.length||r.length){r.push(f.replace(/\r$/,""));rows.push(r);}
 const h=rows.shift();if(!h||new Set(h).size!==h.length)throw Error("Invalid headers");
 return {headers:h,rows:rows.filter(x=>!(x.length===1&&!x[0])).map(x=>{if(x.length!==h.length)throw Error("Row width mismatch");return Object.fromEntries(h.map((k,i)=>[k,x[i]]));})};
}

function norm(x){return String(x??"").normalize("NFKD").replace(/[\u0300-\u036f]/g,"").toLowerCase().replace(/[^a-z0-9]/g,"");}

function indexRoster(roster,season){
 if(roster.rosterSeason!==season||!Array.isArray(roster.players)||!roster.teams)throw Error("Roster season/schema mismatch");
 const m=new Map();
 for(const p of roster.players){if(!p[0]||!p[1]||!roster.teams[p[2]])throw Error("Bad roster identity");const k=norm(roster.teams[p[2]])+":"+norm(p[1]);if(!m.has(k))m.set(k,new Map());m.get(k).set(String(p[0])+":"+String(p[2]),{athlete_id:String(p[0]),team_id:String(p[2])});}
 return m;
}

function auditReport(s,idx,season){
 const {headers,rows}=parse(s), canon=x=>x.toLowerCase().replace(/\s/g,""), h=new Map(headers.map(x=>[canon(x),x]));
 if(h.size!==headers.length||!h.has("player")||!h.has("team"))throw Error("Identity/schema mismatch");
 const denoms=["Total Shots","Poss","Total Picks","Total Screens","Total Drives","Total Posts","Total Chances","Total Rolls","Total Pop","Total Post Ups","Total Postups","Total Ball Screens","Total Screens Set"].filter(k=>h.has(canon(k)));
 const discovered=headers.filter(k=>/^Total /i.test(k)||k==="Poss");
 const denom=denoms.length===1?denoms[0]:null;
 const issues={},inc=k=>issues[k]=(issues[k]||0)+1;
 const numeric=x=>x===undefined||x===null||String(x).trim()===""||/^(NA|N\/A|--|-)$/i.test(String(x).trim())?null:Number(x);
 const entries=[]; const identities=new Map();const rawKeys=new Map();
 let matched=0,unmatched=0,ambiguous=0,badArithmetic=0,positive=0,zero=0,missingDenom=0,invalidDenom=0,invalidIdentity=0;
 for(const r of rows){
  const key=norm(r.Team)+":"+norm(r.Player), validKey=!!norm(r.Team)&&!!norm(r.Player);
  if(validKey)rawKeys.set(key,(rawKeys.get(key)||0)+1);else invalidIdentity++;
  const ids=validKey?idx.get(key):null;
  const id=ids?.size===1?[...ids.values()][0]:null;
  if(!ids)unmatched++;else if(!id)ambiguous++;else {matched++;let k=id.athlete_id+":"+id.team_id;identities.set(k,(identities.get(k)||0)+1);}
  const d=denom?numeric(r[h.get(canon(denom))]):null;
  if(d===null)missingDenom++;else if(!Number.isSafeInteger(d)||d<0)invalidDenom++;else if(d>0)positive++;else zero++;
  let bad=false;const flag=k=>{inc(k);bad=true;};
  const v=k=>numeric(r[h.get(canon(k))]);
  for(const p of ["","2 ","3 "]){
   const a=v(p+"FG Att"),m=v(p+"FG Made"),miss=v(p+"FG Miss"),pct=v(p+"FG%");
   for(const [k,n] of [["attempts",a],["makes",m],["misses",miss]])if(n!==null&&(!Number.isSafeInteger(n)||n<0))flag(p+k+"_invalid");
   if(a!==null&&m!==null&&m>a)flag(p+"makes_gt_attempts");
   if(a!==null&&miss!==null&&miss>a)flag(p+"misses_gt_attempts");
   if(a!==null&&m!==null&&miss!==null&&a!==m+miss)flag(p+"makes_plus_misses_ne_attempts");
   if(pct!==null&&(!Number.isFinite(pct)||pct<0||pct>100))flag(p+"pct_out_of_range");
   if(a>0&&m!==null&&pct!==null&&Math.abs(100*m/a-pct)>.051)flag(p+"pct_count_mismatch");
  }
  for(const k of ["FG Att","FG Made","FG Miss"]){const a=v(k),b=v("2 "+k),c=v("3 "+k);if([a,b,c].every(x=>x!==null)&&a!==b+c)flag(k+"_split_mismatch");}
  for(const k of headers){if(/Percentile$/i.test(k))continue;const n=numeric(r[k]);if(n!==null&&(/ Freq$/i.test(k)||/^%Time$|^%SF$|^%BLK$|^TO%$|^%FT$|^Score%$/i.test(k))&&(!Number.isFinite(n)||n<0||n>100))flag("frequency_out_of_range");}
  if(bad)badArithmetic++;
  entries.push({key,id,bad,d,validKey});
 }
 let duplicates=0,usable=0,matchedPositive=0;
 for(const e of entries){const dup=rawKeys.get(e.key)>1||(e.id&&identities.get(e.id.athlete_id+":"+e.id.team_id)>1);if(dup)duplicates++;if(e.id&&e.d>0&&Number.isSafeInteger(e.d))matchedPositive++;if(e.id&&!dup&&!e.bad&&e.d>0&&Number.isSafeInteger(e.d))usable++;}
 return {season,rows:rows.length,headers:headers.length,denominator:denom,denominator_candidates:discovered,matched,unmatched,ambiguous,invalidIdentity,duplicates,badArithmetic,positive,zero,missingDenom,invalidDenom,matchedPositive,usable,issues};
}

function selfTest(){
 const idx=indexRoster({rosterSeason:2027,teams:{1:"A Team"},players:[["1","Test Name","1"]]},2027);
 const h="Player,Team,Total Shots,FG Made,FG Miss,FG Att,FG%";
 const r=auditReport(h+"\nTest Name,A Team,10,5,5,10,50\nUnknown,A Team,10,6,4,10,60",idx,2027);
 if(r.usable!==1||r.unmatched!==1)throw Error("identity test");
 if(auditReport(h+"\nTest Name,A Team,10,5,4,10,50",idx,2027).badArithmetic!==1)throw Error("arithmetic test");
 if(auditReport(h+"\nTest Name,A Team,10,5,5,10,50\nTest Name,A Team,10,5,5,10,50",idx,2027).usable!==0)throw Error("duplicate test");
 if(auditReport(h+"\nTest Name,A Team,,,,,",idx,2027).usable!==0)throw Error("missing test");
 if(auditReport(h+"\nTest Name,A Team,10,5,5,10,51",idx,2027).badArithmetic!==1)throw Error("percentage test");
 if(auditReport(h+"\nTest Name,A Team,0,0,0,0,",idx,2027).usable!==0)throw Error("zero test");
 return "6 synthetic assertions passed";
}
const paths=[
  "Player Offense/Play Types/Cut.csv",
  "Player Offense/Play Types/Hand Off.csv",
  "Player Offense/Play Types/Isolation.csv",
  "Player Offense/Play Types/Off Screen.csv",
  "Player Offense/Play Types/Offensive Rebounds.csv",
  "Player Offense/Play Types/P&R Ball Handler.csv",
  "Player Offense/Play Types/P&R Roll Man.csv",
  "Player Offense/Play Types/Post-Up.csv",
  "Player Offense/Play Types/Spot Up.csv",
  "Player Offense/Play Types/Transition.csv",
  "Player Offense/3PT Contest/0+ Feet.csv",
  "Player Offense/3PT Contest/4+ Feet.csv",
  "Player Offense/3PT Contest/6+ Feet.csv",
  "Player Offense/3PT Contest/10+ Feet.csv",
  "Player Offense/Shot Creation/Assisted.csv",
  "Player Offense/Shot Creation/Unassisted.csv",
  "Player Offense/Shot Creation/Off the Dribble.csv",
  "Player Offense/Shot Creation/Off of Movement.csv",
  "Player Offense/Shot Creation/Stationary.csv",
  "Player Offense/Ball Screen Handler/All PnR.csv",
  "Player Offense/Ball Screen Handler/PnR Goes Left.csv",
  "Player Offense/Ball Screen Handler/PnR Goes Right.csv",
  "Player Offense/Ball Screen Handler/Accepts Left.csv",
  "Player Offense/Ball Screen Handler/Accepts Right.csv",
  "Player Offense/Ball Screen Handler/Rejects Left.csv",
  "Player Offense/Ball Screen Handler/Rejects Right.csv",
  "Player Offense/Ball Screen Handler/BHD Over.csv",
  "Player Offense/Ball Screen Handler/BHD Under.csv",
  "Player Offense/Ball Screen Handler/BHD Switch.csv",
  "Player Offense/Ball Screen Handler/Screener D Drop.csv",
  "Player Offense/Ball Screen Handler/Screener D Trap.csv",
  "Player Offense/Ball Screen Screener/All Screens.csv",
  "Player Offense/Ball Screen Screener/Screen and Roll.csv",
  "Player Offense/Ball Screen Screener/Screen and Pop.csv",
  "Player Offense/Drives/All Drives.csv",
  "Player Offense/Drives/Left Drives.csv",
  "Player Offense/Drives/Right Drives.csv",
  "Player Offense/Drives/Drive Starts Catch.csv",
  "Player Offense/Drives/Drive Starts Iso.csv",
  "Player Offense/Drives/Drive Starts Two Man.csv",
  "Player Offense/Post Ups/All Posts.csv",
  "Player Offense/Post Ups/Post From Pass.csv",
  "Player Offense/Post Ups/Post From Dribble.csv",
  "Player Offense/Post Ups/Post 12 or Less.csv",
  "Player Offense/Post Ups/Post 12 to 15.csv",
  "Player Offense/Post Ups/Post 15 to 18.csv",
  "Player Offense/Post Ups/Post 18 or More.csv",
  "Player Offense/Post Ups/Post Double.csv",
  "Player Offense/Post Ups/Post Not Doubled.csv",
  "Player Defense/Actions/Drives.csv",
  "Player Defense/Actions/Screens.csv",
  "Player Defense/Actions/Isolation.csv",
  "Player Defense/Actions/Post Ups.csv",
  "Player Defense/Matchups/Guards.csv",
  "Player Defense/Matchups/Wings.csv",
  "Player Defense/Matchups/Bigs.csv"
];
if(require.main===module){const fs=require('node:fs'),path=require('node:path');const [root,rosterFile,seasonText]=process.argv.slice(2);if(root==='--self-test')console.log(selfTest());else{if(!root||!rosterFile||!seasonText)throw Error('Usage: node synergy_audit.cjs SYNERGY_ROOT ROSTER.json SEASON');const season=Number(seasonText),idx=indexRoster(JSON.parse(fs.readFileSync(rosterFile,'utf8')),season);const reports=paths.map(p=>{try{return {path:p,...auditReport(fs.readFileSync(path.join(root,p),'utf8'),idx,season)}}catch(e){return {path:p,error:String(e)}}});console.log(JSON.stringify({season,reports},null,2));if(reports.some(r=>r.error))process.exitCode=1;}}
module.exports={parse,norm,indexRoster,auditReport,selfTest,paths};
