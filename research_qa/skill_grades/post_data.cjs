'use strict';
const {readGit}=require('./national_run.cjs'),audit=require('./synergy_audit.cjs');
const aliases=require('./team_aliases.cjs'),{snapshots}=require('./shot_context_data.cjs');
const {extractReport}=require('./synergy_extract.cjs');
const paths={all:'Play Types/Post-Up',tracking:'Post Ups/All Posts'};
for(const [k,s] of Object.entries({deep:'12 or Less',mid:'12 to 15',high:'15 to 18',far:'18 or More',
 doubled:'Double',single:'Not Doubled',pass:'From Pass',dribble:'From Dribble'}))paths[k]='Post Ups/Post '+s;
function load(root,syn,versions=snapshots){
 const roster=JSON.parse(readGit(root,'f83b6961d06270bcdd20068c131fa5a612df60ce','data/roster_2027_advanced.json').text);
 const idx=aliases.aliasIndex(roster,2027,audit.indexRoster,aliases.aliases,audit.norm);
 const people=new Map(roster.players.map(([id,name,t])=>[id+':'+t,{key:id+':'+t,name,team:roster.teams[t],reports:{}}]));
 for(const v of versions)for(const [role,path] of Object.entries(paths)){
  const file='Player Offense/'+path+'.csv';
  const {rows}=extractReport(readGit(syn,v.pin,file).text,file,idx,2027,audit);
  for(const r of rows){
   const p=people.get(r.athlete_id+':'+r.team_id),out=p.reports[v.through]??={};
   const n=r.opportunity.count,get=k=>r.rates[k]?.value??null;
   if(role==='all'){
    const ppc=get('PPP');
    if(ppc!==null)out.all={n,ppc,fga:r.shooting.all?.attempts??null,to:get('TO%'),ft:get('%FT')};
    continue;
   }
   // Marginal tracking reports include passes. Retain individual actions only.
   const t=out[role]={n,turnover:get('Turnover Freq')};
   for(const [k,s] of Object.entries({rim:'Ball Handler FGA Layup/Dunk',hook:'Ball Handler FGA Hook',
    jumper:'Ball Handler FGA Jumper',foul:'Foul'})){
    t[k]=get(s+' Freq');t[k+'PPC']=get(s+' PPC');
   }
  }
 }
 return [...people.values()];
}
module.exports={load,snapshots};
