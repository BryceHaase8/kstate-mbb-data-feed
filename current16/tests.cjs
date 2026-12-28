const a=require('node:assert/strict'),{open}=require('./negotiation')
const active=Array.from({length:11},(_,i)=>({id:String(i),m:i<10?20:0,split:i<10?[[1+i%5,20]]:[],spots:[1+i%5,1+(i+1)%5],cost:100+i*4,exit:5}))
const board=Array.from({length:624},(_,i)=>({id:'b'+i,board:true,impact:i,availability:'likely',eligible:true,spots:[1+i%5],cost:10+i%170}))
const grid=Array.from({length:20},(_,i)=>80+5*i)
function project(rows){
 const k=rows.filter(p=>p.board).reduce((s,p)=>s+p.impact,0)
 return {wab:-3.000123+k/5000,wins:14.8234,rank:96,adjem:9,adjO:102+k/10,adjD:98+k/12,poss:1.3456,ncaaOdds:42.6102,construction:Array.from({length:9},(_,j)=>({label:String(j),grade:56,minutes:(k+j)%41})),skills:{shot:2}}
}
const opts={active,board,snapshot:'fixture',limit:1,cap:1320,project,sidebar:project(active)}
;(async()=>{
 for(const limit of [0,1,2,3])for(const flex of [false,true]){
  const api=open({...opts,limit,flex}),start=performance.now()
  const r=await api.range('0',grid,{need:'0'})
  console.log(JSON.stringify({limit,flex,ms:Math.round(performance.now()-start),...r.stats,complete:r.steps.filter(x=>x.coverage.complete).length,prices:r.steps.length}))
  if(limit<=1)a.ok(r.complete)
  for(const step of r.steps){
   if(step.salary<=100)a.deepEqual(step.selected.metrics,opts.sidebar)
   const paths=step.alternatives.map(p=>p.rows.map(x=>x.id+JSON.stringify(x.split)).join('|'))
   a.equal(new Set(paths).size,paths.length)
   for(const v of step.alternatives){
    a.ok(v.changes.length<=limit);a.equal(v.left,opts.cap-v.fees-v.rows.reduce((s,p)=>s+p.cost,0))
    a.equal(v.metrics.construction.length,9);a.equal(v.metrics.poss,1.3456)
    a.equal(v.rows[0].cost,step.salary)
    a.equal(v.rows.reduce((s,p)=>s+p.m,0),200)
   }
  }
  if(limit===1&&!flex){
   const old=api.counts().calls
   await api.scan('0',150)
   a.equal(api.counts().calls,old)
  }
  api.close()
 }
 const small={...opts,board:board.slice(0,5)}
 for(const limit of [1,2,3]){
  const r=await open({...small,limit}).range('0',[160,230,410])
  for(const step of r.steps){
   let n=0,best=-Infinity
   function brute(i,used,free,k){
    if(i===6){if(used&&free>=0){n++;best=Math.max(best,k)}return}
    brute(i+1,used,free,k)
    if(used<limit)for(const o of active.slice(1,10))if(o.spots[0]===i)brute(i+1,used+1,free+o.cost-5-board[i-1].cost,k+i-1)
   }
   brute(1,0,100-step.salary,0)
   a.equal(n,step.coverage.verified)
   if(n)a.equal(Math.max(...step.alternatives.map(v=>v.metrics.wab)),-3.000123+best/5000)
  }
 }
 const run=async more=>open({...small,...more}).range('0',[130],more)
 const s=(await run({maxScores:1})).steps.at(-1)
 a.equal(s.state,'provisional');a.ok(s.selected.metrics)
 a.equal((await run({maxVisits:0})).steps.at(-1).state,'exhausted')
 a.equal((await run({limit:0})).steps.at(-1).state,'infeasible')
 a.equal((await run({active:active.slice(0,9)})).steps[0].baseline.metrics,null)
 await a.rejects(run({sidebar:{wab:2}}),/Sidebar/)
 await a.rejects(run({project:(rows,f)=>({...project(rows),wab:f.total}),sidebar:{...opts.sidebar,wab:1320}}),/Salary-sensitive/)
 const stale=open({...opts,isCurrent:()=>false});await a.rejects(stale.range('0',grid),/Stale/)
 const api=open(opts);api.close();await a.rejects(api.range('0',grid),/cancelled/)
 const r=await run({saveCopy:p=>{p.rows[0].cost=99;return 'new'}})
 a.equal(await r.save(r.steps[0].selected,'copy'),'new')
 a.equal(active[0].cost,100);a.equal(r.objective,'none')
 console.log('Passed')
})()
