const Recruiting30=(()=>{
const copy=structuredClone, ok=(v,m='Invalid assumptions')=>{if(!v)throw Error(m)}
const money=n=>Number.isSafeInteger(n)&&n>=0
const sum=(a,f)=>a.reduce((s,p)=>s+f(p),0)
const uniq=a=>new Set(a).size===a.length
const median=a=>{a=[...a].sort((x,y)=>x-y);let i=a.length>>1;return a.length?(a[i]+a[a.length-1-i])/2:null}
const key=a=>JSON.stringify([...a].sort())
function cores(ids,mandatory=[]){
 ok(uniq(ids)&&mandatory.every(i=>ids.includes(i))&&uniq(mandatory))
 return ids.filter(i=>!mandatory.includes(i)).reduce((a,i)=>a.concat(a.map(c=>[...c,i])),[[...mandatory]])
}
function open({active,board,markets,cap,outside=0,reserve=0,snapshot,isCurrent,project}){
 ;[active,board,markets]=copy([active,board,markets])
 const all=active.concat(board), ids=all.map(p=>p.id)
 ok(typeof snapshot==="string"&&snapshot&&[cap,outside,reserve].every(money)&&uniq(ids)&&uniq(ids.map(i=>String(i).split(":")[0]))&&ids.every(i=>typeof i==='string'&&i)&&all.every(p=>money(p.cost)&&money(p.exit??0)))
 ok(sum(active,p=>p.m)===200&&active.every(p=>money(p.m)&&p.m<=40&&Array.isArray(p.split)&&sum(p.split,x=>x[1])===p.m&&p.split.every(([j,m])=>money(m)&&[1,2,3,4,5].includes(j))))
 ok(markets.length&&uniq(markets.map(m=>m.id)))
 const map=new Map(all.map(p=>[p.id,p])), pool=board.filter(p=>p.eligible===true&&p.board===true&&['likely','uncertain'].includes(p.availability)&&Number.isFinite(p.impact)&&!p.missing)
 const movable=p=>p.m&&!p.protected&&!p.agreed&&!p.lock&&!p.roleLocked&&!p.salaryLocked&&!p.verifiedCommitment&&p.status!=='must'&&p.financial!=='agreed'&&p.recruiting!=='committed'&&p.availability!=='committed'
 const fixed=p=>p.agreed||p.financial==='agreed'
 const scenarios=markets.map(s=>{
  const denied=new Set(s.deny||[]),fees=new Map(Object.entries(s.extra||{}))
  ok(s.id&&[...denied,...fees.keys()].every(i=>map.has(i))&&[...fees.values()].every(money))
  const price=p=>p.cost+(fixed(p)?0:fees.get(p.id)||0)
  const rows=pool.filter(p=>!denied.has(p.id)).sort((a,b)=>b.impact-a.impact||a.id.localeCompare(b.id))
  return {id:s.id,denied,price,rows}
 })
 const cache=new Map(),results=new Map(),pools=new Map()
 let generation=0,busy=false,calls=0,hits=0
 function guard(g=generation){if(g!==generation||!isCurrent(snapshot))throw new DOMException('Cancelled','AbortError')}
 function choices(s,p){
  const k=JSON.stringify([s.id,p.id])
  if(!pools.has(k))pools.set(k,s.rows.filter(q=>q.max>=p.m&&p.split.every(([j])=>q.spots.includes(j))))
  return pools.get(k)
 }
 function prepare(plan,s){
  const {out,offer,orders={},keep=[],ceilings={}}=plan
  ok(uniq(out)&&out.every(i=>active.includes(map.get(i))&&movable(map.get(i))))
  ok(uniq(keep)&&keep.every(i=>active.includes(map.get(i))&&!out.includes(i)))
  if(offer)ok(active.includes(map.get(offer.id))&&!out.includes(offer.id)&&movable(map.get(offer.id))&&money(offer.cost))
  const stay=active.filter(p=>!out.includes(p.id)).map(p=>({...p,cost:p.id===offer?.id?offer.cost:s.price(p)}))
  const blocked=stay.filter(p=>s.denied.has(p.id)&&!fixed(p)).map(p=>p.id)
  const exit=sum(out,i=>map.get(i).exit||0),fixedSpend=outside+exit+sum(stay,p=>p.cost)
  const slots=out.map(i=>{
   const ceiling=Object.hasOwn(ceilings,i)?ceilings[i]:Number.MAX_SAFE_INTEGER
   ok(money(ceiling))
   const p=map.get(i),list=choices(s,p).filter(q=>s.price(q)<=ceiling),order=Object.hasOwn(orders,i)?orders[i]:null
   if(order)ok(uniq(order))
   if(!order)return {p,list}
   const index=new Set(list.map(q=>q.id))
   return {p,list:order.filter(id=>index.has(id)).map(id=>map.get(id))}
  })
  const budget=cap-reserve-fixedSpend
  const meta={market:s.id,exit,fixedSpend,budget,retention:sum(stay.filter(p=>keep.includes(p.id)),p=>p.cost),blocked,depth:slots.map(({list})=>list.length)}
  return {stay,slots,meta}
 }
 function build(plan,s){
  const {stay,slots,meta}=prepare(plan,s)
  let left=meta.budget
  const deals=[],used=new Set()
  if(meta.blocked.length)return {...meta,status:'unavailable'}
  if(left<0)return {...meta,status:'short',shortfall:-left}
  for(const {p,list} of slots){
   const q=list.find(x=>!used.has(x.id)&&s.price(x)<=left)
   if(!q){
    const costs=list.filter(x=>!used.has(x.id)).map(s.price)
    return {...meta,status:'unfilled',deals,left,opening:p.id,shortfall:costs.length?Math.min(...costs)-left:null}
   }
   used.add(q.id);left-=s.price(q)
   deals.push({...q,m:p.m,split:p.split,cost:s.price(q),replaces:p.id})
  }
  const rows=active.map(p=>stay.find(x=>x.id===p.id)||deals.find(x=>x.replaces===p.id))
  ok(sum(rows,p=>p.cost)+outside+meta.exit+reserve+left===cap)
  return {...meta,rows,deals,left,total:cap-reserve-left,status:'ready'}
 }
 function depth(plan,baseWab){
  guard();ok(plan.out.length===1&&Number.isFinite(baseWab))
  return scenarios.map(s=>{
   const {stay,slots:[{p,list}],meta}=prepare(plan,s)
   const funded=meta.blocked.length?[]:list.filter(q=>s.price(q)<=meta.budget)
   const verified=funded.flatMap(q=>{
    const rows=active.map(x=>x.id===p.id?{...q,m:p.m,split:p.split}:stay.find(y=>y.id===x.id))
    const m=cache.get(signature(rows))
    return m?[{id:q.id,wab:m.wab,delta:m.wab-baseWab,left:meta.budget-s.price(q),savings:p.cost-meta.exit-s.price(q)}]:[]
   }).sort((a,b)=>b.wab-a.wab)
   return {...meta,eligible:list.length,funded:funded.length,verified:verified.length,better:verified.filter(x=>x.delta>0).length,cheaperBetter:verified.filter(x=>x.delta>0&&x.savings>0).length,median:median(verified.map(x=>x.wab)),best:verified[0]??null,verifiedIds:verified.map(x=>x.id)}
  })
 }
 const signature=rows=>JSON.stringify(rows.filter(p=>p.m).map(p=>[p.id,p.split,p.m]))
 function seed(rows,metrics,version){
  guard();ok(version===snapshot&&Number.isFinite(metrics?.wab)&&metrics.verified!==false&&!metrics.provisional&&(metrics.odds==null||Number.isFinite(metrics.odds)&&metrics.odds>=0&&metrics.odds<=1))
  const rotation=rows.filter(p=>p.m)
  ok(sum(rotation,p=>p.m)===200&&uniq(rotation.map(p=>p.id))&&rotation.every(p=>map.has(p.id)&&money(p.m)&&p.m<=40&&sum(p.split,x=>x[1])===p.m))
  const k=signature(rows),prior=cache.get(k)
  ok(!prior||['wab','odds','rank'].every(i=>prior[i]===metrics[i]),'Conflicting projection')
  cache.set(k,copy(metrics))
 }
 async function run(plans,{limit=12,progress=()=>{}}={}){
  guard();ok(!busy&&money(limit));busy=true
  const g=generation,start=calls
  try{
   plans=copy(plans)
   for(const s of scenarios)for(const plan of plans){
    guard(g)
    const k=JSON.stringify([s.id,plan])
    if(results.has(k))continue
    const r=build(plan,s)
    if(r.status==='ready'){
     const sig=signature(r.rows)
     if(cache.has(sig))hits++
     else{
      if(calls-start>=limit)return false
      calls++
      const m=await project(copy(r.rows.filter(p=>p.m)),{total:r.total,committed:outside+r.exit+sum(r.rows.filter(p=>!p.m),p=>p.cost)})
      guard(g);seed(r.rows,m,snapshot)
     }
     r.metrics=cache.get(sig);r.status='verified'
    }
    results.set(k,r);progress(copy(r),copy(plan))
    if(results.size%10===0||r.metrics)await new Promise(f=>setTimeout(f,0))
   }
   guard(g);return true
  }finally{busy=false}
 }
 function view(plan){
  guard()
  const cases=scenarios.map(s=>results.get(JSON.stringify([s.id,plan]))||{market:s.id,status:'pending'})
  const done=cases.filter(r=>r.metrics),w=done.map(r=>r.metrics.wab)
  return copy({snapshot,plan,cases,total:cases.length,pending:cases.filter(r=>r.status==='pending').length,complete:w.length,zero:w.filter(v=>v>=0).length,median:median(w),worst:w.length?Math.min(...w):null,best:w.length?Math.max(...w):null})
 }
 function importVerified(rows,metrics,version){
  ok(!busy&&version===snapshot)
  seed(rows,metrics,version)
 }
 return {run,view,depth,seed:importVerified,cancel(){generation++},counts:()=>({calls,hits}),finance:plan=>{guard();return copy(scenarios.map(s=>prepare(plan,s).meta))}}
}
function retention(ids,must=[],orders={}){
 return cores(ids,must).map(keep=>({keep,out:ids.filter(i=>!keep.includes(i)),orders}))
}
function matched(views,id){
 const pairs=[]
 for(const a of views.filter(v=>v.plan.keep.includes(id))){
  const shared=a.plan.keep.filter(x=>x!==id)
  for(const b of views.filter(v=>v.plan.keep.length===a.plan.keep.length&&!v.plan.keep.includes(id)&&shared.every(i=>v.plan.keep.includes(i)))){
   ok(a.snapshot===b.snapshot&&a.total===b.total&&a.cases.every((r,i)=>r.market===b.cases[i].market))
   const both=a.cases.flatMap((r,i)=>{const t=b.cases[i];return r.metrics&&t.metrics?[{market:r.market,wab:r.metrics.wab-t.metrics.wab,budget:r.budget-t.budget,flex:r.left-t.left}]:[]})
   pairs.push({shared:key(shared),other:b.plan.keep.find(i=>!shared.includes(i)),both,coverage:both.length+'/'+a.total,full:both.length===a.total,completionDelta:a.complete-b.complete})
  }
 }
 const enough=pairs.length>=4&&pairs.every(x=>x.full)&&new Set(pairs.map(x=>x.shared)).size>=2&&new Set(pairs.map(x=>x.other)).size>=2
 const center=f=>median(pairs.map(p=>f(p.both)))
 return {pairs,headline:enough?{central:center(x=>median(x.map(t=>t.wab))),worstPairedDelta:center(x=>Math.min(...x.map(t=>t.wab))),budget:center(x=>median(x.map(t=>t.budget))),flex:center(x=>median(x.map(t=>t.flex)))}:null}
}
function frontier(views){
 const a=views.filter(v=>!v.pending&&v.complete)
 const axes=v=>[v.complete,v.zero,v.worst,v.median,-v.plan.out.length,Math.min(...v.cases.filter(r=>r.metrics).map(r=>r.left))]
 return a.filter(v=>!a.some(w=>{const x=axes(v),y=axes(w);return x.every((z,i)=>z<=y[i])&&x.some((z,i)=>z<y[i])}))
}
function markets({preferred=[],extra={},misses=[],restricted=[]}){
 ok(uniq(preferred)&&uniq(misses))
 return [{id:'listed'},...preferred.map(id=>({id:'without '+id,deny:[id]})),
 {id:'prices',extra},{id:'combined',extra,deny:[...new Set([...misses,...restricted])]}]
}
function alternatives(scope,plans,baseWab){
 const rows=plans.flatMap(plan=>scope.depth(plan,baseWab))
 return [...new Set(rows.map(r=>r.market))].map(market=>{
  const a=rows.filter(r=>r.market===market),targets=[...new Set(a.flatMap(r=>r.verifiedIds))]
  return {market,targets,paths:a.reduce((n,r)=>n+r.verified,0),byOpening:a}
 })
}
function compare(view,upside){
 ok(!upside||Number.isFinite(upside.wab))
 return {upside:copy(upside??null),...view,fragile:view.cases.filter(r=>!r.metrics&&r.status!=='pending').map(r=>r.market),
 acquisitions:view.plan.out.length,range:[view.worst,view.best]}
}
return {open,cores,retention,matched,frontier,markets,alternatives,compare}
})()
if(typeof module!=='undefined')module.exports=Recruiting30
