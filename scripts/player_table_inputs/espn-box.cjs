'use strict';
const window={};
/* V7.37.1: Pure ESPN game-data parsing, shared logic from the existing read-only Netlify adapter.
   No Google Sheets or other staff data is read or transmitted here. */
(() => {
"use strict";
const numeric = value => {
  if(value===null || value===undefined || value==='')return null;
  const s=String(value).replace(/,/g,'').trim();
  if(!/^[-+]?\d+(?:\.\d+)?$/.test(s))return null;
  const n=Number(s);return Number.isFinite(n)?n:null;
};
const pair = value => {const m=String(value??'').match(/(\d+)\s*[-–]\s*(\d+)/);return m?[Number(m[1]),Number(m[2])]:[null,null]};
const first=(...v)=>v.find(x=>x!==null && x!==undefined && x!=='')??null;
const teamFrom = competitor => ({id:String(competitor?.team?.id||competitor?.id||''),name:String(competitor?.team?.displayName||competitor?.team?.shortDisplayName||competitor?.team?.name||''),abbreviation:String(competitor?.team?.abbreviation||''),homeAway:String(competitor?.homeAway||''),score:numeric(competitor?.score),rank:numeric(competitor?.curatedRank?.current),logo:String(competitor?.team?.logos?.[0]?.href||competitor?.team?.logo||''),color:String(competitor?.team?.color||'')});
function teamsFromCompetition(comp){
  const rows=(comp?.competitors||[]).map(teamFrom);
  return {home:rows.find(t=>t.homeAway==='home')||rows[0]||null,away:rows.find(t=>t.homeAway==='away')||rows[1]||null};
}
function liveClock(status){
  if(status?.type?.state!=='in')return '';
  const clock=String(status?.displayClock||'').trim(),period=Number(status?.period||0);
  if(!/^\d{1,2}:\d{2}(?:\.\d+)?$/.test(clock)||period<1||period>9)return '';
  return (period===1?'1H':period===2?'2H':'OT'+(period-2))+' · '+clock;
}
// ESPN includes broadcast names in several compatible scoreboard / event layouts.
// Do not infer or invent networks if the provider has not listed one.
function gameBroadcast(event, comp){
  const results=[];
  const add=name=>{
    if(typeof name!=='string')return;
    const clean=name.trim().replace(/\s+/g,' ');
    if(clean && clean.length<=48 && !/^(?:none|n\/?a|tbd|to be announced)$/i.test(clean) && !results.includes(clean))results.push(clean);
  };
  for(const row of [comp,event]){
    for(const item of Array.isArray(row?.broadcasts)?row.broadcasts:[]){
      if(typeof item==='string')add(item);
      else if(item && typeof item==='object'){
        if(Array.isArray(item.names))for(const name of item.names)add(name);
        else add(item.names);
        add(item.shortName);add(item.name);add(item.network);
      }
    }
    for(const geo of Array.isArray(row?.geoBroadcasts)?row.geoBroadcasts:[]){
      add(geo?.media?.shortName);add(geo?.media?.name);
      add(geo?.shortName);
    }
  }
  return results.slice(0,2).join(' / ');
}
function gamesList(raw, requestedDate){
 const events=(raw?.events||[]).filter(e=>e?.id && Array.isArray(e?.competitions?.[0]?.competitors));
 return {schemaVersion:1,source:'ESPN date scoreboard (Division I group 50)',date:requestedDate,events:events.map(e=>{
   const comp=e.competitions[0], teams=teamsFromCompetition(comp);
   return {id:String(e.id),date:e.date||'',name:e.shortName||e.name||'',status:e.status?.type?.description||e.status?.type?.name||'',state:e.status?.type?.state||'',liveClock:liveClock(e.status),completed:!!e.status?.type?.completed,home:teams.home,away:teams.away,neutralSite:!!comp.neutralSite,broadcast:gameBroadcast(e,comp)};
 }).sort((a,b)=>String(a.date).localeCompare(String(b.date)))};
}
function buildAthletes(teamBox){
 const segments=Array.isArray(teamBox?.statistics)?teamBox.statistics:[];
 const result=[];
 for(const section of segments){
   const headers=section.labels||section.names||[];
   for(const row of section.athletes||[]){
     const athlete=row.athlete||{};
     if(!athlete.id)continue;
     const data={};
     const values=row.stats||[];
     headers.forEach((label,i)=>{data[String(label).toUpperCase().replace(/[^A-Z0-9+]/g,'')]=values[i]??''});
     const fg=pair(data.FG),three=pair(data['3PT']||data.THREEPT),ft=pair(data.FT);
     result.push({id:String(athlete.id),name:athlete.displayName||athlete.fullName||'',position:athlete.position?.abbreviation||'',headshot:String(athlete.headshot?.href||athlete.headshot||''),height:String(athlete.displayHeight||athlete.height||''),weight:String(athlete.displayWeight||athlete.weight||''),starter:!!row.starter,didNotPlay:!!row.didNotPlay,minutes:String(data.MIN||''),pts:numeric(data.PTS),reb:numeric(data.REB),ast:numeric(data.AST),stl:numeric(data.STL),blk:numeric(data.BLK),tov:numeric(first(data.TO,data.TOV)),oreb:numeric(data.OREB),dreb:numeric(data.DREB),fgm:fg[0],fga:fg[1],threePm:three[0],threePa:three[1],ftm:ft[0],fta:ft[1],pf:numeric(data.PF),plusMinus:first(data['+'],data['+/-'])});
   }
 }
 return result;
}
function statMap(statistics){
 const m={};for(const o of statistics||[]){const k=String(o.name||o.abbreviation||o.label||'').toLowerCase().replace(/[^a-z0-9]/g,'');if(k) m[k]=o.displayValue??o.value;}
 return m;
}
function pickStat(m,...keys){for(const key of keys){const v=numeric(m[key.toLowerCase().replace(/[^a-z0-9]/g,'')]);if(v!==null)return v}return null}
function sumPlayers(players,key){if(!players.length || !players.some(p=>p[key]!==null))return null;return players.reduce((a,p)=>a+(p[key]??0),0)}
function boxTeam(team, entries){
 const found=entries.find(b=>String(b?.team?.id||'')===String(team.id||''));
 const m=statMap(found?.statistics);
 const players=found?buildAthletes(found):[];
 const fg=pair(first(m.fieldgoalsmademinusattempted,m.fieldgoalsmademinusfieldgoalsattempted,m.fieldgoals));
 const tr=pair(first(m.threepointfieldgoalsmademinusattempted,m.threepointfieldgoals));
 const ft=pair(first(m.freethrowsmademinusattempted,m.freethrows));
 const total={...team,players,
  fgm:first(pickStat(m,'fieldGoalsMade'),fg[0],sumPlayers(players,'fgm')),
  fga:first(pickStat(m,'fieldGoalsAttempted'),fg[1],sumPlayers(players,'fga')),
  threePm:first(pickStat(m,'threePointFieldGoalsMade'),tr[0],sumPlayers(players,'threePm')),
  threePa:first(pickStat(m,'threePointFieldGoalsAttempted'),tr[1],sumPlayers(players,'threePa')),
  fta:first(pickStat(m,'freeThrowsAttempted'),ft[1],sumPlayers(players,'fta')),
  oreb:first(pickStat(m,'offensiveRebounds'),sumPlayers(players,'oreb')),
  dreb:first(pickStat(m,'defensiveRebounds'),sumPlayers(players,'dreb')),
  tov:first(pickStat(m,'turnovers'),sumPlayers(players,'tov')),
  pts:first(team.score,pickStat(m,'points'),sumPlayers(players,'pts'))};
 return total;
}
function factors(t,opponent){
 if(!t)return null;
 const valid=(...keys)=>keys.every(k=>Number.isFinite(t[k]));
 const possessions=valid('fga','oreb','tov','fta') ? t.fga-t.oreb+t.tov+0.44*t.fta : null;
 const rounded=n=>Number.isFinite(n)?Math.round(n*1000)/1000:null;
 return {possessions:rounded(possessions>0?possessions:null),
  ppp:rounded(possessions>0 && Number.isFinite(t.pts)?t.pts/possessions:null),
  efg:rounded(valid('fgm','threePm','fga') && t.fga>0?(t.fgm+0.5*t.threePm)/t.fga:null),
  tovPct:rounded(possessions>0&&valid('tov')?t.tov/possessions:null),
  orebPct:rounded(Number.isFinite(t.oreb)&&Number.isFinite(opponent?.dreb)&&t.oreb+opponent.dreb>0?t.oreb/(t.oreb+opponent.dreb):null),
  ftRate:rounded(valid('fta','fga')&&t.fga>0?t.fta/t.fga:null)};
}
// Normalize only what ESPN's event stream actually supplies.
// No inferred substitutions, shooter identities, or coordinate locations.
function gameSummary(raw,eventId){
 const competition=raw?.header?.competitions?.[0]||raw?.header?.competition||{};
 let teams=teamsFromCompetition(competition);
 const box=raw?.boxscore||{};
 const tboxes=Array.isArray(box.teams)?box.teams:[];
 if(!teams.home?.id && tboxes.length>=2){const rows=tboxes.map(b=>({team:b.team,homeAway:b.homeAway,score:b.score}));teams=teamsFromCompetition({competitors:rows});}
 const pboxes=Array.isArray(box.players)?box.players:[];
 const home=teams.home?boxTeam(teams.home,pboxes):null;
 const away=teams.away?boxTeam(teams.away,pboxes):null;
 for(const t of [home,away]){
   if(!t || t.logo)continue;
   const row=tboxes.find(b=>String(b?.team?.id||'')===t.id);
   t.logo=String(row?.team?.logos?.[0]?.href||row?.team?.logo||'');
 }
 // Team statistics are separate from player lines. Apply official team totals
 // when available and re-evaluate the Four Factors from the improved totals.
 for(const t of [home,away]){
   if(!t)continue;
   const row=tboxes.find(b=>String(b?.team?.id||'')===t.id);
   if(!row)continue;
   const m=statMap(row.statistics),fg=pair(first(m.fieldgoals,m.fieldgoalsmadefieldgoalsattempted)),three=pair(first(m.threepointfieldgoals,m.threepointfieldgoalsmadethreepointfieldgoalsattempted)),ft=pair(m.freethrows);
   for(const [key,value] of Object.entries({fgm:first(pickStat(m,'fieldGoalsMade'),fg[0]),fga:first(pickStat(m,'fieldGoalsAttempted'),fg[1]),threePm:first(pickStat(m,'threePointFieldGoalsMade'),three[0]),fta:first(pickStat(m,'freeThrowsAttempted'),ft[1]),oreb:pickStat(m,'offensiveRebounds'),dreb:pickStat(m,'defensiveRebounds'),tov:pickStat(m,'turnovers')}))if(value!==null)t[key]=value;
 }
 return {schemaVersion:1,source:'ESPN game summary / box score',gameId:String(eventId),date:competition.date||raw?.header?.date||'',status:competition.status?.type?.description||'',home,away,homeFactors:factors(home,away),awayFactors:factors(away,home),fourFactorsMethod:'eFG=(FGM+0.5*3PM)/FGA; TOV%=TOV/(FGA−OREB+TOV+0.44*FTA); OREB%=OREB/(OREB+opponent DREB); FTR=FTA/FGA',pppMethod:'Box-estimated possessions=FGA−OREB+TOV+0.44×FTA; PPP=points/estimated possessions. Not possession-by-possession or opponent-adjusted.',completeBox:!!(home?.players?.length&&away?.players?.length),neutralSite:!!competition.neutralSite,venue:String(competition.venue?.fullName||''),broadcast:gameBroadcast(raw?.header||{},competition),plays:[]};
}

window.PortalGamesESPN={gamesList,gameSummary};
})();

module.exports=window.PortalGamesESPN.gameSummary;
