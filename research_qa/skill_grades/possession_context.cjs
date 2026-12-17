// Private aggregate Synergy turnover context by ESPN roster key. Use dated snapshots only.
const fs=require('fs'),{readGit}=require('./national_run.cjs'),audit=require('./synergy_audit.cjs'),aliases=require('./team_aliases.cjs');
const {extractReport}=require('./synergy_extract.cjs');
const [syn,rosterPath,...pins]=process.argv.slice(2);
const roster=JSON.parse(fs.readFileSync(rosterPath));
const idx=aliases.aliasIndex(roster,2027,audit.indexRoster,aliases.aliases,audit.norm);
const paths=['Drives/All Drives','Ball Screen Handler/All PnR','Post Ups/All Posts','Play Types/Isolation','Ball Screen Screener/All Screens'];
const result={};
for(const spec of pins){
 const [day,pin]=spec.split('=');
 if(!/^\d{8}$/.test(day)||!/^\w{40}$/.test(pin))throw Error('Bad snapshot spec');
 const snap=result[day]={};
 for(const [j,path] of paths.entries()){
  const file='Player Offense/'+path+'.csv';
  for(const r of extractReport(readGit(syn,pin,file).text,file,idx,2027,audit).rows){
   const n=r.opportunity.count,rate=r.rates[j===3?'TO%':'Turnover Freq']?.value;
   if(!(n>0&&n<1000&&Number.isFinite(rate)&&rate>=0&&rate<=100))continue;
   const k=r.athlete_id+':'+r.team_id;
   (snap[k]??={})[j]=[n,rate/100];
  }
 }
}
process.stdout.write(JSON.stringify(result));
