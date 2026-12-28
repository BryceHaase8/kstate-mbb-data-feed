const {chromium}=require('playwright-core')
const http=require('node:http'),fs=require('node:fs'),assert=require('node:assert/strict')
async function run(){
 const server=http.createServer((req,res)=>{
  if(req.url==='/'){res.setHeader('Content-Type','text/html; charset=utf-8');return res.end('<main></main><script src="/strategy/decisions.js"></script><script src="/strategy/planning.js"></script><script src="/strategy/retention.js"></script>')}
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
 page.on('pageerror',e=>errors.push(e.message))
 await page.goto('http://127.0.0.1:'+server.address().port)
 const report=await page.evaluate(async()=>{
 const ok=(v,m)=>{if(!v)throw Error(m)}
 const throws=fn=>{try{fn()}catch{return true}return false}
 const rows=Array.from({length:20},(_,i)=>({id:i+':1',cost:1000000,eligible:true,spots:[i%5+1],max:20,impact:5-i/3,returner:i<7,board:i>=7,releaseAllowed:true,exit:i<7?10000:0,availability:'likely',preferred:i===2}))
 Object.assign(rows[0],{lock:20,split:[[1,20]]})
 rows[1].status='out'
 let current=true,saved,calls=0
 function project(ps){
  calls++
  const n=ps.filter(x=>x.returner).length
  return {wab:n-3.25,adjO:100+n,adjD:100+n,odds:n/10,construction:{rim:{grade:60+n,coverage:20}}}
 }
 const config={rows,active:rows.slice(0,10).map(p=>({...p,m:20})),cap:11000000,outside:500000,snapshot:'a',isCurrent:()=>current,project,reference:{wab:-1},saveCopy:p=>{saved=p;p.picks.length=0}}
 const open=extra=>KStateRetention.open({...config,...extra})
 const a=open()
 ok(await a.index()===32,'count')
 const first=a.view().rows[0]
 ok(throws(()=>a.save(first.id,'bad')),'pending save')
 try{await a.run(4,()=>a.cancel());throw Error('missed cancel')}catch(e){ok(e.name==='AbortError','cancel')}
 ok(a.view().coverage.evaluated===1,JSON.stringify(a.view().rows.slice(0,1)))
 await a.one(first.id)
 await a.run(32)
 const v=a.view({need:'rim'})
 ok(v.coverage.evaluated===32,JSON.stringify(v.coverage))
 for(const p of v.rows){
  ok(p.total===10500000+10000*(7-p.count)&&p.left===config.cap-p.total&&p.retention===1000000*p.count&&p.acquisition===1000000*(10-p.count),'cash')
  ok(p.retained.includes('0:1')&&!p.retained.includes('1:1')&&a.detail(p.id).result.picks.find(x=>x.id==='0:1').m===20,'constraints')
 }
 ok(v.insights[0].insufficient&&v.insights[2].withCount===16&&v.insights[2].competitive===16&&v.insights[2].kept===11,'frequency')
 ok(v.landscape.length===6&&a.detail(v.shortcuts.cheapest).row.count===4&&a.detail(v.shortcuts.core).row.count===6&&v.shortcuts.need===v.shortcuts.highest&&v.shortcuts.defense===first.id,'best')
 ok(a.view({include:['2:1'],exclude:['3:1'],needs:{rim:{grade:65}}}).rows.length===1&&calls===32,'filter')
 const ids=v.rows.map(p=>p.id)
 ok(a.compare(ids.slice(0,4)).reference.wab===-1&&throws(()=>a.compare(ids.slice(0,5))),'compare')
 a.save(first.id,'new')
 ok(saved&&a.detail(first.id).result.picks.length===10,'copy')
 current=false;ok(throws(()=>a.save(first.id,'stale')),'stale');a.close();current=true
 const broken=structuredClone(rows);delete broken[2].cost;delete broken[3].eligible
 const b=open({rows:broken});await b.index()
 ok(b.view().coverage.missing===8&&b.view().board.length===7,'missing');b.close()
 const c=open({cap:1000000});await c.index();ok(c.view().coverage.infeasible===32,'cap');c.close()
 let fail=true
 const d=open({project:p=>fail?null:project(p)});await d.index();await d.one(first.id)
 ok(d.detail(first.id).row.status==='incomplete','failure');fail=false;await d.one(first.id)
 ok(d.detail(first.id).row.status==='evaluated','retry');d.close()
 const e=open({opts:{goals:{rim:30}}});await e.index();await e.one(first.id)
 ok(e.view().coverage.provisional===1&&!e.view().shortcuts.highest&&throws(()=>e.save(first.id,'bad')),'warning');e.close()
 const protectedRows=structuredClone(rows);delete protectedRows[7].releaseAllowed;const h=open({rows:protectedRows});await h.index();await h.one(first.id);ok(h.view().summary.mandatoryAcquisition===1000000&&h.detail(first.id).result.picks.some(p=>p.id==="7:1"),"protect active");h.close()
 return v.coverage
 })
 console.log('Retention results',JSON.stringify(report))
 assert.deepEqual(errors,[])
 }finally{if(browser)await browser.close();server.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
