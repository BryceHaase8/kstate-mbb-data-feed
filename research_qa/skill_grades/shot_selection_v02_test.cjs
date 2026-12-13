'use strict';
const assert=require('node:assert/strict'),V=require('./shot_selection_v02.cjs');
const audit=require('./synergy_audit.cjs'),{extractReport}=require('./synergy_extract.cjs');
const idx=audit.indexRoster({rosterSeason:2027,teams:{1:'A'},players:[['10','X','1']]},2027);
const header='Player,Team,Total Shots,FG Made,FG Att,FG Miss,2 FG Made,2 FG Att,3 FG Made,3 FG Att';
const read=(line,proveZeroThree=true)=>extractReport(header+'\nX,A,9,'+line,
 'Player Offense/3PT Contest/0+ Feet.csv',idx,2027,audit,{proveZeroThree}).rows[0]?.shooting.three;
assert.equal(read(',9,9,,1,,8',false),undefined);
assert.equal(read(',9,9,,1,,8').makes,0);
assert.equal(read('1,9,8,1,2,,7').makes,0);
assert.equal(read('1,9,8,,2,,7'),undefined);
assert.equal(read(',9,9,,1,,10'),undefined);
assert.equal(read(',9,,,1,,8'),undefined);
if(process.argv[2]){
 const a=V.load(...process.argv.slice(2)),r=V.run(a);
 assert.equal(r.players.length,5587);
 const b={...a,people:a.people.slice().reverse()};
 const again=V.score(b,r.model).reverse();
 for(const [i,p] of r.players.entries()){
  assert.deepEqual(p,again[i]);
  if(!p.n)assert.equal(p.grade,55);
  if(!p.reports)assert.equal(p.grade,p.roleGrade);
  assert(p.reports<=4);
 }
 const changed={...a,people:a.people.map(p=>({...p,shots:p.shots.map(s=>s.date==='2026-12-11'?{...s,made:1-s.made}:s)}))};
 assert.deepEqual(V.score(changed,r.model),r.players);
 console.log(r.summary);
}
console.log('Shot Selection v0.2 checks passed');
