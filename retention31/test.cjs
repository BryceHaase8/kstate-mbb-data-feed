const a=require('node:assert/strict'),R=require('./retention31'),fixture=require('./fixture'),P=require('./performance')
;(async()=>{
 a.deepEqual(R.stats([1,2,3,4,5,6,7,8]),{min:1,q1:2.75,median:4.5,q3:6.25,max:8,thin:false})
 a.equal(R.stats([1,3]).q1,null)
 const strong={id:'robust',funded:16,zero:15,q1:.8,median:1,flex:0}
 a.equal(R.choose([strong,{...strong,id:'fragile',funded:8,zero:8,median:9}]).leader,'robust')
 const c=fixture(),s=R.open(c)
 a.equal(s.counts().cores,466)
 await s.run({limit:0})
 a.equal(s.counts().calls,0)
 a.equal(s.summary().find(x=>x.id==='["r0","r1","r2","r3","r4","r5"]').budget,0)
 await a.rejects(s.run({progress:()=>s.cancel()}),{name:'AbortError'})
 a.equal(s.counts().unique,1)
 await s.run({limit:1000,phase:'select'})
 const before=s.leaders().map(r=>r.leader)
 await s.run({limit:1000})
 a.deepEqual(before,s.leaders().map(r=>r.leader))
 await s.run({ids:s.panel(),phase:'select',limit:1000})
 for(const p of c.returners){
  const t=s.matched(p.id);a.ok(t.covered>=4)
  for(const x of t.pairs)a.equal(x.onlyIn+x.onlyOut+x.both+x.neither,16)
 }
 for(const x of s.summary()){
  a.equal(x.funded+x.incomplete,16)
  const r=s.detail(x.id,0)
  if(r.reason)continue
  a.equal(r.rows.length,11);a.equal(new Set(r.rows.map(p=>p.id)).size,11)
  a.equal(r.rows.reduce((n,p)=>n+p.m,0),200)
  a.ok(x.names.every(i=>r.rows.some(p=>p.id===i)))
  a.deepEqual(r.rows.slice(0,5),c.fixed)
  a.equal(r.rows.reduce((n,p)=>n+p.cost,0)+r.left,c.cap)
  if(r.metrics)a.deepEqual(r.metrics,c.project(r.rows.filter(p=>p.m)))
 }
 const b=R.open(c);await b.run({limit:1000})
 a.deepEqual(b.leaders(),s.leaders())
 const v=b.detail('[]',0)
 const group=Object.fromEntries(v.rows.map(p=>[p.id,'incoming']))
 const perf=P.evaluate(v,{group,scale:{incoming:1.5,returning:1}})
 a.equal(perf.swings.reduce((n,y)=>n+y),0)
 const narrow=fixture();narrow.board=narrow.board.slice(0,5)
 const u=R.open(narrow);await u.run({limit:0});a.equal(u.detail('[]',0).reason,'opening')
 const d=fixture();d.returners[0].status='must';d.returners[1].status='out';d.returners[1].exit=100000;d.returners[0].fixedSlot='s0';d.reserve=50000;d.outside=100000
 const z=R.open(d);await z.run({limit:0})
 a.ok(z.summary().every(x=>x.names.includes('r0')&&!x.names.includes('r1')))
 a.equal(z.summary()[0].budget,4900000)
 const e=fixture();let valid=true
 const m=R.open({...e,isCurrent:()=>valid});valid=false;a.throws(()=>m.summary())
 for(const [home,away] of [[4,0],[0,4]]){
  const f=fixture();f.board.forEach(p=>{p.impact=away;p.cost=500000});f.returners.forEach(p=>p.impact=home)
  const t=R.open(f);await t.run({limit:2000})
  const l=t.leaders();a.equal(l[6].rows[0].median>l[0].rows[0].median,home>away)
 }
 console.log('Retention checks passed')
})()
