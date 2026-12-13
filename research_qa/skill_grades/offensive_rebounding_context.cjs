'use strict';
// Private audit of putback role. No scoring outcomes or weights.
const {readGit}=require('./national_run.cjs'),audit=require('./synergy_audit.cjs');
const aliases=require('./team_aliases.cjs'),{extractReport}=require('./synergy_extract.cjs');
const {latest}=require('./perimeter_validation.cjs');
function load(root,syn){
 const roster=JSON.parse(readGit(root,'f83b6961d06270bcdd20068c131fa5a612df60ce','data/roster_2027_advanced.json').text);
 const idx=aliases.aliasIndex(roster,2027,audit.indexRoster,aliases.aliases,audit.norm);
 const file='Player Offense/Play Types/Offensive Rebounds.csv';
 const {rows}=extractReport(readGit(syn,latest.pin,file).text,file,idx,2027,audit);
 return Object.fromEntries(rows.map(r=>[r.athlete_id+':'+r.team_id,r.opportunity.count]));
}
if(require.main===module)console.log(JSON.stringify(load(...process.argv.slice(2))));
