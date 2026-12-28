const {chromium}=require('playwright-core'),assert=require('node:assert/strict')
;(async()=>{
 const browser=await chromium.launch({executablePath:'/usr/bin/chromium'})
 try{
 const page=await browser.newPage()
 for(const path of ['current.js','negotiation.js','marginal.js','risk.js','fixture.js'])await page.addScriptTag({path})
 const result=await page.evaluate(async()=>{
  const now=()=>performance.now(),c=fixture();c.active[4].financial="estimated";const start=now(),s=KStateRisk.open(c)
  const rates=[-.2,-.1,0,.1,.2,.3,.4,.5]
  const t=now(),ids=rates.map(x=>s.add({rates:{retention:x,acquisition:x,market:x}}))
  const financialMs=now()-t
  await s.run(ids[0])
  const firstMs=now()-start
  await s.batch(ids.slice(1))
  const salaryCalls=s.counts()
  const individual=s.targets('priority').map(id=>s.add({miss:[id]}))
  const a=now()
  await s.batch(individual)
  const individualMs=now()-a
  const individualCoverage=individual.map(id=>s.risk(id).coverage)
  const pair=s.add({miss:['a0','a1'],rates:{market:.1}})
  const b=now()
  await s.run(pair,{progress:()=>s.cancel()}).catch(e=>{if(e.name!=='AbortError')throw e})
  const cancelled=s.view(pair).status
  const partial=await s.run(pair,{scores:100})
  const multipleMs=now()-b
  const policies=[]
  for(let limit=0;limit<=3;limit++){
   const id=s.add({miss:['a0'],allowed:['a1','a2','a4'],limit,flex:true})
   const k=now(),v=await s.run(id,{scores:120,visits:600})
   policies.push({limit,ms:now()-k,maxExtra:Math.max(...v.plans.map(x=>x.changes-1)),coverage:v.coverage})
  }
  return {financialMs,firstMs,salaryCalls,individualMs,individualCoverage,multipleMs,cancelled,resumed:partial.coverage,policies,counts:s.counts(),totalMs:now()-start}
 })
 assert.equal(result.cancelled,'cancelled');assert.equal(result.salaryCalls.calls,2)
 assert(result.individualCoverage.every(r=>r.exhausted&&r.verified===r.funded))
 assert(result.policies.every(p=>p.limit===p.maxExtra))
 console.log(JSON.stringify(result,null,2))
 }finally{await browser.close()}
})()
