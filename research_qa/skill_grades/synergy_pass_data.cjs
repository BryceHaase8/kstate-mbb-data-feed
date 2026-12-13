// Private, date-indexed input adapter. No fitted or player-level output to stdout.
'use strict';
const assert=require('node:assert/strict');
const {readGit}=require('./national_run.cjs');
const {extractReport}=require('./synergy_extract.cjs'),audit=require('./synergy_audit.cjs');
const C=require('./shot_context_data.cjs');
const extra=['All Drives','Left Drives','Right Drives','Drive Starts Catch','Drive Starts Iso','Drive Starts Two Man']
 .map(n=>'Drives/'+n).concat('Ball Screen Handler/All PnR','Ball Screen Screener/Screen and Roll','Post Ups/Post 12 or Less');
const ESPN='f83b6961d06270bcdd20068c131fa5a612df60ce';
function load(root,syn){
 const log={},reports={},rim={},matched={},models={};
 const ep=path=>readGit(root,ESPN,path).text;
 const roster=JSON.parse(ep('data/roster_2027_advanced.json'));
 const rows=require('./extract.cjs').parseCSV(ep('data/current_player_season_stats.csv'));
 const ids=new Map(roster.players.map(([id,n,t])=>[id+':'+roster.teams[t],id+':'+t]));
 const add=(dict,k,v)=>(dict[k]??=[]).push(v);
 const data=C.load(root,syn,{
  log(s){
   for(const [id,rs] of Object.entries(s.players))for(const r of rs){
    const k=ids.get(id+':'+r[3]);if(k)add(log,k,[r[2],r[9],...r.slice(17,23)]);
   }
  },
  snapshot(info,index){
   const out=reports[info.pin]={};
   for(const path of extra){
    const file='Player Offense/'+path+'.csv';
    const {rows}=extractReport(readGit(syn,info.pin,file).text,file,index,2027,audit);
    for(const r of rows){
     const item=out[r.athlete_id+':'+r.team_id]??={};
     const rates={};
     for(const [k,v] of Object.entries(r.rates))if(/At Rim|Foul Freq|Floater|Layup\/Dunk|Hook|Jumper/.test(k))rates[k]=v.value;
     item[path.split('/')[1]]={n:r.opportunity.count,...rates};
    }
   }
  },
  report(info,name,rows){
   for(const r of rows){
    const item=reports[info.pin][r.athlete_id+':'+r.team_id]??={};
    item[name]={n:r.opportunity.count,three:r.shooting?.three};
   }
  }
 });
 const result=require('./rim_v02.cjs').run(root,syn,{
  onRim(k,date,type,made){add(rim,k,[date,type,made]);},
  matched(p,date,x){add(matched,C.key(p),[date,x]);},
  fitted(name,people,m,scale){models[name]={m,scale,h:Object.fromEntries(people.map(p=>[C.key(p),p.history]))};}
 });
 const mid=require('./midrange_v02.cjs'),midRows=mid.load(root,syn).people;
 const midFit=mid.fit(midRows.filter(p=>+p.id%128<96));
 models.mid={fit:midFit,h:Object.fromEntries(midRows.map(p=>[C.key(p),{history:p.history,threes:p.threes}]))};
 assert.equal(data.people.length,result.players.length);
 return {data,roster,rows,models,reports,rim,matched,log,rimQA:result.summary};
}
module.exports={load};
