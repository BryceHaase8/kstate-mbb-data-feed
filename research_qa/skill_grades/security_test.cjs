'use strict';
const assert=require('node:assert/strict');
const D=require('./security_data.cjs'),V=require('./security_v01.cjs');
assert.equal(D.classify('A bad pass\nturnover'),'pass');
assert.equal(D.classify('A turnover'),'other');
assert.equal(D.classify('A lost ball turnover'),'lost');
assert.equal(D.classify('Team shot clock turnover'),'other');
assert.equal(V.expected([40,2,1,6,1],[1,1,1,1]),10);
assert.equal(V.expected([40,2,7,6,1],[1,1,1,1]),10);
const m={b:[1,.1,.1,.1],fresh:100};
assert(V.margin({},[40,1,0,10,2],m)>V.margin({},[40,1,2,10,2],m));
if(process.argv[2]){
 const a=D.load(...process.argv.slice(2)),{players,model,summary}=V.run(a);
 assert.equal(players.length,5587);
 assert.deepEqual(V.score(a.slice().reverse(),JSON.parse(JSON.stringify(model))).reverse(),players);
 const train=a.filter(p=>+p.key.split(':')[0]%128<96).map(p=>({...p,logs:p.logs.filter(g=>g[0]<='2026-12-10'),
  reports:{'2026-12-07':p.reports['2026-12-07']}}));
 assert.deepEqual(V.fit(train),model);
 for(const p of players){
  if(p.evidence==='population')assert.equal(p.grade,55);
  if(!Object.keys(p.actions).length)assert.equal(p.grade,p.without);
  assert(p.expected>=0&&p.pass+p.lost<=p.attributed&&p.attributed<=p.tov);
 }
 assert.equal(V.score(a.map(p=>({...p,events:[],reports:{}})),model).filter((q,i)=>players[i].without!==q.grade).length,0);
 console.log(summary);
}
console.log('Ball Security checks passed');
