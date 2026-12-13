'use strict';
const assert=require('node:assert/strict');
const I=require('./interior_v01.cjs'),S=require('./screening_v01.cjs');
const {review}=require('./interior_review.cjs');
const a=I.load(...process.argv.slice(2)),date=I.latest.through,m=I.fit(a),p=I.score(a,m);
assert.equal(new Set(p.map(r=>r.key)).size,5587);
assert.equal(p.length,5587);
assert.equal(S.sum(p,r=>r.n),22295);
assert.equal(S.sum(p,r=>r.parts.big?.n??0),64046);
assert.deepEqual(m,I.fit(a.filter(r=>!S.held(r))));
assert.deepEqual(m,I.fit(a.map(r=>({...r,logs:r.logs.filter(g=>g.date<=S.end),
 reports:Object.fromEntries(Object.entries(r.reports).filter(([k])=>k<=S.end))}))));
assert.deepEqual(p,I.score(a,JSON.parse(JSON.stringify(m))));
const bare=a.map(r=>({...r,logs:[],reports:{[date]:{post:r.reports[date]?.post}}}));
assert.deepEqual(p.map(r=>r.grade),I.score(bare,m).map(r=>r.grade));
for(const r of p){
 assert(Number.isInteger(r.grade)&&r.grade>=0&&r.grade<=100);
 if(!r.n){assert.equal(r.grade,55);assert.equal(r.percentile,null);assert.equal(r.forecast,null);}
 else assert(r.forecast>=0&&r.forecast<=1&&r.percentile>=0&&r.percentile<=100);
}
const d={n:20,rim:25,foul:10,turnover:0,ppc:1};
const fake=(key,post)=>({key,team:'X',reports:{[date]:{post,big:d}}});
const run=t=>I.score([fake('a',t),fake('b',d)],m)[0];
for(const k of ['rim','foul']){
 const worse=run({...d,[k]:d[k]+25});
 assert(worse.grade<run(d).grade&&worse.forecast>run(d).forecast);
 assert(Math.abs(worse.parts.post.baseline-run(d).parts.post.baseline)<1e-12);
}
assert.equal(run(d).percentile,50);
assert.equal(run({...d,ppc:3}).grade,run(d).grade);
for(const rim of [-1,2,null,NaN,100])assert.equal(run({...d,rim}).forecast,null);
const result=review(a);
assert.equal(result.checks.post.chances,1135);
console.dir(result,{depth:5});
console.log('Interior checks passed');
