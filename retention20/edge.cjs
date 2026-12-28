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
 const open=KStateRetentionNext.open
 const c=config(6,16)
 for(const p of c.rows.slice(0,5))p.status='out'
 c.rows[6].lock=20;c.rows[6].split=[[1,20]]
 c.rows[7].exit=220000
 c.rows[10].exit=160000
 c.rows[11].available=false
 c.rows[12].eligible=false
 c.rows[13].board=false
 c.rows[14].cost=null
 c.rows[15].availability='unknown'
 for(const p of c.rows)p.skills={Shooting:70}
 const s=open({...c,release:['p7'],opts:{floors:{Shooting:160}}})
 const v=await s.analyze()
 ok(v.complete&&v.coverage.evaluated===2,'floor results')
 for(const l of v.landscape){
  const {result:r,row}=s.detail(l.best.id)
  ok(r.picks.find(p=>p.id==='p6').m===20,'locked split')
  ok(!r.picks.some(p=>['p7','p11','p12','p13','p14','p15'].includes(p.id)),'exclusions')
  ok(row.exit===220000+10000*(6-row.count)+(row.incoming.includes('p10')?0:160000),'fees')
 }
 ok(!v.priorities.some(x=>x.wab!==null),'suppression')
 const g=open({...c,opts:{goals:{rim:20}}})
 const w=await g.analyze()
 ok(w.coverage.provisional===2&&w.strategies.length===0,'provisional')
 const z=open({...c,opts:{floors:{Shooting:201}}})
 ok((await z.analyze()).coverage.infeasible===2,'hard floor')
 for(const x of [s,g,z])x.close()
 return 'locks, exclusion, charged releases, optional fees and construction passed'
 })
 console.log(report);assert.deepEqual(errors,[])
 }finally{if(browser)await browser.close();server.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
