'use strict';
// Private review only: stdout includes player-level examples. Do not publish it.
function review(result, limit=8) {
  const ps=result.players;
  if(!Array.isArray(ps)||!Number.isInteger(limit)||limit<1||limit>50) throw Error('Invalid review inputs');
  const graded=(key,rows=ps)=>rows.filter(p=>Number.isFinite(p[key])).sort((a,b)=>b[key]-a[key]||String(a.id).localeCompare(String(b.id))||String(a.teamId).localeCompare(String(b.teamId)));
  const count=(rows,test)=>rows.filter(test).length;
  const dist=key=>{const a=graded(key);return {count:a.length,at100:count(a,p=>p[key]===100),at99:count(a,p=>p[key]===99),at95plus:count(a,p=>p[key]>=95),median:a.length?a[Math.floor((a.length-1)/2)][key]:null};};
  const brief=p=>({id:p.id,name:p.name,team:p.team,currentMinutes:p.currentMinutes,current3PM:p.current3PM,current3PA:p.current3PA,effective3PA:Math.round(p.effective3PA),abilityPct:+(100*p.ability).toFixed(1),projected3PA40:p.rate===null?null:+p.rate.toFixed(2),shootGrade:p.shootGrade,threatGrade:p.threatGrade,shootPercentile:p.shootPercentile,threatPercentile:p.threatPercentile,shootConfidence:p.shootConfidence,threatConfidence:p.threatConfidence});
  const top=(key,rows=ps)=>graded(key,rows).slice(0,limit).map(brief);
  const newcomers=ps.filter(p=>p.priorMinutes===0);
  const low=ps.filter(p=>p.current3PA>=25&&p.current3PM/p.current3PA<.30&&p.currentMinutes>=100&&40*p.current3PA/p.currentMinutes>=6);
  return {qa:result.qa,coverage:result.coverage,distribution:{shoot:dist('shootGrade'),threat:dist('threatGrade')},holdout:result.holdout,
    kstate:ps.filter(p=>p.team==='Kansas State Wildcats').sort((a,b)=>b.currentMinutes-a.currentMinutes).map(brief),
    shootingLeaders:top('shoot'),threatLeaders:top('threat'),
    highVolumeLowAccuracy:{count:low.length,leaders:top('threat',low)},
    newcomers:{count:newcomers.length,shoot:count(newcomers,p=>Number.isFinite(p.shootGrade)),threat:count(newcomers,p=>Number.isFinite(p.threatGrade)),leaders:top('threat',newcomers),withoutShooting:top('threat',newcomers.filter(p=>p.shootGrade===null))},
    historyOnly:top('threat',ps.filter(p=>p.historyOnly)),threatWithoutShooting:count(ps,p=>Number.isFinite(p.threatGrade)&&p.shootGrade===null)};
}
function selfTest(){
  const p={id:'1',teamId:'1',name:'A',team:'Kansas State Wildcats',currentMinutes:100,current3PM:7,current3PA:25,effective3PA:25,ability:.34,rate:10,shootGrade:55,threatGrade:100,shoot:.34,threat:3.4,priorMinutes:0,historyOnly:false};
  const b={...p,id:'2',name:'B',shoot:null,shootGrade:null,threat:3.5,threatGrade:100,current3PA:9,current3PM:3,effective3PA:9};
  const c={...p,id:'3',name:'C',shoot:null,shootGrade:null,threat:null,threatGrade:null};
  const a=review({players:[p,b,c]},1);
  if(a.kstate.length!==3||a.shootingLeaders[0].id!=='1'||a.threatLeaders[0].id!=='2'||a.distribution.threat.at100!==2||a.highVolumeLowAccuracy.count!==2||a.newcomers.withoutShooting[0].id!=='2'||a.threatWithoutShooting!==1||review({players:[]}).distribution.shoot.median!==null)throw Error('Review self-test failed');
  return '8 review assertions passed';
}
module.exports={review,selfTest};
if(require.main===module){
  const [stats,roster]=process.argv.slice(2);
  if(stats==='--self-test')console.log(selfTest());
  else {if(!stats||!roster)throw Error('Usage: node review_grades_v01.cjs STATS.csv ROSTER.json');const fs=require('node:fs'),{parseCSV}=require('./extract.cjs'),base=require('./espn_shooting_research.cjs'),{gradeRun}=require('./shooting_grades_v01.cjs');console.log(JSON.stringify(review(gradeRun(parseCSV(fs.readFileSync(stats,'utf8')),JSON.parse(fs.readFileSync(roster,'utf8')),base)),null,2));}
}
