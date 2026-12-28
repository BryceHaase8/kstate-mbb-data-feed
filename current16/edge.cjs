const assert=require('node:assert/strict'),{open}=require('./negotiation')
const active=Array.from({length:10},(_,i)=>({id:'p'+i,m:20,cost:100,split:[[1+i%5,20]],spots:[1+i%5,1+(i+1)%5],lock:i===5?20:0}))
const board=[{id:'x',board:true,availability:'likely',eligible:true,impact:1,spots:[1],cost:40}]
const c={active,board,cap:1000,limit:1,snapshot:'f',sidebar:{wab:-2},project:r=>({wab:r.some(p=>p.id==='x')?-1:-2})}
;(async()=>{
 const run=async opts=>(await open({...c,...opts}).range('p1',[130])).steps.at(-1)
 const s=await run({flex:true})
 assert.equal(s.alternatives.find(p=>p.changes[0].shift).changes[0].shift.id,'p0')
 assert.equal(s.selected.rows[5].m,20)
 assert.equal((await run({})).selected.changes[0].out.id,'p0')
 const x=await run({project:r=>r.some(p=>p.id==='x')?{adjO:101}:{wab:-2}})
 assert.equal(x.state,'missing');assert.equal(x.selected,null)
 const p=await open({...c,active:active.slice(1)}).range('p1',[100],{openings:[[[1,20]]]})
 assert.equal(p.steps[0].baseline.metrics,null)
 assert.equal(p.steps[0].alternatives[0].metrics.wab,-1)
 const session=open({...c,project:async r=>{if(r.some(p=>p.id==='x'))session.close();return c.project(r)}})
 await assert.rejects(session.range('p1',[130]),/cancelled/)
 console.log('Role, missing, openings, cancellation passed')
})()
