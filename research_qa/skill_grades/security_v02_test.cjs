'use strict';
const assert=require('node:assert/strict');
const V=require('./security_v02.cjs'),old=require('./security_v01.cjs'),R=require('./security_review.cjs');
const a=require('./security_data.cjs').load(...process.argv.slice(2));
const {players,model,summary}=V.run(a),base=old.score(a,model);
const {profiles,summary:checks}=R.review(a,require('./playmaking_review.cjs').positions(process.argv[2]));
assert.equal(players.length,5587);
assert.deepEqual(V.score(a.slice().reverse(),JSON.parse(JSON.stringify(model))).reverse(),players);
players.forEach((p,i)=>{
 assert.equal(p.grade,base[i].grade);
 if(p.neutralHistory!==null)assert.equal(p.neutralHistory,profiles[i].neutral);
 assert.equal(p.pass+p.lost+p.unmatched+p.unclassified,p.tov);
 assert.equal(p.flags.sparse,p.minutes<100);
});
console.log(summary,JSON.stringify(checks));
console.log('Ball Security lock checks passed');
