const {chromium}=require('playwright-core'),a=require('node:assert/strict')
;(async()=>{
 const b=await chromium.launch({executablePath:'/usr/bin/chromium'})
 try{
 const page=await b.newPage()
 for(const path of ['recruiting.js','performance.js','tools.js'])await page.addScriptTag({path})
 await page.addScriptTag({content:require('fs').readFileSync('test.cjs','utf8').split('function fixture')[1].split('async function run').map((s,i)=>i?'':'const R=Recruiting30; function fixture'+s).join('')})
 const output=await page.evaluate(async()=>{
  const c=fixture(),s=Recruiting30.open(c),plans=Recruiting30.retention(c.ids),t=performance.now()
  let first,beats=0,maxGap=0,last=t
  const handle=setInterval(()=>{const now=performance.now();maxGap=Math.max(maxGap,now-last);last=now;beats++},10)
  await s.run(plans,{limit:12,progress:r=>{if(r.metrics)first??=performance.now()-t}})
  const initial=performance.now()-t
  await s.run(plans,{limit:999})
  const results=Strategy30.report(s,plans),elapsed=performance.now()-t
  clearInterval(handle)
  const single=Recruiting30.open({...c,markets:c.markets.slice(0,1)}),start=performance.now()
  await single.run(plans,{limit:999})
  return {first,initial,elapsed,beats,maxGap,oneMarket:performance.now()-start,one:single.counts(),all:s.counts(),cores:results.rows.length,complete:results.rows.reduce((n,v)=>n+v.complete,0)}
 })
 a.equal(output.cores,64);a.equal(output.complete,434);console.log(JSON.stringify(output,null,2))
 }finally{await b.close()}
})()
