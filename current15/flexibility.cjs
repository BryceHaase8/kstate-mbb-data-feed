const a=require('node:assert/strict'),{open}=require('./current')
const active=Array.from({length:10},(_,i)=>({id:String(i),split:[[i%5+1,20]],m:20,cost:100,spots:i===1?[2,1]:[i%5+1],eligible:true,impact:1}))
const b={id:'b',availability:'likely',board:true,eligible:true,cost:70,spots:[2],impact:1}
const board=[b,...[{availability:null},{eligible:null},{cost:0},{high:1},{available:false},{impact:null},{board:false},{spots:[6]}].map((x,i)=>({...b,id:'x'+i,...x}))]
const config={active,board,cap:1000,limit:1,project:()=>({wab:0})}
;(async()=>{
const run=opts=>open({...config,...opts}).run({miss:['0']})
a.equal((await run({})).status,'infeasible')
const flex=open({...config,flex:true}),r=await flex.run({miss:['0']})
a.equal(r.best.changes[0].shift.id,'1')
a.deepEqual(r.best.rows[1].split,[[1,20]])
a.deepEqual(r.best.rows[0].split,[[2,20]])
a.equal(r.best.left,30)
a.equal(flex.excluded.length,8)
a.equal(flex.fullInputs().rows.length,11)
a.equal((await run({flex:true,active:active.map(x=>({...x,roleLocked:true}))})).status,'infeasible')
a.deepEqual((await flex.run()).best.rows,active)
console.log('Role flexibility, exclusions and full inputs passed')
})()
