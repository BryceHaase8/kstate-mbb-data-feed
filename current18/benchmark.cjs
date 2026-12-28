const {chromium}=require('playwright-core'),assert=require('node:assert/strict')
;(async()=>{
 const b=await chromium.launch({executablePath:'/usr/bin/chromium'})
 try{
 const p=await b.newPage()
 for(const path of ['current.js','negotiation.js','marginal.js','fixture.js'])await p.addScriptTag({path})
 const out=await p.evaluate(async()=>{
  const c=fixture(),now=()=>performance.now(),start=now()
  const s=KStateMarginal.open({...c,flex:true})
  const screenMs=now()-start
  let firstMs
  await s.run(['a0'],{progress:()=>{firstMs??=now()-start}})
  const selectedMs=now()-start
  await s.run()
  const directMs=now()-start,counts=s.counts()
  const direct=s.overview().map(o=>o.counts)
  const t=now()
  await s.run(undefined,{mode:'flexible'})
  const flexMs=now()-t
  const flexible=c.active.slice(0,10).map(x=>s.view(x.id,'flexible').overview.counts)
  const before=s.counts()
  await s.run()
  const aggregate=a=>Object.fromEntries(['plans','affordable','verified','pending','missing'].map(k=>[k,a.reduce((s,v)=>s+v[k],0)]))
  return {screenMs,firstMs,selectedMs,directMs,flexMs,totalMs:now()-start,direct:aggregate(direct),flexible:aggregate(flexible),counts,before,repeatCalls:s.counts().calls-before.calls}
 })
 for(const x of [out.direct,out.flexible]){assert.equal(x.affordable,x.verified);assert(x.verified>600)}
 assert.equal(out.repeatCalls,0)
 console.log(JSON.stringify(out,null,2))
 }finally{await b.close()}
})()
