'use strict';
const assert=require('node:assert/strict');
const P=require('./post_v01.cjs'),V=require('./screening_v01.cjs');
const a=P.load(...process.argv.slice(2)),m=P.fit(a),p=P.score(a,m);
assert.equal(new Set(p.map(r=>r.key)).size,5587);
assert.equal(p.length,5587);
assert.equal(p.filter(r=>r.n).length,2279);
assert.equal(V.sum(p,r=>r.n),15924);
assert.deepEqual(P.fit(a.filter(r=>!V.held(r))),m);
assert.deepEqual(P.fit(a.map(r=>({...r,reports:{...r.reports,[V.end]:{}}}))),m);
assert.deepEqual(P.score(a,JSON.parse(JSON.stringify(m))),p);
const fake=(n,ppc)=>({...a[0],reports:{[V.end]:{all:{n,ppc},tracking:{n:100,passPPC:3}}}});
const run=(n,ppc)=>P.score([fake(n,ppc)],m)[0];
for(const v of [null,NaN,-1,5,.5])assert.equal(run(3,v).grade,55);
assert.equal(run(0,0).percentile,null);
assert.equal(run(1,0).evidence,'limited');
assert(run(15,0).grade<run(15,1).grade);
assert(run(1,2).grade<run(15,2).grade);
assert.equal(P.score([fake(10,2)],m,V.start)[0].grade,55);
assert.equal(P.score([fake(10,2),{...fake(10,2),key:'other'}],m)[0].percentile,50);
assert.equal(P.shares({tracking:{n:3},deep:{n:4}}).deep,undefined);
const only=a.map(r=>({...r,reports:{[V.end]:{all:r.reports[V.end]?.all}}}));
assert.deepEqual(P.score(only,m).map(r=>r.grade),p.map(r=>r.grade));
let max=0,reconciled=0;
for(const r of p){
 if(!r.n){assert.equal(r.grade,55);assert.equal(r.percentile,null);continue;}
 if(r.context.tracking){
  assert.equal(Object.keys(P.shares(r.context)).length,8);
  reconciled++;
 }
 assert(r.percentile>=0&&r.percentile<=100);
 const y=V.points(r.context.all);
 const grade=pts=>run(r.n+1,Math.round((y+pts)*1000/(r.n+1))/1000).grade;
 assert(grade(2)>=grade(0));
 max=Math.max(max,grade(2)-grade(0));
}
console.log({reconciled,max,elite:p.filter(r=>r.grade>=90).length});
