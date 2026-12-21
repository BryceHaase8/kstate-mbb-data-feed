'use strict';
module.exports=function(window){
// Extracted unchanged 2026-12-21 player-overview.js algorithms. Public ESPN only.
  const number = v => Number.isFinite(Number(v)) && v!==null ? Number(v) : null;
  const rateKeys=['usage','astPct','orebPct','drebPct'];
  function factualSeason(player,year){
    const id=String(player?.espnAthleteId||player?.espnId||'');
    for(const f of [window.PORTAL_RESEARCH_FEED?.players?.[id],player?.liveFactual]){
      const r=(f?.seasons||[]).find(r=>Number(r.season)===year)||
        (Number(f?.latest?.season)===year?f.latest:null);
      if(r)return r;
    }
    return null;
  }
  function foulValue(player,year,entry){
    const row=factualSeason(player,year),mins=number(row?.minutes),pf=number(row?.pf);
    if(mins>0&&pf!==null&&pf>=0&&Number(row.gp)===Number(entry[3])&&Math.abs(mins-entry[4])<=Math.max(1,entry[4]*.02))return 30*pf/mins;
    if(year===2026){const v=window.PORTAL_FOULS_2026?.[String(player?.espnAthleteId||player?.espnId||'')];if(Array.isArray(v)&&v[0]===Number(entry[3])&&Math.abs(v[1]-entry[4])<=Math.max(1,entry[4]*.02))return v[2];}
    return null;
  }
  function metricValue(player,entry,data,key){
    if(key==='pf30'){
      const ix=data.metricNames.indexOf(key),value=ix>=0?number(entry[5][ix]):null;
      return value??foulValue(player,data.season,entry)??entry._boxFallback?.pf30??null;
    }
    const ix=data.metricNames.indexOf(key);return ix>=0?number(entry[5][ix]):null;
  }
  const advancedPlayerFields=['fga','fta','tov','fgm','ast','oreb','dreb'];
  async function verifiedPartialPlayerTotals(id,sample,officialGames,batch=null){
    const shard=await (batch?batch.logs(id):currentGameLogShard(id));
    const rows=shard?.players?.[id];
    // The factual feed can publish a new game before its separate game-log
    // shard. A slightly older log is acceptable ONLY if every game in the
    // independently verified on/off sample still matches, including minutes.
    if(!Array.isArray(rows)||!rows.length||rows.length>officialGames||officialGames>45)return null;
    const fieldIndexes=Object.fromEntries(advancedPlayerFields.map(key=>[key,shard.fields.indexOf(key)]));
    const gameIndex=shard.fields.indexOf('gameId'),minutesIndex=shard.fields.indexOf('minutes');
    if(gameIndex<0||minutesIndex<0||Object.values(fieldIndexes).some(index=>index<0))return null;
    const seenGameIds=new Set();
    const found=await Promise.all(rows.map(async row=>{
      if(!Array.isArray(row)||row.length!==25||Number(row[0])!==2027)return null;
      const gameId=String(row[gameIndex]);
      if(seenGameIds.has(gameId))return null; // reject duplicate boxes
      seenGameIds.add(gameId);
      const game=await (batch?batch.snapshot(gameId):verifiedGameSnapshot(gameId));
      const p=game?.lineup?.[id];
      if(!p||!(Number(p.boxMinutes)>0)||!(Number(p.stats?.on?.minutes)>0))return null;
      const boxMinutes=number(row[minutesIndex]);
      if(boxMinutes===null||Math.abs(boxMinutes-Number(p.boxMinutes))>1)return null;
      const totals={};
      for(const [key,index] of Object.entries(fieldIndexes)){
        const val=number(row[index]);
        if(val===null||val<0)return null;
        totals[key]=val;
      }
      return {totals,boxMinutes,gameId};
    }));
    const good=found.filter(Boolean);
    if(good.length!==Number(sample.games)||good.length>=officialGames)return null;
    const sumMinutes=good.reduce((n,r)=>n+r.boxMinutes,0);
    if(Math.abs(sumMinutes-Number(sample.verifiedBoxMinutes))>Math.max(1,Number(sample.verifiedBoxMinutes)*.02))return null;
    const totals=Object.fromEntries(advancedPlayerFields.map(k=>[k,good.reduce((n,r)=>n+r.totals[k],0)]));
    return {totals,games:good.length,officialGames};
  }
  async function resolveAdvancedEntry(player,data,entry,fullOnly=false,batch=null){
    if(!entry||(data.season!==2027&&data.season!==2026)||!window.PortalOnOff?.getPlayer)return entry;
    const advancedKeys=['usage','astPct','orebPct','drebPct'];
    if(advancedKeys.every(k=>entry[5][data.metricNames.indexOf(k)]!=null))return entry;
    const id=String(player?.espnAthleteId||player?.espnId||'').trim();
    if(!/^\d+$/.test(id))return entry;
    try{
      const sample=await window.PortalOnOff.getPlayer(id,data.season);
      if(!sample || !(Number(sample.on?.minutes)>0)||!(Number(sample.games)>0)||
         !(Number(sample.verifiedBoxMinutes)>0)||Number(sample.games)>Number(entry[3]))return entry;
      const isFull=Number(sample.games)===Number(entry[3])&&
        Math.abs(Number(sample.verifiedBoxMinutes)-entry[4])<=Math.max(2,entry[4]*.04);
      let playerTotals=null,partial=null;
      if(isFull){
        const factual=window.PORTAL_RESEARCH_FEED?.players?.[id]||player?.liveFactual;
        const season=(factual?.seasons||[]).find(r=>Number(r.season)===data.season)||
          (Number(factual?.latest?.season)===data.season?factual.latest:null);
        if(!season)return entry;
        playerTotals=Object.fromEntries(advancedPlayerFields.map(k=>[k,number(season[k])]));
      }else if(data.season===2027&&!fullOnly){
        partial=await verifiedPartialPlayerTotals(id,sample,Number(entry[3]),batch);
        if(!partial)return entry;
        playerTotals=partial.totals;
      }else return entry;
      const fga=playerTotals.fga,fta=playerTotals.fta,tov=playerTotals.tov,
        fgm=playerTotals.fgm,ast=playerTotals.ast,oreb=playerTotals.oreb,dreb=playerTotals.dreb;
      const team=sample.on.off,opp=sample.on.def;
      if(!team||!opp||[fga,fta,tov,fgm,ast,oreb,dreb].some(v=>v===null||v<0)||
        ['fga','fta','tov','fgm','oreb','dreb'].some(k=>number(team[k])===null||number(team[k])<0)||
        ['oreb','dreb'].some(k=>number(opp[k])===null||number(opp[k])<0))return entry;
      const num=x=>number(x);
      const plays=num(team.fga)+.44*num(team.fta)+num(team.tov);
      const playerPlays=fga+.44*fta+tov;
      const assistedFg=num(team.fgm)-fgm;
      const offensiveBoards=num(team.oreb)+num(opp.dreb);
      const defensiveBoards=num(team.dreb)+num(opp.oreb);
      if(!Number.isFinite(plays)||plays<=0||playerPlays>plays+2||
         !Number.isFinite(assistedFg)||assistedFg<0||
         !Number.isFinite(offensiveBoards)||!Number.isFinite(defensiveBoards))return entry;
      const calculated={
        usage:100*playerPlays/plays,
        astPct:assistedFg>0?100*ast/assistedFg:null,
        orebPct:offensiveBoards>0?100*oreb/offensiveBoards:null,
        drebPct:defensiveBoards>0?100*dreb/defensiveBoards:null
      };
      const patched=entry.slice(),metric=entry[5].slice();let changed=0;
      for(const [key,v] of Object.entries(calculated)){
        const i=data.metricNames.indexOf(key);
        if(i>=0&&metric[i]==null&&v!==null&&Number.isFinite(v)&&v>=0&&v<=100){metric[i]=Math.round(v*10000)/10000;changed++;}
      }
      if(!changed)return entry;
      patched[5]=metric;
      patched._zoneSample=entry._zoneSample;
      patched._advancedSample={games:Number(sample.games),officialGames:Number(entry[3]),
        partial:!!partial,source:'verified ESPN PBP on-court team/opponent opportunities and matching ESPN game boxes'};
      return patched;
    }catch(_){return entry;}
  }
  function gameMinutes(team){
    if(!Array.isArray(team?.players)||!team.players.length)return null;
    let total=0,seen=new Set();
    for(const p of team.players){
      if(p.didNotPlay)continue;
      if(!p.id||seen.has(String(p.id)))return null;seen.add(String(p.id));
      const m=number(p.minutes);if(m===null||m<0||String(p.minutes).trim()==='')return null;total+=m;
    }
    // Published player minutes are rounded; accept only a plausible complete
    // five-player total near 200,225,250,... minutes (including overtime).
    const duration=40+5*Math.round((total/5-40)/5);
    return duration>=40&&duration<=70&&Math.abs(total-5*duration)<=8?duration:null;
  }
  function boxOpportunities(box,id,row){
    if(!box||!Array.isArray(row)||row.length!==25)return null;
    const home=box.home,away=box.away;
    const matched=[home,away].filter(t=>t?.players?.some(p=>String(p.id)===id&&!p.didNotPlay));
    if(matched.length!==1)return null;
    const team=matched[0],opp=team===home?away:home;
    const p=team.players.find(p=>String(p.id)===id&&!p.didNotPlay);
    const minutes=number(row[9]),duration=gameMinutes(team)??gameMinutes(opp);
    if(!(minutes>0)||!(duration>=minutes)||number(p.minutes)===null||Math.abs(number(p.minutes)-minutes)>1)return null;
    const indices={ast:12,tov:15,fgm:17,fga:18,fta:22,oreb:23,dreb:24};
    const v=Object.fromEntries(Object.entries(indices).map(([k,i])=>[k,number(row[i])]));
    if(Object.entries(v).some(([k,x])=>x===null||x<0||number(p[k])!==x))return null;
    const share=minutes/duration;
    const has=(t,keys)=>keys.every(k=>number(t?.[k])!==null&&number(t[k])>=0);
    const result={};
    const add=(k,n,d)=>{if(Number.isFinite(n)&&Number.isFinite(d)&&d>0&&n>=0)result[k]=[n,d];};
    if(has(team,['fga','fta','tov']))add('usage',v.fga+.44*v.fta+v.tov,share*(Number(team.fga)+.44*Number(team.fta)+Number(team.tov)));
    if(has(team,['fgm'])&&Number(team.fgm)>=v.fgm){
      const otherMakes=Number(team.fgm)-v.fgm,expected=share*Number(team.fgm)-v.fgm;
      add('astPct',v.ast,Math.max(v.ast,expected>0?expected:share*otherMakes));
    }
    if(has(team,['oreb'])&&has(opp,['dreb']))add('orebPct',v.oreb,share*(Number(team.oreb)+Number(opp.dreb)));
    if(has(team,['dreb'])&&has(opp,['oreb']))add('drebPct',v.dreb,share*(Number(team.dreb)+Number(opp.oreb)));
    return result;
  }
  async function withBoxFallback(player,data,entry,batch=null){
    if(!entry||!(entry[4]>0))return entry;
    const missing=rateKeys.filter(k=>{const i=data.metricNames.indexOf(k);return i>=0&&entry[5][i]==null;});
    const needsFouls=metricValue(player,entry,data,'pf30')===null;
    if(!missing.length&&!needsFouls)return entry;
    const id=String(player?.espnAthleteId||player?.espnId||'');
    if(!/^\d+$/.test(id)||!window.PortalGamesESPN?.gameSummary)return entry;
    try{
      const raw=batch&&data.season===2027?(await batch.logs(id))?.players?.[id]||[]:await boxLogRows(id,data.season),seen=new Set(),rows=[];
      for(const r of raw){
        if(!Array.isArray(r)||r.length!==25||Number(r[0])!==data.season||!/^\d{8,11}$/.test(String(r[1]))||seen.has(String(r[1])))continue;
        seen.add(String(r[1]));rows.push(r);
      }
      if(!rows.length||rows.length>entry[3]||rows.length>45)return entry;
      const totals=Object.fromEntries(missing.map(k=>[k,{n:0,d:0,games:0}]));
      // Use only matched boxes, aggregate numerator and denominator over the
      // same games. Six concurrent requests max, shared across profile opens.
      if(missing.length){
        for(let i=0;i<rows.length;i+=6){
          const found=await Promise.all(rows.slice(i,i+6).filter(r=>number(r[9])>0).map(async r=>boxOpportunities(await (batch?batch.box(String(r[1])):boxGame(String(r[1]))),id,r)));
          for(const sample of found){if(!sample)continue;for(const k of missing){const pair=sample[k];if(pair){totals[k].n+=pair[0];totals[k].d+=pair[1];totals[k].games++;}}}
        }
      }
      const patch=entry.slice();patch[5]=entry[5].slice();patch._zoneSample=entry._zoneSample;patch._advancedSample=entry._advancedSample;
      const keys=[],coverage={};
      for(const k of missing){const t=totals[k];if(!(t.d>0))continue;const value=100*t.n/t.d;
        // A time-prorated opportunity estimate may exceed 100 for extreme
        // low-minute bursts; cap at 100 and keep its estimated designation.
        if(Number.isFinite(value)&&value>=0){patch[5][data.metricNames.indexOf(k)]=Math.min(100,value);keys.push(k);coverage[k]=t.games;}
      }
      let pf30=null;
      if(needsFouls&&rows.length===Number(entry[3])&&rows.every(r=>number(r[16])!==null&&number(r[16])>=0&&number(r[9])!==null&&number(r[9])>=0)){
        const mins=rows.reduce((n,r)=>n+Number(r[9]),0);
        if(mins>0&&Math.abs(mins-entry[4])<=Math.max(1,entry[4]*.02))pf30=30*rows.reduce((n,r)=>n+Number(r[16]),0)/mins;
      }
      if(!keys.length&&pf30===null)return entry;
      patch._boxFallback={keys,coverage,games:Math.max(0,...Object.values(coverage)),officialGames:entry[3],pf30,estimated:true};
      return patch;
    }catch(_){return entry;}
  }

return {resolveAdvancedEntry,withBoxFallback,rateKeys};
};
