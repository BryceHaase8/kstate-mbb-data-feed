// Salary-only module. One isolated, immutable basketball snapshot per session.
const KStateNegotiation=(()=>{
 const current=typeof module!=='undefined'?require('./current.js'):KStateCurrent
 const clone=structuredClone, cash=n=>Number.isSafeInteger(n)&&n>=0
 const check=(ok,m)=>{if(!ok)throw Error(m)}
 const locked=p=>p.lock||p.status==='must'||p.availability==='committed'||p.roleLocked
 const sum=(xs,f)=>xs.reduce((a,x)=>a+f(x),0)
 const fits=(p,s)=>s.every(([k])=>p.spots.includes(k))
 const valid=m=>Number.isFinite(m?.wab)
 const pause=()=>new Promise(r=>setTimeout(r,0))
 const sorted=x=>Array.isArray(x)?x.map(sorted):x&&typeof x==='object'?Object.fromEntries(Object.keys(x).sort().map(k=>[k,sorted(x[k])])):x
 const equal=(a,b)=>JSON.stringify(sorted(a))===JSON.stringify(sorted(b))
 function open(config){
  const {project,saveCopy,cap,outside=0,limit=0,flex=false,snapshot}=config
  check(typeof snapshot==='string'&&snapshot,'Missing projection snapshot')
  const active=clone(config.active),sidebar=clone(config.sidebar)
  const cache=new Map()
  let closed=false,started=false,calls=0,hits=0
  function guard(){if(closed||config.isCurrent?.(snapshot)===false)throw new DOMException('Stale or cancelled','AbortError')}
  const key=rows=>JSON.stringify(rows.map(p=>[p.id,p.m,p.split]).sort((a,b)=>a[0]<b[0]?-1:a[0]>b[0]?1:0))
  // ID resolves to exactly one immutable player object in this session. No cross-session reuse.
  async function raw(rows,funds){
   guard();calls++
   const m=await project(clone(rows),clone(funds))
   guard();return clone(m)
  }
  async function cached(rows,funds){
   guard()
   const k=key(rows)
   if(cache.has(k)){hits++;return clone(await cache.get(k))}
   const request=raw(rows,funds)
   cache.set(k,request)
   try{return clone(await request)}catch(e){cache.delete(k);throw e}
  }
  const api=current.open({...config,project:cached})
  const pool=api.screened(),by=new Map(active.map(p=>[p.id,p]))
  const spend=outside+sum(active,p=>p.cost),left=cap-spend
  const committed=outside+sum(active.filter(p=>!p.m),p=>p.cost)
  let ready=false
  async function range(id,grid,{reserve=0,market=null,value=null,need=null,openings=[],maxVisits=50000,maxScores=8000,progress=()=>{}}={}){
   guard();check(!started,'Open a fresh snapshot');started=true
   const target=by.get(id)
   check(target?.m&&!locked(target)&&!target.salaryLocked,'Select an unlocked rotation player')
   check(cash(reserve)&&cash(maxVisits)&&cash(maxScores)&&grid.length<=64&&grid.every(cash),'Invalid settings')
   const planned=target.cost,prices=[...new Set([planned,...grid])].sort((a,b)=>a-b)
   const ceiling=planned+left-reserve,minutes=sum(active,p=>p.m)
   check(minutes<=200,'Over 200 minutes')
   const rotation=active.filter(p=>p.m)
   const original={rows:clone(active),total:spend,left,committed,metrics:null}
   if(minutes===200&&!rotation.some(p=>p.missing)){
    const m=await raw(rotation,{total:spend,committed})
    if(valid(m)){
     check(valid(sidebar)&&equal(m,sidebar),'Sidebar mismatch: supply identical raw metric fields')
     const probe=planned?planned-1:1
     const altered=rotation.map(p=>p.id===id?{...p,cost:probe}:p)
     check(equal(m,await raw(altered,{total:spend+probe-planned,committed})),'Salary-sensitive or nondeterministic projection')
     cache.set(key(rotation),clone(m));original.metrics=m
    }
   }
   if(valid(sidebar)&&!valid(original.metrics)&&minutes===200)throw Error('Missing baseline projection')
   const moves=[],records=[],seen=new Set()
   const movable=rotation.filter(p=>p.id!==id&&!locked(p))
   const stats={visits:0,duplicates:0,pruned:0,projected:0,missing:0,enumerated:true}
   const preview=prices.map(salary=>({salary,left:ceiling+reserve-salary,metrics:salary<=ceiling?original.metrics:null}))
   let last=performance.now()
   async function yieldIfNeeded(){
    if(performance.now()-last>20){progress({...stats,unique:records.length,preview:preview.map(p=>({...p,metrics:clone(p.metrics)}))});await pause();guard();last=performance.now()}
   }
   for(const split of openings){
    check(Array.isArray(split)&&split.length&&split.every(([j,m])=>Number.isInteger(j)&&j>=1&&j<=5&&Number.isInteger(m)&&m>0),'Bad opening')
    const m=sum(split,a=>a[1])
    check(m<=40&&m+minutes<=200,'No opening')
    for(const p of pool)if(fits(p,split))moves.push({p,split:clone(split),m,net:-p.cost})
   }
   if(limit)for(const o of movable)for(const p of pool){
    const net=o.cost-(o.exit??0)-p.cost
    if(fits(p,o.split))moves.push({o,p,net,m:o.m,split:o.split})
    else if(flex&&o.split.length===1)for(const q of movable){
     if(q===o||q.m<o.m||q.split.length!==1||!q.spots?.includes(o.split[0][0])||!p.spots.includes(q.split[0][0]))continue
     const after=clone(o.split)
     if(q.m>o.m)after.push([q.split[0][0],q.m-o.m])
     moves.push({o,p,net,m:o.m,split:[[q.split[0][0],o.m]],shift:{id:q.id,before:q.split,after}})
    }
   }
   moves.sort((a,b)=>b.net-a.net)
   function build(path,salary){
    const rows=active.map(p=>p.id===id?{...p,cost:salary}:p)
    for(const x of path){
     const add={...x.p,m:x.m,split:x.split}
     if(x.o)rows[rows.indexOf(x.o)]=add
     else rows.push(add)
     if(x.shift){const i=rows.findIndex(p=>p.id===x.shift.id);rows[i]={...rows[i],split:x.shift.after}}
    }
    return rows
   }
   function visit(path){
    const maxOffer=ceiling+sum(path,x=>x.net)
    if(maxOffer<prices[0]){stats.pruned++;return}
    const k=key(build(path,planned))
    if(seen.has(k)){stats.duplicates++;return}
    seen.add(k)
    records.push({path,maxOffer,fees:sum(path,x=>x.o?.exit??0),preferred:sum(path,x=>+!!x.o?.preferred),shifts:path.filter(x=>x.shift).length,metrics:null,state:'pending'})
   }
   let stopAt=maxVisits,cut=false
   async function walk(path,start,depth,used){
    for(let i=start;i<moves.length;i++){
     if(stats.visits>=stopAt){stats.enumerated=false;cut=true;return}
     stats.visits++
     if(!(stats.visits%128))await yieldIfNeeded()
     const x=moves[i]
     if(depth>1&&!x.o)continue
     const ids=[x.p.id,x.o?.id,x.shift?.id].filter(Boolean)
     if(ids.some(k=>used.has(k)))continue
     const next=[...path,x]
     if(next.length===depth)visit(next)
     else await walk(next,i+1,depth,new Set([...used,...ids]))
     if(cut)return
    }
   }
   for(let n=1;n<=Math.max(1,limit);n++){
    cut=false
    stopAt=n===2&&limit===3?Math.floor((maxVisits+stats.visits)/2):maxVisits
    await walk([],0,n,new Set())
   }
   records.sort((a,b)=>a.path.length-b.path.length||b.maxOffer-a.maxOffer)
   const queue=records.filter(r=>r.path.length===1)
   const pairs=records.filter(r=>r.path.length===2),triples=records.filter(r=>r.path.length===3)
   for(let i=0;i<Math.max(pairs.length,triples.length);i++){
    if(pairs[i])queue.push(pairs[i])
    if(triples[i])queue.push(triples[i])
   }
   stats.byDepth=[0,0,0]
   for(const r of queue){
    if(stats.projected>=maxScores)break
    await yieldIfNeeded();guard()
    const salary=Math.min(planned,r.maxOffer)
    const rows=build(r.path,salary).filter(p=>p.m)
    if(sum(rows,p=>p.m)===200&&!rows.some(p=>p.missing)){
     try{
      stats.projected++;stats.byDepth[r.path.length-1]++
      r.metrics=await cached(rows,{total:cap-reserve-r.maxOffer+salary,committed:committed+r.fees})
     }catch(e){guard();r.error=e.message}
    }
    r.state=valid(r.metrics)?'verified':'missing'
    if(r.state==='missing')stats.missing++
    else for(const p of preview)if(p.salary>ceiling&&p.salary<=r.maxOffer&&(!p.metrics||p.metrics.wab<r.metrics.wab)){
     p.metrics=r.metrics;p.provisional=true;p.remaining=r.maxOffer-p.salary+reserve
    }
   }
   const continuity=(a,b)=>a.path.length-b.path.length||a.preferred-b.preferred||a.shifts-b.shifts||b.metrics.wab-a.metrics.wab
   const labels=new Map()
   const findNeed=m=>m?.construction?.find(c=>c.label===need)?.minutes
   function choose(list){
    labels.clear()
    function pick(name,fn){
     let winner,best=-Infinity
     for(const r of list){const n=fn(r);if(Number.isFinite(n)&&n>best){winner=r;best=n}}
     if(winner)labels.set(winner,[...(labels.get(winner)||[]),name])
    }
    if(!list.length)return []
    labels.set(list.reduce((a,b)=>continuity(a,b)<=0?a:b),['Continuity'])
    pick('WAB',r=>r.metrics.wab)
    if(need)pick('Coverage',r=>findNeed(r.metrics)>findNeed(original.metrics)?findNeed(r.metrics):null)
    pick('Offense',r=>r.metrics.adjO)
    pick('Defense',r=>Number.isFinite(r.metrics.adjD)?-r.metrics.adjD:null)
    pick('Cash',r=>r.maxOffer)
    if(labels.size<5){
     const sorted=list.slice().sort((a,b)=>b.metrics.wab-a.metrics.wab)
     for(const diverse of [true,false])for(const r of sorted){
      if(labels.size>=5)break
      if(!labels.has(r)&&(!diverse||![...labels.keys()].some(q=>q.path[0].o===r.path[0].o)))labels.set(r,['Alternative'])
     }
    }
    return [...labels.keys()]
   }
   guard()
   const shared=records.map(r=>r.state==='verified'?prices.filter(p=>p<=r.maxOffer).length:0)
   stats.priceReuses=sum(shared,n=>Math.max(0,n-1))
   stats.unique=records.length;stats.calls=calls;stats.cacheHits=hits
   const token=new WeakMap()
   const steps=prices.map(salary=>{
    const candidates=records.filter(r=>r.maxOffer>=salary)
    const verified=candidates.filter(r=>r.state==='verified')
    const pending=candidates.filter(r=>r.state==='pending').length
    const missing=candidates.length-pending-verified.length
    const partial=!stats.enumerated||!!pending
    const free=ceiling-salary,keep=free>=0
    const recommended=keep?null:verified.reduce((a,b)=>!a||continuity(b,a)<0?b:a,null)
    const best=keep?original.metrics:recommended?.metrics??null
    const state=valid(best)?(keep?'unchanged':partial||missing?'provisional':'verified'):
     keep?'missing':verified.length?'provisional':missing?'missing':partial?'exhausted':'infeasible'
    const ranked=choose(verified)
    function detail(r){
     const rows=build(r?.path??[],salary)
     const m=r?r.metrics:original.metrics
     const changes=(r?.path??[]).map(x=>({out:x.o??null,in:rows.find(p=>p.id===x.p.id),shift:x.shift,exit:x.o?.exit??0,net:x.net}))
     const total=outside+sum(rows,p=>p.cost)+(r?.fees??0)
     const result=clone({salary,rows,changes,total,left:cap-total,reserve,fees:r?.fees??0,committed:committed+(r?.fees??0),metrics:m,
      maxOffer:r?.maxOffer??ceiling,labels:labels.get(r)??[],incremental:total-spend-(salary-planned),
      wabChange:valid(m)&&valid(original.metrics)?m.wab-original.metrics.wab:null,
      provisional:!!r&&(partial||!!missing),verified:valid(m)})
     if(valid(m)&&result.left>=reserve&&!result.provisional)token.set(result,clone(result))
     return result
    }
    const alternatives=ranked.map(detail)
    const baseline=detail(null)
    const options=verified.map(r=>r.metrics.wab)
    if(keep&&valid(original.metrics))options.push(original.metrics.wab)
    return {salary,delta:salary-planned,beforeCash:free+reserve,required:Math.max(0,-free),state,baseline,
     selected:keep?baseline:recommended?alternatives[0]:null,alternatives,optional:keep,
     coverage:{financial:candidates.length,verified:verified.length,missing,pending,complete:!partial&&!missing},
     meets:options.some(w=>w>=0),unprojected:candidates.find(r=>r.state!=='verified')?detail(candidates.find(r=>r.state!=='verified')):null}
   })
   const highestTested=steps.filter(s=>s.meets).at(-1)?.salary??null
   const complete=steps.every(s=>s.coverage.complete&&s.state!=='missing')
   ready=true
   guard()
   return {original,steps,stats,complete,highestTested,objective:highestTested!==null?'reached':complete?'none':'unknown',
    header:{planned,market,value,left,maxUnchanged:planned+left<0?null:planned+left,maxAfterReserve:ceiling<0?null:ceiling,
     aboveValue:cash(value)?planned-value:null},excluded:clone(api.excluded),
    async save(result,name){guard();check(token.has(result)&&name&&saveCopy,'Cannot save this result');return saveCopy(clone({...token.get(result),outside,cap,snapshot}),name)},
    paths(salary){guard();check(prices.includes(salary),'Unknown salary')
     return records.filter(r=>r.maxOffer>=salary).map(r=>({state:r.state,maxOffer:r.maxOffer,metrics:clone(r.metrics),moves:clone(r.path.map(x=>({out:x.o?.id,in:x.p.id,shift:x.shift}))) }))}}
  }
  const call=k=>async(...args)=>{guard();check(ready,'Run parity and salary checks first');const r=await api[k](...args);guard();return r}
  return {range,scan:call('scan'),opportunity:call('opportunity'),close(){closed=true;api.close();cache.clear()},counts:()=>({calls,hits})}
 }
 return {open}
})()
if(typeof module!=='undefined')module.exports=KStateNegotiation
