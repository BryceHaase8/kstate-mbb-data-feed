const assert=require('node:assert/strict'),api=require('./bid.js'),config=require('./bid.json')
const opponents=Array.from({length:15},(_,i)=>({id:String(i+1),margin:i+6}))
const samples=Array.from({length:1000},(_,i)=>({margin:9+i%3,wab:i%5-4.63,wins:13+i%5}))
const arg={samples,opponents,mean:-2.63,expectedWins:15,simulations:1000}
const m=api.open(),before=JSON.stringify(arg),r=m.evaluate(arg)
assert.equal(r.ncaaOdds,100*r.odds)
assert.equal(r.total,r.ncaaOdds)
assert(Math.abs(r.total-r.automatic-r.atLarge)<1e-12)
assert(r.historical<=r.total&&r.total<=r.allExtra&&r.total<=100)
assert.deepEqual(r,m.evaluate(arg))
assert.equal(JSON.stringify(arg),before)
for(const change of [{season:2027},{simulations:999},{opponents:opponents.slice(1)},{opponents:opponents.map(()=>opponents[0])},{mean:0},{expectedWins:16},{samples:samples.map(x=>({...x,wab:null}))}])assert.equal(m.evaluate({...arg,...change}),null)
const strong=m.evaluate({...arg,mean:.37,expectedWins:18,samples:samples.map(x=>({...x,wab:x.wab+3,wins:x.wins+3}))})
assert(strong.odds>r.odds)
async function test(){
 let value={...config,revision:3,mode:'shadow'}
 const a=api.open(null,async()=>({ok:true,json:async()=>value}))
 assert.equal(await a.refresh(),false)
 value={...config,revision:3};assert.equal(await a.refresh(),true)
 value=config;assert.equal(await a.refresh(),false)
 assert.equal(a.revision,3)
 console.log('Primary bid checks passed')
}
test().catch(e=>{console.error(e);process.exitCode=1})
