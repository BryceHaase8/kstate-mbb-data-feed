// Research-only. Keep intermediate output outside the repository.
const {readGit}=require('./national_run.cjs'),audit=require('./synergy_audit.cjs');
const aliases=require('./team_aliases.cjs'),{extractReport}=require('./synergy_extract.cjs');
const fs=require('node:fs'),path=require('node:path'),{execFileSync}=require('node:child_process');
const [root,syn,out]=process.argv.slice(2);
const paths={drive:'Drives/All Drives',pick:'Ball Screen Handler/All PnR',
 iso:'Play Types/Isolation',cut:'Play Types/Cut',screen:'Play Types/Off Screen',
 spot:'Play Types/Spot Up',open:'3PT Contest/6+ Feet'};
for(const [day,espn,pin,deadline] of process.argv[5] ? [['00', ...process.argv.slice(5,8)]] : [
 ['07','c18863ee847ea422b360d2f277c45ede16b832db','cd146cfaa274c3e3bba2c4c3067eae1fa1b21dff','2026-12-09'],
 ['13','f58924d2a6974c7024edf73d74c2e8efebdb9901','e006e239741996346332f9e7346333bb2e419d51','2026-12-14'],
 ['21','f38f9a09618d8a74f0cc043a3a99fbd4edda9925','d622cc32e1d9aa725c96d65c346a45d10853cd8e','2026-12-22']
]){
 const stamp=Number(execFileSync('git',['-C',syn,'show','-s','--format=%ct',pin]));
 if(!(stamp*1000<Date.parse(deadline)))throw Error('late snapshot');
 const roster=JSON.parse(readGit(root,espn,'data/roster_2027_advanced.json').text);
 const idx=aliases.aliasIndex(roster,2027,audit.indexRoster,aliases.aliases,audit.norm);
 const data=[];
 for(const [role,name] of Object.entries(paths)){
  const file='Player Offense/'+name+'.csv';
  const {rows}=extractReport(readGit(syn,pin,file).text,file,idx,2027,audit);
  for(const r of rows){
   const get=k=>r.rates[k]?.value??null;
   data.push([r.athlete_id,r.team_id,role,r.opportunity.count,get('All Drive Outcomes PPC')??get('All Pick Ballhandler Outcomes PPC')??get('PPP')??get('PPS'),
    get('Pass To 2PA Freq'),get('Pass To 3PA Freq')]);
  }
 }
 fs.writeFileSync(path.join(out,'off'+day+'.json'),JSON.stringify(data),{mode:0o600});
 console.log(day,data.length);
}
