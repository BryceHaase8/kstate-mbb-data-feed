'use strict';
const assert=require('node:assert/strict');
const V=require('./perimeter_v01.cjs'),T=require('./perimeter_validation.cjs');
const {diagnostics}=require('./perimeter_diagnostics.cjs');
const a=T.load(...process.argv.slice(2)),m=V.fit(a),date=T.latest.through;
require('./perimeter_test.cjs').test(a);
const r=T.validate(a),p=diagnostics(a,m,date);
assert.deepEqual(p.map(({without,sensitive,validation,...v})=>v),V.score(a,m,date));
assert.equal(r.all.n,4254);
assert.equal(r.all.n,r.diagnostics.out.drive.chances);
assert.equal(r.all.players,r.bands[0].players+r.bands[45].players+r.bands[65].players);
assert.equal(r.all.n,r.bands[0].n+r.bands[45].n+r.bands[65].n);
assert.equal(p.filter(x=>x.n>=20&&x.sensitive.includes('screen')).length,r.diagnostics.regular[2]);
for(const row of p){
 assert.equal(row.validation,'descriptive_only');
 for(const [k,v] of Object.entries(row.without))assert.equal(row.sensitive.includes(k),Math.abs(row.grade-v)>=10);
}
for(const t of Object.values(r.diagnostics.out)){
 assert(t.rates.every(x=>x>=0&&x<=1));
 assert(t.highMinusLow95.every(Number.isFinite));
}
console.log('Frozen replay, coverage, team comparisons and sensitivity checks passed');
