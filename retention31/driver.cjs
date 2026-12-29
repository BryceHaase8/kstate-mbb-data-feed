const A=require('./analysis31'),fixture=require('./fixture'),a=require('node:assert/strict')
;(async()=>{
 const c=fixture(),theory={wab:7.5,rank:4,odds:.991}
 let started=0,cancel=true
 const d=A.create(c,{benchmark:async()=>{started++;return theory},progress:e=>{if(cancel&&e.counts?.calls===1){cancel=false;d.stop()}}})
 a.equal(started,0)
 await a.rejects(d.start(),{name:'AbortError'})
 const result=await d.start()
 a.deepEqual(result.benchmark,theory)
 a.ok(result.leaders.every(x=>x.ready))
 const r=d.session.detail('[]',0);r.rows[0].cost=0
 a.equal(d.session.detail('[]',0).rows[0].cost,1025000)
 a.ok(d.session.matched('r0').covered>=4)
 console.log(result.counts)
})()
