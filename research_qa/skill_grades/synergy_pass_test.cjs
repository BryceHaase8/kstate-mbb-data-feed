'use strict';
const assert=require('node:assert/strict');
const {fit,score,run}=require('./synergy_pass.cjs');
const signals=require('./synergy_signals.cjs');
const {compatible}=require('./shot_making_v02.cjs');
const {families}=require('./shot_context_data.cjs');
const stream=Array.from({length:40},(_,i)=>({k:String(i),b:.5,w:1,y:i%2,skill:'mid',signals:{a:{value:i%2,n:20}}}));
const model=fit(stream);
assert.equal(fit(stream.slice(0,29)).cols.length,0);
assert.equal(fit(stream.map(r=>({...r,k:'1'}))).cols.length,0);
assert.equal(score({...stream[0],signals:{}},model).value,.5);
assert.ok(score(stream[1],model).value>.5);
assert.equal(score({...stream[1],b:1},model).value,1);
assert.equal(score({...stream[0],b:0},model).value,0);
assert.ok(score({...stream[1],signals:{a:{value:1,n:1}}},model).value<score(stream[1],model).value);
const blend=fit(stream.map(r=>({...r,skill:'making',y:100*r.y})));
assert.ok(blend.beta.every(x=>x>=0)&&blend.beta.reduce((a,b)=>a+b,0)<=1);
const profile=signals({box:{3:{a:3,k:1}},splits:{'Spot Up/3':{a:2,k:2},'Off Screen/3':{a:1,k:0}}},
 {'All Drives':{n:10,'Foul Freq':0,'Ball Handler FGA At Rim Freq':0,'Ball Handler FGA At Rim PPC':0}},
 {context:{2:{},3:{}}},families,compatible);
assert.deepEqual(profile.shooting,{'Off Screen':{value:0,n:1}});
assert.equal(profile.pressure['Drive foul'].value,0);
assert.deepEqual(profile.finishing,{});
if(process.argv[2]){
 const x=require('./synergy_pass_data.cjs').load(...process.argv.slice(2));
 const p=require('./synergy_panel.cjs').panel(x);
 const {players,summary}=run(p);
 assert.equal(Object.keys(players).length,5587);
 for(const r of p.rows.filter(r=>!r.date&&!r.n))assert.equal(players[r.k][r.skill].grade,r.g);
 const changed=p.rows.map(r=>r.date&&r.f===0?{...r,y:0}:r);
 const other=run({...p,rows:changed});
 for(const r of p.rows.filter(r=>!r.date&&r.f===0))assert.deepEqual(players[r.k],other.players[r.k]);
 console.log(JSON.stringify(summary));
}
console.log('Synergy pass checks passed');
