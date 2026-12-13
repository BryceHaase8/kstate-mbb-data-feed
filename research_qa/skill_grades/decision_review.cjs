'use strict';
const assert=require('node:assert/strict');
function correlation(rows,x,y){
 const avg=f=>rows.reduce((s,r)=>s+f(r),0)/rows.length;
 const a=avg(x),b=avg(y);
 return avg(p=>(x(p)-a)*(y(p)-b))/Math.sqrt(avg(p=>(x(p)-a)**2)*avg(p=>(y(p)-b)**2));
}
function review(players,play,selection){
 const map=a=>new Map(a.map(p=>[p.key,p.grade]));
 const assists=map(play),shots=map(selection);
 const rows=players.filter(p=>p.n>=20&&p.workload.min>0&&shots.has(p.key)&&assists.has(p.key));
 assert(rows.length>100);
 const proxy=p=>p.proxy;
 return {n:rows.length,playmaking:correlation(rows,proxy,p=>assists.get(p.key)),
  selection:correlation(rows,proxy,p=>shots.get(p.key)),
  turnoverPer40:correlation(rows,proxy,p=>40*p.workload.tov/p.workload.min)};
}
module.exports={review};
if(require.main===module){
 const args=process.argv.slice(2),V=require('./shot_selection_v02.cjs');
 const players=require('./decision_v01.cjs').run(require('./decision_data.cjs').load(...args)).players;
 const play=require('./playmaking_v01.cjs').run(require('./playmaking_data.cjs').load(...args)).players;
 console.log(review(players,play,V.run(V.load(...args)).players));
}
