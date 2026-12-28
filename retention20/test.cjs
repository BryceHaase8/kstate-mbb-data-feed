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
 const c=config(6,28),saved=[]
 let fresh=true
 const a=open({...c,isCurrent:()=>fresh,saveCopy:d=>saved.push(d)})
 let first=0
 try{
  await a.analyze(p=>{if(p.stage==='count'&&++first===3)a.cancel()})
  throw Error('missed cancel')
 }catch(e){ok(e.name==='AbortError','cancel')}
 ok(a.view().priorities.every(p=>p.wab==null),'unsupported evidence')
 const report=await a.analyze()
 const v=a.view({advanced:true})
 ok(report.complete&&v.coverage.total===64&&v.landscape.length===7,'counts')
 ok(v.reference.metrics.wab===c.reference.metrics.wab&&v.optimizedActive.active,'active')
 ok(v.optimizedActive.metrics.wab!==v.reference.metrics.wab,'active optimization')
 const other=open({...c,prune:false})
 await other.analyze()
 const em=r=>r.picks.reduce((z,p)=>z+p.m*p.impact,0)
 for(let mask=0;mask<64;mask++){
  const id=JSON.stringify(c.rows.slice(0,6).filter((_,i)=>mask&(1<<i)).map(p=>p.id))
  const d=a.detail(id),e=other.detail(id)
  ok(d.row.status===e.row.status,'pruning feasibility')
  if(d.result){
   ok(Math.abs(em(d.result)-em(e.result))<1e-5,'impact agreement')
   ok(d.row.total===d.row.retention+d.row.acquisition+d.row.exit+300000&&d.row.exit===10000*(6-d.row.count),'cash')
   ok(d.row.incoming.filter(x=>['p6','p7','p8','p9'].includes(x)).length===4,'protected')
  }
 }
 const labels=v.strategies.flatMap(x=>x.labels)
 ok(new Set(v.strategies.map(x=>x.plan.id)).size===v.strategies.length&&labels.length===4,'dedup')
 ok(v.strategies.find(x=>x.labels.includes('Preferred Core')).plan.core,'preferred')
 ok(v.strategies.find(x=>x.labels.includes('Best Overall')).plan.id===v.advanced[0].id,'best')
 const p=v.priorities[0],pairs=a.pairs(p.id)
 ok(p.status==='supported'&&p.possible===80&&p.matched===80,'pair count '+JSON.stringify(p))
 ok(a.view({count:1}).priorities[0].wab===null,'one shared core suppressed')
 for(const x of pairs){
  const w=a.detail(x.withId).row,b=a.detail(x.withoutId).row
  ok(w.count===b.count&&b.retained.includes(x.other)&&x.shared.every(i=>b.retained.includes(i)&&w.retained.includes(i)),'matched')
  ok(x.budget===b.retention-w.retention&&x.wab===w.metrics.wab-b.metrics.wab,'delta')
 }
 a.save(v.advanced[0].id,'one');a.save(v.advanced[0].id,'two')
 saved[0].picks.length=0
 ok(saved[0].id!==saved[1].id&&a.detail(v.advanced[0].id).result.picks.length===10,'save')
 fresh=false
 const throws=fn=>{try{fn();return false}catch{return true}}
 ok(throws(()=>a.view()),'stale')
 a.close();other.close()
 const big=config(9,12)
 big.rows[9].verifiedCommitment=true
 ok(throws(()=>open({...big,release:['p9']})),'commitment release')
 const b=open({...big,release:['p10']});ok(await b.index()===502,'release hypothetical')
 ok(!b.view().acquired.find(x=>x.id==='p10').protected,'release state');b.close()
 const fix=config(6,20);fix.rows[0].status='must';fix.rows[1].status='out';delete fix.rows[2].cost
 const d=open(fix),u=await d.analyze()
 ok(u.coverage.missing===8&&u.coverage.total===16&&u.priorities[2].wab==null&&u.advanced==null,'missing')
 ok(u.landscape.every(x=>!x.best||x.best.retained.includes('p0')&&!x.best.retained.includes('p1')),'must')
 d.close()
 const low=open({...c,cap:1});ok((await low.analyze()).coverage.infeasible===64,'financial');low.close()
 const fail=open({...c,reference:null,project:()=>null})
 const z=await fail.analyze()
 ok(z.coverage.incomplete===64&&!z.complete&&z.strategies.length===0,'fail closed');fail.close()
 const wrong=open({...c,reference:{...c.reference,total:1}})
 try{await wrong.index();throw Error('no reference gate')}catch(e){ok(e.message.includes('cost mismatch'),'parity')}
 wrong.close()
 return {matched:p.matched,verified:v.coverage,labels}
 })
 console.log(JSON.stringify(report));assert.deepEqual(errors,[])
 }finally{if(browser)await browser.close();server.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
