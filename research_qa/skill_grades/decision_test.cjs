'use strict';
const assert=require('node:assert/strict'),V=require('./decision_v01.cjs'),D=require('./decision_data.cjs');
const r={n:40,mix:{'Pass To 2PA':.25,jump:.25},turnover:10,foul:5,unclassified:.35};
const m={values:{'Pass To 2PA':1.2,jump:.8},mean:.95,prior:20};
assert.equal(V.exposure(r),20);
assert.equal(V.action(r,m).pass,.5);
assert.equal(V.action(r,m).value,1);
assert.equal(V.action({...r,n:0},m),null);
assert.equal(V.action({...r,ppc:{jump:2},turnover:0},m).margin,V.action(r,m).margin);
assert(V.action({...r,n:2},m).margin<V.action(r,m).margin);
const p={key:'1:1',reports:{[D.last]:{pick:r,drive:r}}};
assert.equal(V.profile(p,[{pick:m,drive:m}],D.last).n,20);
if(process.argv[2]){
 const people=D.load(...process.argv.slice(2)),{model,players,summary}=V.run(people);
 assert.equal(players.length,5587);
 assert.deepEqual(V.score(people.slice().reverse(),JSON.parse(JSON.stringify(model))).reverse(),players);
 const reduced=people.filter(p=>Number(p.key.split(':')[0])%128<96).map(p=>({...p,reports:{[D.first]:p.reports[D.first]}}));
 assert.deepEqual(V.fit(reduced),model);
 for(const q of players){
  assert.equal(q.grade,null);
  if(!q.n)assert.equal(q.proxy,55);
  else assert(q.actions[q.primary].pass>=0&&q.actions[q.primary].pass<=1.00001);
 }
 console.log(summary);
}
console.log('Decision evidence checks passed');
