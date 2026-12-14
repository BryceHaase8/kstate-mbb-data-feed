const assert=require('node:assert/strict');
const estimate=require('node:vm').runInNewContext(require('node:fs').readFileSync(__dirname+'/bid.js','utf8')+';rosterBidEstimate');
for(const x of [NaN,null,Infinity,undefined])assert.equal(estimate(x),null);
let last=0;
for(let i=-5000;i<=5000;i++){
 const b=estimate(i/100);
 assert(b.total>last&&b.total<=100&&b.historical<=b.total&&b.total<=b.allExtra);
 assert(b.automatic+b.atLarge===b.total&&b.atLarge>=0);
 last=b.total;
}
for(const x of [3.25331815,4.4747243,10,15,20])console.log(x,estimate(x));
