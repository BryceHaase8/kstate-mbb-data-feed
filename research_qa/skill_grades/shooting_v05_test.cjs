'use strict';
const assert=require('node:assert/strict');
const {complete}=require('./shooting_grades_v05.cjs');
const base=require('./espn_shooting_research.cjs');
const model={shoot:{slope:1},threat:{rate:4}};
const blank={ability:.3,effective3PA:0,effectiveFTA:0,rate:null,currentMinutes:0,priorMinutes:0,shoot:null,threat:null};
const unknown=complete(blank,model);
assert.equal(unknown.shootingEvidence,'population_only');
assert.equal(unknown.volumeEvidence,'population_only');
assert.equal(unknown.threat,1.2);
assert.equal(unknown.shootConfidence,'very_low');
const zero=complete({...blank,currentMinutes:200,rate:0},model);
assert.equal(zero.shoot,.3);
assert.equal(zero.threat,0);
assert.equal(zero.volumeEvidence,'current_minutes');
const ft=complete({...blank,effectiveFTA:20,ability:.27},model);
assert.equal(ft.shootingEvidence,'free_throw_only');
assert.equal(ft.shoot,.27);
const past=complete({...blank,priorMinutes:80,rate:2,effective3PA:6},model);
assert.equal(past.volumeEvidence,'history_only');
assert.equal(past.shootingEvidence,'observed_threes');
assert.equal(past.threat,.6);
console.log('12 assertions passed');
// Reused 2026 test season. No current context projected backwards.
if(process.argv[2]){
 const {readGit}=require('./national_run.cjs');
 const load=f=>readGit(process.argv[2],'f83b6961d06270bcdd20068c131fa5a612df60ce','data/'+f).text;
 const {by}=base.prepare(require('./extract.cjs').parseCSV(load('current_player_season_stats.csv')),
   JSON.parse(load('roster_2027_advanced.json')));
 const {shoot,threat}=base.train(by);
 const group=base.pairs(by).filter(r=>r.t.season===2026&&base.evidence(r.ls,r.year,shoot.decay).a===0);
 const active=group.filter(r=>r.t.a>0);
 const mae=(arr,fn)=>arr.reduce((s,r)=>s+Math.abs(fn(r)),0)/arr.length;
 const ability=r=>base.predict(base.evidence(r.ls,r.year,shoot.decay),shoot);
 const rate=r=>base.volume(base.evidence(r.ls,r.year,threat.decay),threat);
 console.log({zeroPrior:group.length,attempted:active.length,
  accuracyMAEpp:100*mae(active,r=>ability(r)-r.t.k/r.t.a),
  pooledMAEpp:100*mae(active,r=>shoot.mu-r.t.k/r.t.a),
  threatMAE:mae(group,r=>ability(r)*rate(r)-40*r.t.k/r.t.m),
  pooledThreatMAE:mae(group,r=>shoot.mu*threat.rate-40*r.t.k/r.t.m)});
}
