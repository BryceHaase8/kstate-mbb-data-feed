const assert=require('node:assert/strict'),feed=JSON.parse(require('fs').readFileSync(process.argv[2])),init=require('./strategy')
for(const level of Object.keys(feed.levels)){
 const m=init(feed,12000000,level)
 assert(m.available&&!init(feed,500000,level).available)
 const plan=feed.levels[level]
 assert(Math.abs(plan.slots.reduce((s,[c,i])=>s+40*c,0)-plan.cost)<.01)
 assert(Math.abs(plan.slots.reduce((s,[c,i])=>s+i,0)+plan.gap-feed.target)<1e-8)
 for(const [id,p] of Object.entries(feed.players)){
  const x=m.quote(id)
  assert.equal(p.prices.length,6)
  assert(x.market>=x.current)
  assert.equal(m.quote(id,[[1,0]]).value,0)
  assert.equal(m.quote(id,[[1,41]]).value,null)
  assert.equal(m.quote(id,[[1,20],[2,10]]).value,m.quote(id,[[1,30]]).value)
  if(x.value!==null)assert.equal(x.value,Math.round(x.share*12000000))
 }
}
require('./highs.js')().then(h=>{
 const solve=require('./engine')
 const pool=Array.from({length:10},(_,i)=>({id:String(i),impact:1,spots:[1+i%5],cost:100,lock:20}))
 assert.equal(solve(h,pool,{count:10,budget:1000}).em,5)
 assert.equal(solve(h,pool,{count:10,budget:999}),null)
 console.log('Verified prices, valuations and solver')
})
