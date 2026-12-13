'use strict';
const assert=require('node:assert/strict');
const V=require('./playmaking_v01.cjs'),R=require('./playmaking_review.cjs');
const data=require('./playmaking_data.cjs').load(...process.argv.slice(2));
const r=R.review(data,R.positions(process.argv[2])),original=V.run(data);
assert.equal(r.rows.length,5587);
assert.equal(r.groups.sparse.length,original.summary.highSparse);
assert.equal(r.summary.sensitivity[1],original.summary.rmse[2]);
assert.equal(r.summary.sensitivity[0],original.summary.rmse[1]);
for(const [i,p] of r.rows.entries()){
 assert.equal(p.grade,original.players[i].grade);
 assert.equal(p.recheck,p.grade>=90&&p.observed.min<100);
 if(!p.observed.ast)assert.equal(p.grade,p.minus);
 if(!Object.keys(p.signals).some(k=>k.includes('/')))assert.equal(p.grade,p.without);
}
console.log(r.summary);
