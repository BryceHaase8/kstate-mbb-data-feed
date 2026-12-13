'use strict';
const assert=require('node:assert/strict');
const V=require('./playmaking_v01.cjs');
const g={date:'2026-12-10',min:40,ast:4,linked:4,rim:2,three:1};
const p={key:'1:2',reports:{},logs:[g,{...g,date:'2026-12-11'}]};
assert.deepEqual(V.stats(p,g.date),{min:40,ast:4,linked:4,rim:2,three:1});
assert.equal(V.stats({...p,logs:[{...g,linked:3}]},g.date).linked,0);
const route='Pass To 2PA Freq';
const sample=v=>({...p,reports:{[g.date]:{post:{n:10,rates:{[route]:v}}}}});
assert.equal(V.features(sample(20),g,g.date)['post/'+route],2);
assert.deepEqual(V.features(p,{min:0},g.date),{});
if(process.argv[2]){
 const a=require('./playmaking_data.cjs').load(...process.argv.slice(2));
 const {players,model,summary}=V.run(a);
 assert.equal(players.length,5587);
 assert.equal(model.cols.length,10);
 assert(model.beta[0]>0);
 assert.deepEqual(V.score(a.slice().reverse(),JSON.parse(JSON.stringify(model))).reverse(),players);
 const changed=a.map(p=>Number(p.key.split(':')[0])%128>=96?{...p,logs:[]}:
  {...p,logs:p.logs.filter(g=>g.date<='2026-12-10')});
 assert.deepEqual(V.fit(changed),model);
 for(const q of players){
  if(q.evidence==='population')assert.equal(q.grade,55);
  if(!Object.keys(q.signals).length)assert.equal(q.rate,q.baseline);
 }
 assert(V.score([sample(70)],model)[0].rate>=V.score([sample(5)],model)[0].rate);
 console.log(summary);
}
console.log('Playmaking checks passed');
