// Run from a trusted local site checkout with the stage path and original NIL JSON.
const stage=process.argv[2];
const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict'),read=p=>fs.readFileSync(p,'utf8'),json=p=>JSON.parse(read(p));
const model=json(stage+'/nil_estimation_model_2027.json'),prior=json(process.argv[3]);
global.fetch=async url=>{
 const file=url.split('/public/').pop();
 return new Response(read(fs.existsSync(stage+'/'+file)?stage+'/'+file:'public/'+file))
}
const fn=k=>require(process.cwd()+'/netlify/functions/'+k+'.js').handler;
(async()=>{
const served=await fn('nil-model-feed')();assert.equal(served.statusCode,200)
const ids=Object.keys(model.byESPNId),changed=ids.filter(i=>model.byESPNId[i].value!==prior.byESPNId[i].value)
const players=changed.map(i=>({espnAthleteId:i})),window={PORTAL_NIL_ESTIMATION_URLS:['local'],PortalFreshmanNIL:{estimate:p=>({value:jsonPrior[p.espnAthleteId],kind:'school'})}},jsonPrior=json('public/stock_watch/freshman_preseason_2027_candidate.json').byESPNId;
const context=vm.createContext({window,players,console,fetch:async()=>new Response(served.body),document:{dispatchEvent(){}},CustomEvent:class{},clearNILFeedWarning(){},writeVerifiedNILCache(){},refreshPortalAfterFactualUpdate(){},showNILFeedWarning(){}})
const app=read('app.js')
vm.runInContext(read('data/nil-v4-2026.js'),context)
await vm.runInContext('let publishedNILModel,publishedUnrankedSliding;'+app.slice(app.indexOf('function validPublishedNILHold'),app.indexOf('// V7.74.30: last-known-good'))+app.slice(app.indexOf('async function loadPortalNILModel'),app.indexOf('// V7.9 NIL — frozen'))+';loadPortalNILModel()',context)
console.log(window.PORTAL_NIL_ESTIMATION_STATUS)
console.log('changed and matched',changed.length,players.filter(p=>p.nil===model.byESPNId[p.espnAthleteId].value).length)
const call=async q=>JSON.parse((await fn('nil-stock-watch')({queryStringParameters:q})).body);
for(const period of ['day','week','month','season']){
 const d=await call({period});console.log(period,d.status,d.rows?.length)
 if(period==='day'){
   const m=json(stage+'/stock_watch/manifest_2027.json')
   const switching=m.modelTransitions.some(t=>t.date===m.latestDate)
   assert.equal(d.status,switching?'model_recalibration':'ready')
   if(!switching){
     const history=json(stage+'/stock_watch/'+m.latestDate.slice(0,7)+'.json')
     assert(d.rows.length>0)
     for(const row of d.rows){
       assert.equal(row.current,model.byESPNId[row.id].value)
       if(history.dates.length>1)assert.equal(row.previous,history.byESPNId[row.id].at(-2))
     }
   }
 }
 if(period==='season')assert.equal(d.status,'ready')
}
const a=await call({mode:'player',playerId:changed[0]});assert.equal(a.series.at(-1).value,model.byESPNId[changed[0]].value)
assert(players.every(p=>p.nil===model.byESPNId[p.espnAthleteId].value))
})()
