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
  function solve(pool,budget,exclude){
   check(!abort,'One search at a time')
   return new Promise((resolve,reject)=>{
    worker??=new Worker(workerURL)
    abort=reject
    worker.onerror=()=>{close()}
    worker.onmessage=({data})=>{abort=null;resolve(data)}
    worker.postMessage({rows:pool,opts:{count:10,...opts,budget,exclude}})
   })
  }
  async function plan({name='Plan',offers={},states={},miss=[],price='cost',exclude=[],roles={}}={}){
   check(!closed,'Cancelled')
   check(['cost','low','high'].includes(price),'Invalid price case')
   for(const id of [...Object.keys(offers),...Object.keys(states),...Object.keys(roles),...miss])check(by.has(id),'Unknown player '+id)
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
    const role=roles[p.id]??p.assignedSplit??null
    let roleMinutes=0
    if(role){
     check(Array.isArray(role)&&role.length>0&&role.every(([j,m])=>p.spots.includes(j)&&Number.isInteger(m)&&m>=0),'Invalid position or minutes')
     roleMinutes=role.reduce((s,a)=>s+a[1],0)
     check(roleMinutes>0&&roleMinutes<=40,'Use 1–40 minutes')
     if(p.lock)check(p.lock===roleMinutes&&p.spots.every(j=>role.filter(a=>a[0]===j).reduce((s,a)=>s+a[1],0)===(p.split??[[p.spots[0],p.lock]]).filter(a=>a[0]===j).reduce((s,a)=>s+a[1],0)),'Cannot change locked role')
    }
    pool.push({...p,cost,exit,required,role,roleMinutes})
   }
   const key=JSON.stringify([exclude,fixed,pool.map(p=>[p.id,p.cost,p.required,p.role])])
   if(!cache.has(key)){
    const {t,error}=await solve(pool,cap-fixed,exclude)
    if(error)return {name,error}
    const picks=t.picks
    check(!exclude.some(set=>pool.filter(p=>p.returner).every(p=>set.includes(p.id)===picks.some(x=>x.id===p.id))),'Retention constraint ignored')
    check(pool.every(p=>!p.required||picks.some(x=>x.id===p.id)),'Required player missing')
    const committed=fixed+pool.reduce((s,p)=>s+(picks.some(x=>x.id===p.id)?0:p.exit),0)
    const total=committed+picks.reduce((s,p)=>s+p.cost,0)
    check(total===fixed+t.spend&&total<=cap,'Budget mismatch')
    const metrics=await project(structuredClone(picks),{total,committed})
    check(!closed&&Number.isFinite(metrics?.wab),'Missing site projection or cancelled')
    cache.set(key,{picks,metrics,committed,total,left:cap-total,coverage:t.coverage,warning:t.warning,
      retained:picks.filter(p=>p.returner).map(p=>p.id),departed:delta(rows.filter(p=>p.returner),picks)})
   }
   check(!closed,"Cancelled");return {name,...structuredClone(cache.get(key)),assumptions:structuredClone({offers,states,roles,miss,price,cap,outside,opts}),exitCosts:rows.filter(p=>p.exit&&!cache.get(key).picks.some(q=>q.id===p.id)).map(p=>[p.id,p.exit])}
  }
  async function batch(list){
   const result=[]
   for(const item of list)result.push(await plan(item))
   return result
  }
  async function range(id,amounts,target,value,role){
   check(by.has(id)&&cash(target)&&amounts.every(cash)&&amounts.length<=31,'Check target and range')
   const prices=[...new Set([...amounts,target,...(cash(value)?[value]:[])])].sort((a,b)=>a-b)
   const steps=[]
   let prev
   for(const salary of prices){
    const r=await plan({name:String(salary),roles:role?{[id]:role}:{},offers:{[id]:salary},states:{[id]:'must'}})
    const changes=prev&&r.picks?{added:delta(r.picks,prev.picks),lost:delta(prev.picks,r.picks),wab:r.metrics.wab-prev.metrics.wab}:null
    steps.push({...r,salary,changes,unchangedRosterLimit:r.picks?salary+r.left:null})
    if(r.picks)prev=r
   }
   const partial=steps.some(r=>r.error&&r.error!=='infeasible')
   const viable=steps.filter(r=>r.metrics?.wab>=0)
   const fallback=viable.length&&!partial?Math.max(...viable.map(r=>r.unchangedRosterLimit)):null
   return {steps,target,value,partial,affordableWithKnownRotation:fallback,highestTested:partial?null:steps.filter(r=>r.metrics?.wab>=0).at(-1)?.salary??null}
  }
  async function retention(limit=3){
   check(Number.isInteger(limit)&&limit>=1&&limit<=6,'Request 1–6 plans')
   const result=[],exclude=[]
   for(let i=0;i<limit;i++){
    const r=await plan({name:'Plan '+(i+1),exclude})
    if(r.error){
     if(!result.length||r.error!=='infeasible')result.push(r)
     break
    }
    result.push(r)
    exclude.push(r.retained.slice())
    if(!rows.some(p=>p.returner&&!p.lock&&(p.status??'open')==='open'&&p.available!==false&&p.eligible!==false))break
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
