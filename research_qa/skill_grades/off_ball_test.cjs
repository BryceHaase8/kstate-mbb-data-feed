'use strict';
const assert=require('node:assert/strict');
const V=require('./off_ball_v01.cjs');
const g={date:'2026-12-10',min:20,a:5,k:2,attempts:5,made:2,assisted:3};
const role={n:3,rate:1,shots:{attempts:3,makes:2}};
const p={key:'1:2',logs:[g],reports:{[g.date]:{cut:role,movement:role}}};
assert.equal(V.stats(p,g.date).points,3);
assert.equal(V.stats({...p,logs:[{...g,made:1}]},g.date).matched,0);
assert.equal(V.stats(p,'2026-12-09').min,0);
assert.deepEqual(V.profile({...p,logs:[{...g,k:1}]},g.date).actions,{});
const m={mu:5,w:50,means:{cut:1},keys:['cut'],beta:{cut:1},intercept:3,weight:.5};
const a=V.profile(p,g.date),r=V.predict(a,m);
assert.equal(r.value,(r.base+r.context)/2);
assert.equal(V.predict({...a,actions:{}},m).value,r.base);
assert.equal(V.predict({...a,actions:{cut:role}},m).value,r.value);
assert(V.predict({...a,actions:{cut:{...role,rate:2}}},m).value>r.value);
if(process.argv[2]){
 const people=V.load(...process.argv.slice(2)),{model,players,summary}=V.run(people);
 assert.equal(players.length,5587);
 assert.deepEqual(V.score(people.slice().reverse(),JSON.parse(JSON.stringify(model))).reverse(),players);
 const fitRows=people.filter(p=>Number(p.key.split(':')[0])%128<96).map(p=>({
  ...p,logs:p.logs.filter(g=>g.date<='2026-12-10'),reports:{...p.reports,'2026-12-10':undefined}
 }));
 assert.deepEqual(V.fit(fitRows),model);
 assert(Object.values(model.beta).every(x=>x>0));
 for(const p of players){
  if(p.evidence==='population'){assert.equal(p.grade,55);assert.equal(p.percentile,null);}
  else assert(p.percentile>=0&&p.percentile<=100);
  assert(p.value>=Math.min(p.base,p.context)-1e-9&&p.value<=Math.max(p.base,p.context)+1e-9);
 }
 console.log(summary);
}
console.log('Off-ball checks passed');
