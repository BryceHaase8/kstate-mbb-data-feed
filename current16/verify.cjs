const a=require('node:assert/strict'),T=require('./tournament'),cfg=require('./tournament.json')
const draws=Array.from({length:500},(_,i)=>({margin:i%12,wins:15,wab:i%7-3}))
const opp=Array(15).fill(10)
;(async()=>{
 let data,local
 const storage={getItem:()=>local,setItem:(_,v)=>local=v}
 const t=T.open(storage,async()=>({ok:true,json:async()=>data}))
 const b=t.shadow(draws,opp)
 a.deepEqual(b,t.shadow(draws,opp))
 data={...cfg,revision:2,intercept:0}
 a.ok(await t.refresh())
 a.ok(t.shadow(draws,opp).scenarios[1]>b.scenarios[1])
 for(const v of [cfg,{...cfg,revision:3,season:2027},{...cfg,revision:3,shifts:[0,2,1]},null]){
  data=v;a.equal(await t.refresh(),false)
 }
 const offline=T.open(storage,async()=>{throw Error()})
 a.equal(await offline.refresh(),false);a.equal(offline.revision,2)
 console.log('Tournament checks passed')
})()
