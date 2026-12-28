const a=require('node:assert/strict'),{open}=require('./current')
const active=Array.from({length:10},(_,i)=>({id:String(i),m:20,split:[[i%5+1,20]],cost:i===5?120:100,exit:10,lock:i===9?20:0}))
const row=(id,cost)=>({id,spots:[1],board:true,eligible:true,availability:'likely',cost,impact:1})
const board=[row('A',200),row('B',150),row('C',170),row('D',300),{...row('bad',1),eligible:false}]
const config={active,board,cap:1150,outside:30,limit:1,project:rows=>{
 const ids=rows.map(p=>p.id),wab=ids.includes('A')?1:ids.includes('B')?-.5:-1
 return {wab,ncaaOdds:50+wab*10,rank:50-wab,construction:[{label:'Creation',minutes:wab===1?40:20}]}
}}
;(async()=>{
 const api=open(config),scan=(v,opts)=>api.scan('4',v,opts)
 const x=await scan(150)
 a.deepEqual(x.results.map(q=>q.status),['lost','kept','lost','already short'])
 a.equal(x.results[0].needed,40)
 a.deepEqual(x.delta,{wab:-1.5,rank:1.5,ncaaOdds:-15})
 a.equal(x.before.zeroWab,true);a.equal(x.after.zeroWab,false)
 a.deepEqual(x.needs[0].before,['A']);a.deepEqual(x.needs[0].after,[])
 a.equal(x.excluded.length,1)
 a.equal((await scan(140)).results[2].status,'kept')
 a.equal((await scan(150,{reserve:20})).results[1].status,'lost')
 a.equal((await scan(80)).results[2].status,'kept')
 a.equal((await scan(150,{prices:{'5':120}})).results[1].status,'lost')
 a.equal((await open({...config,limit:0}).scan('4',120)).results.length,0)
 a.equal((await open({...config,project:()=>null}).scan('4',120)).after.zeroWab,null)
 const vacancy=await open({...config,active:active.slice(1),limit:0}).scan('4',120,{openings:[[[1,20]]]})
 a.equal(vacancy.results.length,4)
 const big=open({...config,board:Array.from({length:655},(_,i)=>row('P'+i,140))})
 const start=performance.now(),r=await big.scan('4',150)
 a.equal(r.results.length,655)
 console.log('655 targets, 1310 paths, stub projector, ms',Math.round(performance.now()-start))
 await a.rejects(big.scan('4',150,{onProgress:n=>{if(n>=32)big.close()}}),/Cancelled/)
})()
