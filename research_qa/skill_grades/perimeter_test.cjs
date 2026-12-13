'use strict';
const assert=require('node:assert/strict');
const V=require('./perimeter_v01.cjs'),S=require('./screening_v01.cjs');
function test(a){
 const m=V.fit(a),p=V.score(a,m);
 assert.equal(p.length,5587);
 assert.equal(new Set(p.map(r=>r.key)).size,p.length);
 assert.equal(S.sum(p,r=>r.n),72662);
 assert.deepEqual(m,V.fit(a.filter(r=>!S.held(r))));
 assert.deepEqual(m,V.fit(a.map(r=>({...r,reports:{...r.reports,[S.end]:{}}}))));
 assert.deepEqual(p,V.score(a,JSON.parse(JSON.stringify(m))));
 for(const r of p){
  if(r.evidence==='population'){assert.equal(r.grade,55);assert.equal(r.percentile,null);}
  else assert(r.percentile>=0&&r.percentile<=100);
 }
 const drive={n:20,rim:25,foul:10,turnover:10,ppc:1};
 for(const rim of [null,NaN,-1,2,95])assert.equal(V.counts({...drive,rim}),null);
 const fake=(key,d)=>({key,team:'X',reports:{[S.end]:{drive:d}}});
 const get=d=>V.score([fake('a',{...drive,...d}),fake('b',drive)],m)[0];
 const r=get({});
 assert.equal(r.grade,get({ppc:3}).grade);
 assert(r.containment>get({rim:30}).containment);
 assert(r.containment>get({foul:15}).containment);
 assert(r.containment<get({turnover:15}).containment);
 assert.equal(r.teamBaseline,get({rim:40}).teamBaseline);
 assert.equal(V.score([fake('a',drive)],m,S.anchor)[0].grade,55);
 assert.equal(V.score([fake('a',drive),fake('b',drive)],m)[0].percentile,50);
 assert.equal(V.score([{key:'q',team:'X',reports:{[S.end]:{screen:drive}}}],m)[0].evidence,'support_only');
 console.log('Perimeter checks passed');
}
module.exports={test};
if(require.main===module){
 const a=V.load(...process.argv.slice(2));
 test(a);
 console.dir(require('./perimeter_review.cjs').review(a),{depth:5});
}
