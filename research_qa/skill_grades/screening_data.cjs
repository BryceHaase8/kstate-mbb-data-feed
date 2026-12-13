'use strict';
const {readGit}=require('./national_run.cjs'),audit=require('./synergy_audit.cjs');
const aliases=require('./team_aliases.cjs'),{snapshots}=require('./shot_context_data.cjs');
const {extractReport}=require('./synergy_extract.cjs');
const paths={all:'Ball Screen Screener/All Screens',roll:'Ball Screen Screener/Screen and Roll',
 pop:'Ball Screen Screener/Screen and Pop',terminal:'Play Types/P&R Roll Man'};
function load(root,syn,versions=snapshots){
 const roster=JSON.parse(readGit(root,'f83b6961d06270bcdd20068c131fa5a612df60ce','data/roster_2027_advanced.json').text);
 const idx=aliases.aliasIndex(roster,2027,audit.indexRoster,aliases.aliases,audit.norm);
 const people=new Map(roster.players.map(([id,name,t])=>[id+':'+t,{key:id+':'+t,name,team:roster.teams[t],reports:{}}]));
 for(const v of versions)for(const [role,path] of Object.entries(paths)){
  const file='Player Offense/'+path+'.csv';
  const {rows}=extractReport(readGit(syn,v.pin,file).text,file,idx,2027,audit,{includeTouch:true});
  for(const r of rows){
   const p=people.get(r.athlete_id+':'+r.team_id),out=p.reports[v.through]??={};
   const n=r.opportunity.count,rate=k=>r.rates[k]?.value??null;
   const ppc=rate(role==='terminal'?'PPP':'All Picks Screener Outcomes PPC');
   if(ppc===null||ppc>4)continue;
   out[role]={n,ppc,touch:rate('%Time Touch'),pass:rate('Pass Freq'),passPPC:rate('Pass PPC'),
    turnover:rate('Turnover Freq'),rimFreq:rate('Screener FGA At Rim Freq'),threeFreq:rate('Screener FGA 3PA Freq'),rim:rate('Screener FGA At Rim PPC'),three:rate('Screener FGA 3PA PPC')};
  }
 }
 return [...people.values()];
}
module.exports={load,snapshots};
