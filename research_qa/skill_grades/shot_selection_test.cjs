'use strict';
const assert=require('node:assert/strict'),V=require('./shot_selection_v01.cjs');
const m={shrink:30,slope:.5,strength:50};
const ref={counts:{three:50,Rim:50},points:110,n:100};
const row={date:'2026-11-20',v:3,q:.33,z:'three',prior3:.08,h:.08,n:0,d:0,y:1};
const evaluate=a=>V.evaluate(a,m,ref);
assert(evaluate([row]).margin>evaluate([row]).generic);
assert.deepEqual(evaluate([row,row]),evaluate([{...row,y:0},{...row,y:0}]));
assert.equal(evaluate([]).national,null);
assert(Math.abs(evaluate([row,{...row,z:'Rim',v:2,h:0}]).fit)<1e-10);
if(process.argv[2]){
 const a=V.load(...process.argv.slice(2)),{summary,players,model}=V.run(a);
 assert.equal(players.length,5587);
 const changed=a.map(p=>({...p,shots:p.shots.map(s=>s.date>'2026-11-21'||+p.id%128>=96?{...s,made:1-s.made}:s)}));
 const other=V.fit(changed);
 assert.deepEqual(other.points,model.points);
 assert.equal(other.strength,model.strength);
 assert.equal(other.slope,model.slope);
 const reversed=V.score(a.slice().reverse(),model).reverse();
 assert.deepEqual(reversed,players);
 for(const p of players){
  if(!p.n)assert.equal(p.grade,55);
  else assert(p.percentile>=0&&p.percentile<=100);
 }
 const last=a.map(p=>({...p,shots:p.shots.map(s=>s.date==='2026-12-11'?{...s,made:1-s.made}:s)}));
 assert.deepEqual(V.score(last,model),players);
 console.log(JSON.stringify(summary));
}
console.log('Shot Selection checks passed');
