const {chromium}=require('playwright-core')
const http=require('node:http'),fs=require('node:fs'),assert=require('node:assert/strict')
async function run(){
 const server=http.createServer((req,res)=>{
  if(req.url==='/'){res.setHeader('Content-Type','text/html; charset=utf-8');return res.end('<main></main><script src="/strategy/decisions.js"></script><script src="/strategy/planning.js"></script>')}
  if(!/^\/strategy\/[a-z-]+\.(js|wasm)$/.test(req.url)){res.writeHead(404);return res.end()}
  res.setHeader('Content-Type',req.url.endsWith('.wasm')?'application/wasm':'text/javascript')
  res.end(fs.readFileSync('.'+req.url))
 })
 await new Promise(ok=>server.listen(0,'127.0.0.1',ok))
 let browser
 try{
 browser=await chromium.launch({channel:'chrome',headless:true})
 const page=await browser.newPage()
 const errors=[]
 page.on('pageerror',e=>errors.push(e.message))
 await page.goto('http://127.0.0.1:'+server.address().port)
 const report=await page.evaluate(async()=>{
 const check=(v,msg)=>{if(!v)throw Error(msg)}
 const rows=Array.from({length:20},(_,i)=>({id:i+':1',name:'P'+i,cost:100,low:90,high:110,eligible:true,spots:[i%5+1],primary:i%5+1,max:20,impact:25-i,returner:i<7,board:i>=7,exit:i<7?10:0,availability:i===7?'uncertain':'likely',skills:{Decisions:75,position:'Guard'},archetype:'Test'}))
 const t=performance.now()
 const config={cap:1300,outside:50,rows,national:rows,model:{quote:()=>({value:110,market:100})},project:picks=>{
 check(picks.reduce((a,p)=>a+p.m,0)===200,'rotation')
 return {wab:0,adjem:12,rank:51,ncaaOdds:50,wins:20}
 }}
 const api=KStatePlanning.open(config)
 const x=await api.packages(['A','B','C','D'].map((name,i)=>({name,entries:[{id:'6:1',state:i===3?'out':'must',cost:100+i,split:[[2,20]]}]})))
 check(x.length===4&&x[0].retained.includes('6:1')&&!x[3].retained.includes('6:1')&&x[3].committed===60,'seventh returner')
 const plans=await api.retention(3)
 check(new Set(plans.map(p=>p.retained.join())).size===3,'retention diversity')
 const q=api.depth({positions:[3,4],skills:{Decisions:70}},110,12)
 check(q.positions.length===5&&q.matches.board.count===6,'custom search')
 const risk=await api.risks()
 check(risk.risks.length===10&&risk.risks.every(r=>!r.alt.picks.some(p=>p.id===r.id)),'individual misses')
 const z=await api.uncertainty()
 check(z.plans.length===5&&z.premium===100&&z.reserve===0&&!z.plans[4].picks.some(p=>p.id==='7:1'),'stress')
 const m=await api.marginal('6:1',{start:50,end:400,step:50,target:150,split:[[2,20]]})
 check(m.adjusted===350&&m.room===250&&m.range.current===100&&m.range.value===110,'break-even '+JSON.stringify([m.adjusted,m.room]))
 const test=KStatePlanning.thresholds({metrics:{wab:1}},[0,1.1,0.5,-1].map((wab,i)=>({salary:100*i,metrics:{wab}})),130)
 check(test.adjusted===100&&test.sustainable===200&&test.room===-30,'joint threshold')
 check(KStatePlanning.thresholds({error:'infeasible'},m.range.steps,100).adjusted===null,'missing alternative')
 const settings={start:50,end:400,step:50,target:150,split:[[2,20]]}
 const direct=await api.replacements('6:1',m.actual)
 check(direct.length===2&&direct[0].id==='11:1'&&direct[0].total===1060,'direct alternatives')
 const summary=await api.overview([{id:'6:1',settings}])
 check(summary[0].room===250&&summary[0].current===100,'summary')
 const need=api.needs([{label:'Shooting',minutes:5,grade:65}],[{id:'11:1',construction:[{label:'Shooting',minutes:20}],total:1200}])
 check(need[0].affordable.length===1,'roster-specific shortage')
 const partial=KStatePlanning.thresholds({metrics:{wab:0}},[{error:'timeout'}],100)
 check(partial.adjusted===null&&partial.status==='incomplete','timeout')
 const other=await api.packages([{name:'Role',entries:[{id:'6:1',state:'open',split:[[2,20]]}]},{name:'Out',entries:[{id:'6:1',state:'out'}]}])
 check(other[0].picks.find(p=>p.id==='6:1').m===20&&other[1].committed===60,'optional role')
 api.close()
 return {ms:Math.round(performance.now()-t),packages:x.length,plans:plans.length,risks:risk.risks.length,steps:m.range.steps.length}
 })
 console.log('Planning results',JSON.stringify(report))
 assert.deepEqual(errors,[])
 }finally{if(browser)await browser.close();server.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
