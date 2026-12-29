const fs=require('fs'),{chromium}=require('playwright-core')
;(async()=>{
 const b=await chromium.launch({executablePath:'/usr/bin/chromium'})
 try{
 const page=await b.newPage()
 for(const path of ['fixture.js','retention31.js',process.argv[2]])await page.addScriptTag({path})
 const src=fs.readFileSync(process.argv[3],'utf8').split('const sidebar=project')[0]
 await page.addScriptTag({content:src+'return project}'})
 console.log(await page.evaluate(async()=>{
 const c=fixture31(),project=await profile(c),t=performance.now(),s=Retention31.open({...c,project})
 await s.run({limit:12});const first12=performance.now()-t;await s.run({phase:'select',limit:500,width:3})
 const elapsed=performance.now()-t
 const r=s.detail('[]',0)
 return JSON.stringify({elapsed,first12,leaders:s.leaders(2).map(x=>x.leader),wider:s.leaders(3).map(x=>x.leader),counts:s.counts(),parity:JSON.stringify(project(r.rows.filter(p=>p.m)))===JSON.stringify(r.metrics)})
 }))
 }finally{await b.close()}
})()
