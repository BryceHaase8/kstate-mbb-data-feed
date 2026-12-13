// DI research only. No raw reports, player records or fitted parameters on stdout.
'use strict';
const assert=require('node:assert/strict');
const {readGit}=require('./national_run.cjs');
const pbp=require('./pbp_extract.cjs'), audit=require('./synergy_audit.cjs');
const aliases=require('./team_aliases.cjs'), {extractReport}=require('./synergy_extract.cjs');
const {grade}=require('./shooting_grades_v02.cjs');
const ESPN='f83b6961d06270bcdd20068c131fa5a612df60ce';
const SYN='e4d71d726cb5a88cef166ea96064e8c9bde6547c';
const CUT='2026-11-21';
const pair=()=>({a:0,k:0});
const add=(x,y)=>({a:x.a+y.a,k:x.k+y.k});
const pct=x=>x.a?x.k/x.a:null;
const total=xs=>xs.reduce(add,pair());
const reports=['Drives/All Drives',...['Cut','P&R Roll Man','Isolation','Offensive Rebounds','Transition'].map(x=>'Play Types/'+x)];
function load(root,syn,observer={}){
 const read=f=>readGit(root,ESPN,f).text;
 const roster=JSON.parse(read('data/roster_2027_advanced.json'));
 const people=new Map(roster.players.map(([id,name,t])=>[id+':'+t,{id:String(id),name,teamId:String(t),
   early:pair(),late:pair(),history:pair(),assisted:0,context:{},hasPBP:false}]));
 assert.equal(people.size,roster.players.length);
 const stats=require('./extract.cjs').parseCSV(read('data/current_player_season_stats.csv'));
 const {by}=require('./espn_shooting_research.cjs').prepare(stats,roster);
 observer.history?.(roster,by);
 const valid=new Set([...by.values()].flat().filter(r=>r.season<2027&&r.m>0).map(r=>[r.id,r.team,r.season].join(':')));
 const histories=new Map();
 for(const r of stats){
   if(!valid.has([r.athlete_id,r.team_id,r.season].join(':')))continue;
   if(!/^\d+$/.test(r.two_pa)||!/^\d+$/.test(r.two_pm))continue;
   const a=+r.two_pa,k=+r.two_pm;
   if(k>a||a+Number(r.three_pa)!==Number(r.fga)||k+Number(r.three_pm)!==Number(r.fgm))continue;
   histories.set(r.athlete_id,add(histories.get(r.athlete_id)||pair(),{a,k}));
 }
 for(const p of people.values())p.history=histories.get(p.id)||pair();
 const json=(kind,file)=>JSON.parse(read('public/portal_'+kind+'_2027/'+file+'.json'));
 const m=json('shots','manifest'),logs=json('game_logs','manifest');
 pbp.validateManifest(m,2027);assert.equal(m.modulo,logs.modulo);
 const dates=new Map();
 for(let i=0;i<m.modulo;i++){
   const s=json('game_logs','games_'+String(i).padStart(3,'0'));
   pbp.validShard(s,logs,i);
   observer.log?.(s);
   assert.deepEqual(s.fields.slice(0,3),['season','gameId','date']);
   for(const rows of Object.values(s.players))for(const [year,g,d] of rows){
     assert.equal(year,2027);assert.match(d,/^2026-\d\d-\d\d$/);
     if(dates.has(g))assert.equal(dates.get(g),d);
     dates.set(g,d);
   }
 }
 const games=new Set();
 for(let i=0;i<m.modulo;i++){
   const s=json('shots','shots_'+String(i).padStart(3,'0'));
   const empty={schemaVersion:1,season:2027,shard:i,modulo:m.modulo,players:{}};
   const {rows,qa}=pbp.extractPBP(s,empty,empty,{shots:m,onoff:m,positions:m},roster,i);
   assert.equal(qa.quarantinedShotGames,0);
   observer.shots?.(s,rows);
   for(const r of rows){
     const p=people.get(r.athlete_id+':'+r.team_id);
     assert.ok(!p.hasPBP);p.hasPBP=true;
     for(const [g,t,,,made,,,assist,z] of s.players[p.id]){
       if(t!==p.teamId||z!=='Rim')continue;
       assert.ok(dates.has(g),'Missing game date '+g);games.add(g);
       const x=dates.get(g)<=CUT?p.early:p.late;
       x.a++;x.k+=made;if(assist!==null)p.assisted++;
     }
     const rim=r.shots.zones.Rim;
     assert.deepEqual(add(p.early,p.late),{a:rim.attempts,k:rim.makes});
   }
 }
 const idx=aliases.aliasIndex(roster,2027,audit.indexRoster,aliases.aliases,audit.norm);
 const coverage={};
 for(const report of reports){
   const path='Player Offense/'+report+'.csv';
   const {rows}=extractReport(readGit(syn,SYN,path).text,path,idx,2027,audit);
   observer.report?.(report,rows);
   let used=0;
   for(const r of rows){
     const p=people.get(r.athlete_id+':'+r.team_id);
     const two=r.shooting.two;
     if(report===reports[0]){
       const freq=r.rates['Ball Handler FGA At Rim Freq']?.value;
       const ppc=r.rates['Ball Handler FGA At Rim PPC']?.value;
       if(!(freq>0&&Number.isFinite(ppc)))continue;
       p.context[report]={drives:r.opportunity.count,rimFrequencyPct:freq,rimPPC:ppc};
     }else{
       if(!two?.attempts)continue;
       p.context[report]={twoMade:two.makes,twoAttempts:two.attempts};
     }
     used++;
   }
   coverage[report]=used;
 }
 return {people:[...people.values()],coverage,games:games.size};
}
// Beta-binomial marginal likelihood. History affects prior mean only.
function prior(h,m){
 const signal=(h.k-h.a*m.avg)/(h.a+m.half);
 return Math.max(.05,Math.min(.95,m.mu+m.slope*signal));
}
function estimate(x,h,m){
 const weight=x.a/(x.a+m.strength);
 return {probability:(x.k+m.strength*prior(h,m))/(x.a+m.strength),weight};
}
function fit(train,history){
 const avg=pct(total(train.map(p=>p.history))),mu=pct(total(train.map(p=>p.early)));
 assert.ok(avg>0&&avg<1&&mu>0&&mu<1);
 let best,loss=Infinity;
 for(const half of history?[20,60,150,400]:[60])
 for(const slope of history?[0,.25,.5,.75,1,1.25,1.5]:[0])
 for(const strength of [2,4,8,12,16,24,32,48,64,96,128,256]){
   const model={mu,avg,half,slope,strength};
   let l=0;
   for(const p of train){
     const {a,k}=p.early,u=prior(p.history,model);
     // Binomial coefficient cancels across fits.
     for(let i=0;i<a;i++)l+=Math.log(strength+i)-Math.log(i<k?strength*u+i:strength*(1-u)+i-k);
   }
   if(l<loss){best=model;loss=l;}
 }
 return best;
}
function evaluate(test,m,simple){
 const scores={};
 const baseline=p=>estimate(p.early,p.history,simple).probability;
 const candidate=p=>estimate(p.early,p.history,m).probability;
 const brier=(x,q)=>x.k*(1-q)**2+(x.a-x.k)*q*q;
 const n=total(test.map(p=>p.late)).a;
 assert.ok(n>0);
 for(const [name,fn] of Object.entries({pooled:()=>m.mu,raw:p=>pct(p.early)??m.mu,shrink:baseline,history:candidate})){
   let error=0,absolute=0,bias=0;
   for(const p of test){
     const q=fn(p),x=p.late;
     error+=brier(x,q);absolute+=Math.abs(q-pct(x));bias+=q*x.a-x.k;
   }
   scores[name]={brier:error/n,maePP:100*absolute/test.length,biasPP:100*bias/n};
 }
 const diff=scores.history.brier-scores.shrink.brier;
 const residual=test.map(p=>brier(p.late,candidate(p))-brier(p.late,baseline(p))-diff*p.late.a);
 const margin=1.96*Math.sqrt(residual.reduce((s,x)=>s+x*x,0)*test.length/(test.length-1))/n;
 return {players:test.length,attempts:n,scores,paired95:[diff-margin,diff+margin]};
}
function scaleFrom(train,m){
 const a=train.filter(p=>p.early.a>=10).map(p=>estimate(p.early,p.history,m).probability).sort((x,y)=>x-y);
 assert.ok(a.length>=100);
 const points=[[0,0],...[[.05,20],[.25,40],[.5,55],[.75,70],[.9,85],[.97,95],[.995,99]].map(([q,g])=>[a[Math.floor(q*(a.length-1))],g])];
 points.push([Math.min(1,2*points.at(-1)[0]-points.at(-2)[0]),100]);
 for(let i=1;i<points.length;i++)assert.ok(points[i][0]>points[i-1][0]);
 return {points,n:a.length};
}
function profile(p,m,scale){
 const x=add(p.early,p.late),{probability,weight}=estimate(x,p.history,m);
 const evidence=x.a?'rim':m.slope&&p.history.a?'history_only':'population_only';
 assert.ok(p.assisted<=x.k);
 return {id:p.id,teamId:p.teamId,name:p.name,grade:grade(probability,scale),probability,evidence,
   evidenceLabel:!x.a?evidence:weight<.5?"prior_dominant":"rim_dominant",
   directWeight:weight,hasShotRecord:p.hasPBP,rim:p.hasPBP?x:null,
   assistIdShareOfMakes:x.k?p.assisted/x.k:null,context:p.context};
}
function run(input){
 const {people,coverage,games}=input;
 const train=people.filter(p=>+p.id%128<96&&p.early.a);
 const test=people.filter(p=>+p.id%128>=96&&p.late.a);
 const simple=fit(train,false),m=fit(train,true);
 const scale=scaleFrom(train,m);
 const players=people.map(p=>profile(p,m,scale));
 const count=fn=>players.filter(fn).length;
 const pool=players.map(p=>p.probability).sort((a,b)=>a-b);
 const ranks=new Map();
 for(let i=0,j;i<pool.length;i=j){
   j=i+1;while(pool[j]===pool[i])j++;
   ranks.set(pool[i],Math.round(50*(i+j)/pool.length));
 }
 for(const p of players)p.nationalPercentile=ranks.get(p.probability);
 const grades=players.map(p=>p.grade).sort((a,b)=>a-b);
 assert.ok(grades.every(g=>Number.isInteger(g)&&g>=0&&g<=100));
 const summary={games,coverage,profiles:players.length,training:train.length,reference:scale.n,
   shots:total(players.map(p=>p.rim||pair())),noShotRecord:count(p=>!p.hasShotRecord),
   direct:count(p=>p.evidence==='rim'),history:count(p=>p.evidence==='history_only'),
   population:count(p=>p.evidence==='population_only'),tenPlus:count(p=>p.rim?.a>=10),
   historyHigh:count(p=>p.evidence==="history_only"&&p.grade>=90),high:count(p=>p.grade>=90),
   highUnderTen:count(p=>p.grade>=90&&(p.rim?.a??0)<10),
   majorityDirect:count(p=>p.directWeight>=.5),perfect:count(p=>p.grade===100),
   distribution:[0,.1,.25,.5,.75,.9,1].map(q=>grades[Math.floor(q*(grades.length-1))]),
   validation:evaluate(test,m,simple),noEarly:evaluate(test.filter(p=>!p.early.a),m,simple)};
 return {players,summary};
}
module.exports={load,run,profile,estimate,fit,evaluate,scaleFrom};
if(require.main===module)console.log(JSON.stringify(run(load(...process.argv.slice(2))).summary,null,2));
