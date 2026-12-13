'use strict';
const {readGit}=require('./national_run.cjs'),audit=require('./synergy_audit.cjs');
const aliases=require('./team_aliases.cjs'),{snapshots}=require('./shot_context_data.cjs');
const {extractReport}=require('./synergy_extract.cjs');
const paths={drive:'Actions/Drives',screen:'Actions/Screens',iso:'Actions/Isolation',
 guard:'Matchups/Guards',wing:'Matchups/Wings'};
function load(root,syn,versions=snapshots,reports=paths){
 const roster=JSON.parse(readGit(root,'f83b6961d06270bcdd20068c131fa5a612df60ce','data/roster_2027_advanced.json').text);
 const idx=aliases.aliasIndex(roster,2027,audit.indexRoster,aliases.aliases,audit.norm);
 const people=new Map(roster.players.map(([id,name,t])=>[id+':'+t,{key:id+':'+t,name,team:roster.teams[t],reports:{}}]));
 for(const v of versions)for(const [role,path] of Object.entries(reports)){
  const file='Player Defense/'+path+'.csv';
  const {rows}=extractReport(readGit(syn,v.pin,file).text,file,idx,2027,audit);
  for(const r of rows){
   const p=people.get(r.athlete_id+':'+r.team_id),out=p.reports[v.through]??={};
   const get=k=>r.rates[k]?.value??null;
   const extra=reports===paths?{}:{rimPPC:get('Field Goal Attempts At Rim PPC')};
   out[role]={...extra,n:r.opportunity.count,ppc:get('All Outcomes PPC'),rim:get('Field Goal Attempts At Rim Freq'),
    paint:get('Field Goal Attempts Non-Rim Paint Freq'),long:get('Field Goal Attempts Non-Paint 2PA Freq'),
    three:get('Field Goal Attempts 3PA Freq'),foul:get('Foul Freq'),turnover:get('Turnover Freq')};
  }
 }
 return [...people.values()];
}
module.exports={load,snapshots,roles:Object.keys(paths)};
