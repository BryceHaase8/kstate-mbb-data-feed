const {chromium}=require('playwright-core')
const http=require('node:http'),fs=require('node:fs'),assert=require('node:assert/strict')
async function run(){
 const server=http.createServer((req,res)=>{
  if(req.url==="/favicon.ico"){res.writeHead(204);return res.end()}
  if(req.url==='/'){res.setHeader('Content-Type','text/html; charset=utf-8');return res.end('<main></main><script src="/strategy/decisions.js"></script><script src="/strategy/planning.js"></script><script src="/strategy/core.js"></script>')}
  if(!/^\/strategy\/[a-z-]+\.(js|wasm)$/.test(req.url)){res.writeHead(404);return res.end()}
  res.setHeader('Content-Type',req.url.endsWith('.wasm')?'application/wasm':'text/javascript')
  res.end(fs.readFileSync('.'+req.url))
 })
 await new Promise(ok=>server.listen(0,'127.0.0.1',ok))
 let browser
 try{
 browser=await chromium.launch({executablePath:'/usr/bin/chromium',headless:true})
 const page=await browser.newPage()
 const errors=[]
 page.on("console",m=>console.error(m.text()))
 page.on('pageerror',e=>errors.push(e.message))
 await page.goto('http://127.0.0.1:'+server.address().port)
 const report=await page.evaluate(async()=>{
 const ok=(v,m)=>{if(!v)throw Error(m)}
 function config(n,size=624){
  const rows=Array.from({length:n+4+size},(_,i)=>{
   const j=i<n?i%5+1:i<n+4?i-n+1:(i-n-4)%5+1
   const h=(i*7919%127)/127
   return {id:'p'+i,returner:i<n,eligible:true,board:i>=n+4,availability:'likely',preferred:i<2,
    cost:i<n?300000+i*145000:i<n+4?900000:200000+(i*7%29)*45000,
    impact:i<n?i*.65-1:5*h-1+(i*7%29)*.05,spots:[j,j%5+1],max:32,exit:i<n?10000:0}
  })
  const active=rows.slice(0,6).concat(rows.slice(n,n+4)).map(p=>({...p,m:20,split:[[p.spots[0],20]]}))
  const project=ps=>({wab:ps.reduce((s,p)=>s+p.m*p.impact,0)/100-4,odds:.3,rank:67})
  return {rows,active,reference:{total:active.reduce((s,p)=>s+p.cost,300000),metrics:project(active)},cap:11000000,outside:300000,
   snapshot:'controlled',isCurrent:()=>true,project}
 }
 const results=[]
 for(const n of [9,10,11]){
  const start=performance.now(),s=KStateRetentionNext.open(config(n)),first=[]
  const r=await s.analyze(x=>{
   if(x.stage==='count'&&x.id)first.push([s.detail(x.id).row.count,s.detail(x.id).row.retention,Math.round(performance.now()-start)])
  })
  const ms=Math.round(performance.now()-start)
  results.push({n,ms,coverage:r.coverage,first,pruned:r.diagnostics.pruned,calls:r.diagnostics.calls,hits:r.diagnostics.hits,matched:r.priorities[0].matched,counts:r.landscape.map(x=>x.evaluated)})
  console.log(JSON.stringify(results.at(-1)))
  s.close()
 }
 return results
 })
 console.log(JSON.stringify(report,null,2));assert.deepEqual(errors,[])
 }finally{if(browser)await browser.close();server.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
