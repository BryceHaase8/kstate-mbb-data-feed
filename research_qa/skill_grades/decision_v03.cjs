// Development lock for observed action value only. No film input required.
'use strict';
const assert=require('node:assert/strict');
const V=require('./decision_v02.cjs'),{first,last}=require('./decision_data.cjs');
function finalize(rows){
 const players=rows.map(p=>{
  const grade=p.n?p.proxy:55;
  assert(Number.isInteger(grade)&&grade>=0&&grade<=100);
  const actions=Object.fromEntries(Object.entries(p.actions).map(([k,a])=>[k,{
   grade:a.score,estimatedOutcomes:a.n,passShare:a.pass,unclassified:a.unclassified
  }]));
  return {key:p.key,name:p.name,team:p.team,grade,percentile:null,evidence:p.evidence,
   primary:p.primary,actions,flags:{limited:p.n>0&&p.n<20,neutral:!p.n,
    divergent:p.spread!==null&&p.spread>=25,turnoverSensitive:p.reviewRisk,
    incomplete:Object.values(p.actions).some(a=>a.unclassified>.2)}};
 });
 assert.equal(new Set(players.map(p=>p.key)).size,players.length);
 const pool=players.filter(p=>!p.flags.neutral).sort((a,b)=>a.grade-b.grade);
 for(let i=0,j;i<pool.length;i=j){
  j=i+1;while(j<pool.length&&pool[j].grade===pool[i].grade)j++;
  for(let k=i;k<j;k++)pool[k].percentile=Math.round(50*(i+j)/pool.length);
 }
 return players;
}
function score(people,model,date=last){return finalize(V.score(people,model,date));}
function run(people){
 const model=V.fit(people),early=V.score(people,model,first),late=V.score(people,model,last);
 const players=finalize(late);
 const pairs=people.flatMap((p,i)=>early[i].n>=20&&late[i].n>=20&&p.logs.some(g=>g[0]>first&&g[0]<=last)?[[early[i],late[i]]]:[]);
 const stability={};
 for(const field of ['previous','pooled','proxy']){
  const moves=pairs.map(([a,b])=>Math.abs(b[field]-a[field]));
  stability[field]={n:moves.length,mean:moves.length?moves.reduce((a,b)=>a+b,0)/moves.length:null,
   large:moves.filter(v=>v>=15).length};
 }
 const count=f=>players.filter(f).length;
 return {model,players,summary:{n:players.length,observed:count(p=>p.evidence==='observed'),
  limited:count(p=>p.flags.limited),neutral:count(p=>p.flags.neutral),divergent:count(p=>p.flags.divergent),
  high:count(p=>p.grade>=90),highLimited:count(p=>p.grade>=90&&p.flags.limited),stability}};
}
module.exports={load:V.load,fit:V.fit,score,run};
if(require.main===module)console.log(run(V.load(...process.argv.slice(2))).summary);
