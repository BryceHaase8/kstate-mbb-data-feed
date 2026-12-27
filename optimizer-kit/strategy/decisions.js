const RosterDecisions=(()=>{
 function check(ok,message){if(!ok)throw Error(message)}
 const cash=n=>Number.isSafeInteger(n)&&n>=0
 const delta=(a,b)=>a.filter(p=>!b.some(q=>q.id===p.id)).map(p=>p.id)
 function session({rows,cap,outside=0,opts={},project,workerURL='strategy/decisions-worker.js',saveCopy}){
  check(cash(cap)&&cash(outside)&&typeof project==='function','Check budget and projector')
  rows=structuredClone(rows);opts=structuredClone(opts)
  const by=new Map(rows.map(p=>[p.id,p]))
  check(new Set(rows.map(p=>p.id.split(':')[0])).size===rows.length,'Duplicate athlete')
  check(!("bonus" in opts),"Use the existing objective")
  const cache=new Map()
  let worker,abort,closed=false
  function close(){closed=true;worker?.terminate();abort?.(Error('Cancelled'));cache.clear()}
  function solve(pool,budget){
   check(!abort,'One search at a time')
   return new Promise((resolve,reject)=>{
    worker??=new Worker(workerURL)
    abort=reject
    worker.onerror=()=>{close()}
    worker.onmessage=({data})=>{abort=null;resolve(data)}
    worker.postMessage({rows:pool,opts:{count:10,...opts,budget}})
   })
  }
  async function plan({name='Plan',offers={},states={},miss=[],price='cost'}={}){
   check(!closed,'Cancelled')
   check(['cost','low','high'].includes(price),'Invalid price case')
   for(const id of [...Object.keys(offers),...Object.keys(states),...miss])check(by.has(id),'Unknown player '+id)
   const pool=[]
   let fixed=outside
   for(const p of rows){
    const status=states[p.id]??p.status??'open'
    check(['must','open','out'].includes(status),'Invalid status')
    const exit=p.exit??0
    check(cash(exit),'Invalid remaining commitment')
    const required=p.status==="must"||!!p.lock||status==='must'
    if(p.status==="out"||status==='out'||miss.includes(p.id)||p.available===false||p.eligible===false){
     check(!required&&!Object.hasOwn(offers,p.id),'Locked or offered player excluded: '+p.id)
     fixed+=exit;continue
    }
    const cost=Object.hasOwn(offers,p.id)?offers[p.id]:(p.manual||p.lock?p.cost:p[price]??p.cost)
    check(cash(cost)&&Number.isFinite(p.impact),'Missing price or impact: '+p.id)
    pool.push({...p,cost,exit,required})
   }
   const key=JSON.stringify([fixed,pool.map(p=>[p.id,p.cost,p.required])])
   if(!cache.has(key)){
    const {t,error}=await solve(pool,cap-fixed)
    if(error)return {name,error}
    const picks=t.picks
    check(pool.every(p=>!p.required||picks.some(x=>x.id===p.id)),'Required player missing')
    const committed=fixed+pool.reduce((s,p)=>s+(picks.some(x=>x.id===p.id)?0:p.exit),0)
    const total=committed+picks.reduce((s,p)=>s+p.cost,0)
    check(total===fixed+t.spend&&total<=cap,'Budget mismatch')
    const metrics=await project(structuredClone(picks),{total,committed})
    check(!closed&&Number.isFinite(metrics?.wab),'Missing site projection or cancelled')
    cache.set(key,{picks,metrics,committed,total,left:cap-total,coverage:t.coverage,warning:t.warning,
      retained:picks.filter(p=>p.returner).map(p=>p.id),departed:delta(rows.filter(p=>p.returner),picks)})
   }
   return {name,...structuredClone(cache.get(key)),assumptions:structuredClone({offers,states,miss,price,cap,outside,opts}),exitCosts:rows.filter(p=>p.exit&&!cache.get(key).picks.some(q=>q.id===p.id)).map(p=>[p.id,p.exit])}
  }
  async function batch(list){
   const result=[]
   for(const item of list)result.push(await plan(item))
   return result
  }
  async function range(id,amounts,target,value){
   check(by.has(id)&&cash(target)&&amounts.every(cash)&&amounts.length<=12,'Check target and range')
   const prices=[...new Set([...amounts,target,...(cash(value)?[value]:[])])].sort((a,b)=>a-b)
   const steps=[]
   let prev
   for(const salary of prices){
    const r=await plan({name:String(salary),offers:{[id]:salary},states:{[id]:'must'}})
    const changes=prev&&r.picks?{added:delta(r.picks,prev.picks),lost:delta(prev.picks,r.picks),wab:r.metrics.wab-prev.metrics.wab}:null
    steps.push({...r,salary,changes})
    if(r.picks)prev=r
   }
   const partial=steps.some(r=>r.error&&r.error!=='infeasible')
   return {steps,target,value,partial,highestTested:partial?null:steps.filter(r=>r.metrics?.wab>=0).at(-1)?.salary??null}
  }
  async function retention(limit=3){
   const initial=await plan({name:'Open decisions'})
   if(initial.error)return [initial]
   const result=[initial]
   for(const p of rows.filter(p=>p.returner&&!p.lock&&(p.status??'open')==='open'&&p.eligible!==false&&p.available!==false).slice(0,limit)){
    const state=initial.retained.includes(p.id)?'out':'must'
    const r=await plan({name:p.id+' '+state,states:{[p.id]:state}})
    if(r.error||!result.some(x=>x.retained?.join()===r.retained.join()))result.push(r)
   }
   return result
  }
  function save(r,name){
   check(!closed&&r.picks&&name?.trim()&&typeof saveCopy==='function','A new scenario name and valid plan are required')
   return saveCopy(structuredClone(r),name.trim())
  }
  function stress(miss=rows.filter(p=>p.uncertain&&!p.lock&&p.status!=='must').map(p=>p.id)){
   return batch([{name:'Expected'},{name:'Miss selected',miss},{name:'Upper prices',price:'high'},{name:'Both',price:'high',miss}])
  }
  function supply(national,groups,minImpact=0){
   function stats(source,test){
    const unique=new Map()
    for(const p of source)if(!p.returner&&!p.lock&&p.available!==false&&p.eligible!==false&&Number.isFinite(p.impact)&&p.impact>=minImpact&&test(p)){
     const key=p.id.split(':')[0]
     if(!unique.has(key)||unique.get(key).impact<p.impact)unique.set(key,p)
    }
    const sorted=[...unique.values()].sort((a,b)=>b.impact-a.impact)
    const prices=sorted.map(p=>p.cost).filter(cash).sort((a,b)=>a-b)
    const n=prices.length
    return {count:sorted.length,priced:n,median:n?(prices[Math.floor((n-1)/2)]+prices[Math.floor(n/2)])/2:null,
      drop:sorted.length>=3?sorted[0].impact-sorted[2].impact:null,top:sorted.slice(0,3).map(p=>p.id)}
   }
   return Object.entries(groups).map(([label,test])=>({label,national:stats(national,test),board:stats(rows.filter(p=>p.status!=='out'),test)})).sort((a,b)=>a.board.count-b.board.count)
  }
  async function marginal(id){
   check(by.has(id)&&!by.get(id).lock&&(!by.get(id).status||by.get(id).status==='open'),'Use an open decision')
   const [keep,replace]=await batch([{name:'With player',states:{[id]:'must'}},{name:'Without player',states:{[id]:'out'}}])
   if(!keep.picks||!replace.picks)return {keep,replace,wab:null}
   return {keep,replace,wab:keep.metrics.wab-replace.metrics.wab,extraSpend:keep.total-replace.total,replacements:delta(replace.picks,keep.picks)}
  }
  return {plan,batch,range,retention,close,save,stress,supply,marginal}
 }
 return {session}
})()
