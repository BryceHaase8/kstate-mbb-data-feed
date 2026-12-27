const {chromium}=require('playwright-core')
const http=require('node:http'),fs=require('node:fs'),assert=require('node:assert/strict')
async function run(){
 const server=http.createServer((req,res)=>{
  if(req.url==='/'){res.setHeader('Content-Type','text/html; charset=utf-8');return res.end('<main></main><script src="/strategy/decisions.js"></script><script src="/strategy/desk.js"></script>')}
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
 await page.evaluate(()=>{
  const rows=Array.from({length:12},(_,i)=>({id:i+':1',name:'P'+i,cost:100,spots:[i%5+1],max:20,impact:12-i,returner:i<2,exit:i<2?10:0,skills:{position:'Guard'},uncertain:i===5,high:110}))
  window.cleanup=mountRosterDesk(document.querySelector('main'),{
   rows,national:rows,model:{quote:()=>({value:100})},cap:2000,
   project:picks=>{if(picks.length!==10||picks.reduce((a,p)=>a+p.m,0)!==200)throw Error('Rotation');return {wab:0,rank:51,adjem:12,wins:20,ncaaOdds:50}}
  })
 })
 const click=title=>page.getByRole('button',{name:title,exact:true}).click()
 const results=page.locator('[aria-live]')
 async function test(name,count){
  const start=Date.now()
  await click(name)
  await page.waitForFunction(()=>document.querySelector('[aria-live]').textContent.startsWith('Building rotations')===false)
  const n=await results.locator('tr').count()-1
  console.log(name,n,Date.now()-start)
  assert(n>=count,(await results.innerText()).slice(0,350))
 }
 await page.getByLabel('Offer step').fill('10')
 await test('Test offers',5)
 await page.getByText('Package A and B',{exact:true}).click()
 await click('Add selected player to A')
 await test('Compare A/B',2)
 await test('Retention plans',3)
 assert.equal(await results.locator('details').count(),3)
 await test('Stress test',4)
 await test('With / without',2)
 await test('Market depth',3)
 await click('Test offers')
 await click('Clear results')
 assert.equal(await results.innerText(),'')
 assert.deepEqual(errors,[])
 }finally{if(browser)await browser.close();server.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
