const {chromium}=require('playwright-core'),assert=require('node:assert/strict')
;(async()=>{
 const b=await chromium.launch({executablePath:'/usr/bin/chromium'})
 try{
 const page=await b.newPage()
 for(const path of ['current.js','negotiation.js','marginal.js','salary.js','fixture.js','bid.js','transport.js'])await page.addScriptTag({path})
 if(process.argv[2])await page.addScriptTag({path:process.argv[2]})
 const results=await page.evaluate(async()=>{
 const now=()=>performance.now(),data=fixture(),t0=now(),s=KStateSalary.open(data)
 const startup=now()-t0
 const start=now()
 for(let i=0;i<10000;i++)s.table('a0',1500000+i,[1200000,2000000])
 const tables=now()-start
 const old=[]
 for(const flex of [false,true]){
  const engine=KStateNegotiation.open({...data,limit:1,flex})
  const t=now(),r=await engine.range('a0',Array.from({length:19},(_,i)=>1200000+i*100000))
  old.push({flex,ms:now()-t,stats:r.stats});engine.close()
 }
 const runs=[]
 for(const [offer,mode] of [[2000000,'direct'],[2100000,'direct'],[2000000,'flexible'],[2000000,'direct']]){
  let first=null,t=now()
  const r=await s.search('a0',offer,{mode,progress:v=>{if(first==null&&v.results.length)first=now()-t}})
  const elapsed=now()-t
  t=now();s.view('a0',offer,{mode,all:true})
  runs.push({offer,mode,first,elapsed,filter:now()-t,counts:s.counts(),coverage:r.coverage})
 }
 const warm=KStateSalary.open(data),m=warm.marginal()
 await m.run(data.active.slice(1,10).map(x=>x.id))
 const ts=now(),v=await warm.search('a0',2000000)
 const reuse={ms:now()-ts,counts:warm.counts(),coverage:v.coverage}
 const extra=globalThis.profile?await globalThis.profile(data):null
 return {startup,tables,old,runs,reuse,extra}
 })
 assert.equal(results.reuse.counts.projections,0)
 assert(results.runs.every(x=>x.coverage.verified>0))
 console.log(JSON.stringify(results,null,2))
 }finally{await b.close()}
})()
