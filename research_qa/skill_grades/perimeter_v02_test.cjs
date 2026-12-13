'use strict';
const assert=require('node:assert/strict');
const W=require('./perimeter_v02.cjs'),S=require('./screening_v01.cjs');
const {latest}=require('./perimeter_validation.cjs');
const {review}=require('./perimeter_v02_review.cjs');
const a=W.load(...process.argv.slice(2)),m=W.fit(a),rows=W.score(a,m);
require('./perimeter_test.cjs').test(a);
assert.deepEqual(m,W.fit(a.filter(r=>!S.held(r))));
assert.deepEqual(m,W.fit(a.map(r=>({...r,reports:{[S.anchor]:r.reports[S.anchor]}}))));
assert.deepEqual(rows,W.score(a,JSON.parse(JSON.stringify(m))));
assert.equal(rows.length,5587);
assert.equal(new Set(rows.map(r=>r.key)).size,5587);
for(const r of rows){
 assert(Number.isInteger(r.grade)&&r.grade>=0&&r.grade<=100);
 if(r.evidence==='population')assert(r.grade===55&&r.percentile===null);
 for(const t of Object.values(r.parts)){
  assert(t.expected>=0&&t.expected<=1&&t.reliability>=0&&t.reliability<=1);
 }
}
const d={n:20,rim:25,foul:10,turnover:10,ppc:.8};
const fake=(key,drive,screen,iso)=>({key,team:'X',reports:{[latest.through]:{drive,screen,iso}}});
const run=(drive,screen=d,iso=d)=>W.score([fake('x',drive,screen,iso),fake('y',d,d,d)],m)[0];
const base=run(d);
for(const k of ['rim','foul']){
 const worse=run({...d,[k]:d[k]+10});
 assert(worse.parts.drive.grade<base.parts.drive.grade);
 assert.equal(worse.parts.drive.baseline,base.parts.drive.baseline);
 assert.deepEqual(worse.parts.screen,base.parts.screen);
}
assert.deepEqual(run(d,{...d,rim:70}).parts.drive,base.parts.drive);
assert.equal(run({...d,ppc:3}).grade,base.grade);
assert.equal(run(null,null,null).grade,55);
assert.equal(run(null,d,null).evidence,'population');
assert.equal(run(null,null,d).evidence,'support_only');
assert.equal(run(d,{...d,rim:70}).grade,base.grade);
const date=latest.through,result=review(a);
assert.equal(result.results.drive.n,4254);
assert.equal(result.v1.regular,result.v2.regular);
const removed=a.map(p=>({...p,reports:{[date]:{...p.reports[date],screen:undefined}}}));
assert.deepEqual(W.score(removed,m).map(r=>[r.grade,r.percentile]),rows.map(r=>[r.grade,r.percentile]));
console.dir(result,{depth:6});
