'use strict';
const assert=require('node:assert/strict'),V=require('./decision_v03.cjs');
const a=V.load(...process.argv.slice(2)),{model,players,summary}=V.run(a);
assert.equal(players.length,5587);
assert.deepEqual(V.score(a.slice().reverse(),JSON.parse(JSON.stringify(model))).reverse(),players);
const old=require('./decision_v02.cjs').score(a,model);
for(const [i,p] of players.entries()){
 assert.equal(p.grade,old[i].proxy);
 assert(!('review' in p));
 if(p.flags.neutral){
  assert.equal(p.grade,55);assert.equal(p.percentile,null);
 }else{
  assert(p.percentile>=0&&p.percentile<=100);
  const values=Object.values(p.actions).map(t=>t.grade);
  assert(p.grade>=Math.min(...values)&&p.grade<=Math.max(...values));
 }
}
assert.equal(summary.neutral+summary.observed+summary.limited,players.length);
console.log(summary);
