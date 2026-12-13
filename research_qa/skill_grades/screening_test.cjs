'use strict';
const assert=require('node:assert/strict'),V=require('./screening_v01.cjs');
const a=V.load(...process.argv.slice(2)),m=V.fit(a),p=V.score(a,m);
assert.equal(new Set(p.map(r=>r.key)).size,5587);
assert.equal(p.length,5587);
assert.equal(p.filter(r=>r.n).length,4231);
assert.deepEqual(V.fit(a.filter(r=>!V.held(r))),m);
assert.deepEqual(V.fit(a.map(r=>({...r,reports:{...r.reports,[V.end]:{}}}))),m);
assert.deepEqual(V.score(a,JSON.parse(JSON.stringify(m))),p);
assert.equal(V.points({n:3,ppc:.667}),2);
assert.equal(V.points({n:1100,ppc:1}),1100);
for(const ppc of [null,-1,NaN,5,.5])assert.equal(V.points({n:3,ppc}),null);
const fake=(n,ppc)=>({...a[0],reports:{[V.end]:{all:{n,ppc},roll:{n:50,ppc:3}}}});
const run=(n,ppc)=>V.score([fake(n,ppc)],m)[0];
assert.equal(run(0,0).grade,55);
assert.equal(run(0,0).percentile,null);
assert(run(30,0).grade<run(30,1).grade);
assert(run(1,3).grade<run(30,3).grade);
assert.equal(run(1,0).evidence,'limited');
assert.equal(V.score([fake(20,1)],m,V.start)[0].grade,55);
assert.equal(V.score([fake(20,1),{...fake(20,1),key:'x'}],m)[0].percentile,50);
let max=0;
for(const r of p){
 if(!r.n){assert.equal(r.grade,55);assert.equal(r.percentile,null);continue;}
 assert(Number.isFinite(r.context.all.touch));
 assert(r.percentile>=0&&r.percentile<=100);
 const y=V.points(r.context.all);
 const grade=pts=>run(r.n+1,Math.round((y+pts)*1000/(r.n+1))/1000).grade;
 assert(grade(2)>=grade(0));
 max=Math.max(max,grade(2)-grade(0));
}
console.log('National checks passed, max grade swing for made two vs miss',max);
