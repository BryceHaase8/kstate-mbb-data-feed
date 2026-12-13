'use strict';
const assert=require('node:assert/strict'),V=require('./shot_creation_v02.cjs');
const m={mu:4,prior:40,cols:[{key:'postShots',mean:1,sd:1}],beta:[1],points:[[0,0],[4,55],[12,100]]};
const shots=(attempts,makes=0)=>({shots:{attempts,makes}});
const row={min:200,a:80,k:30};
const calc=reports=>V.predict({...row,reports},m);
const solo=shots(45,15),transition=shots(20,10),rebound=shots(10,3);
assert.equal(calc({}).grade,55);
assert.equal(calc({solo:shots(0)}).evidence,'direct');
assert(calc({solo,transition}).rate<calc({solo}).rate);
assert.equal(calc({solo,transition,rebound}).rate,calc({solo,transition}).rate);
assert.equal(calc({solo:shots(15),transition}).discount,0);
assert.equal(calc({solo,transition:shots(40,35)}).transition,null);
assert.equal(calc({solo,transition,postShots:shots(45,15)}).discount,0);
assert(calc({solo:shots(20),postShots:shots(15)}).postSupport>0);
assert.equal(calc({solo:shots(20,5)}).rate,calc({solo:shots(20,15)}).rate);
assert.equal(calc({solo,postShots:shots(20),post:{n:30,rates:{'Ball Handler FGA Hook Freq':50}}}).routes.length,1);
assert.equal(calc({solo,transition}).grade,calc({solo,transition,pick:{n:3,rates:{'Pass To 2PA Freq':100}}}).grade);
if(process.argv[2]){
 const data=V.load(...process.argv.slice(2)),r=V.run(data);
 assert.equal(r.players.length,5587);
 const reversed=V.score(data[1].slice().reverse(),JSON.parse(JSON.stringify(r.model))).reverse();
 r.players.forEach(({previous,...p},i)=>{
  assert.deepEqual(p,reversed[i]);
  if(p.evidence==='population')assert.equal(p.grade,55);
 });
 assert.equal(r.summary.test.n,76);
 console.log(r.summary);
}
console.log('Creation v0.2 checks passed');
