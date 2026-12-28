// Retention Decision Explorer. Each solve fixes a returner set in the existing planner.
const KStateRetentionNext=(()=>{
 const copy=structuredClone
 const money=x=>Number.isSafeInteger(x)&&x>=0
 const check=(x,msg)=>{if(!x)throw Error(msg)}
 const sum=(xs,f)=>xs.reduce((s,x)=>s+f(x),0)
 const athlete=id=>id.split(':')[0]
 const must=p=>!!p.lock||p.status==='must'||p.availability==='committed'
 function open(config){
  const {cap,outside=0,project:host,saveCopy,snapshot,isCurrent,coreWorkerURL:workerURL="strategy/core-worker.js"}=config
  const input=copy(config.rows),reference=copy(config.reference??null)
  const active=copy(config.active??[]).filter(p=>p.m>0)
  const count=config.opts?.count??(active.length>=5?active.length:10)
  const opts={...copy(config.opts??{}),count}
  check(money(cap)&&money(outside)&&Number.isInteger(count)&&count>=5&&count<=200,'Invalid cap or rotation')
  check(typeof snapshot==='string'&&snapshot&&typeof host==='function'&&typeof isCurrent==='function','Need versioned host projection')
  check(Object.keys(opts).every(k=>['count','goals','carry','floors','seconds'].includes(k)),'Unsupported optimizer override')
  const acquired=[],cache=new Map(),seeded=new Set(),seedIssues=[]
  let hits=0,calls=0,seedSolver,auto=false,stage='idle'
  const release=new Set(config.release??[])
  const prune=config.prune!==false
  opts.noTrim=!prune
  const activeIdsAll=new Set(active.map(p=>p.id))
  check(active.length===activeIdsAll.size,'Duplicate active player')
  const seen=new Set(),board=[],pool=[],excluded=[],issues=[]
  for(const p of input){
   check(typeof p.id==='string'&&p.id&& !seen.has(athlete(p.id)),'Duplicate or missing athlete')
   seen.add(athlete(p.id))
   const hard=!!(must(p)||p.verifiedCommitment||p.protected||p.roleLocked||p.salaryLocked||p.financial==='agreed'||p.recruiting==='committed')
   if(hard){check(p.status!=='out','Protected exclusion');p.status='must'}
   if(p.roleLocked&&!p.lock){
    const q=active.find(x=>x.id===p.id)
    check(q?.split?.length,'Supply locked role');p.lock=q.m;p.split=q.split
   }
   if(!p.returner&&activeIdsAll.has(p.id)){
    if(release.has(p.id)){check(!hard,'Protected acquisition');release.delete(p.id);p.status='out'}
    else {check(p.status!=='out','Explicit release required');p.status='must'}
    acquired.push({id:p.id,hard,protected:p.status==='must',cost:p.cost,exit:p.exit??0})
   }
   if(p.recruiting==='unavailable')p.available=false
   if(p.lock&&p.spots?.length>1)check(p.split?.length,'Need locked split')
   p.status??='open';p.exit??=0
   check(['must','open','out'].includes(p.status)&&money(p.exit),'Check status or departure obligation')
   check(!(must(p)&&p.status==='out'),'Unlock before excluding '+p.id)
   if(must(p))p.status='must'
   const unavailable=p.available===false||p.availability==='unavailable'||p.eligible===false
   const missing=p.eligible!==true?'eligibility':!money(p.cost)?'price':
    !Number.isFinite(p.impact)?'impact':!Array.isArray(p.spots)||!p.spots.length||
    !p.spots.every(j=>Number.isInteger(j)&&j>=1&&j<=5)||new Set(p.spots).size!==p.spots.length?'position':
    !Number.isInteger(p.max??32)||(p.max??32)<1||(p.max??32)>40?'minutes':p.missing||null
   if(p.returner){
    if(unavailable){
     check(!must(p),'Unavailable mandatory returner '+p.id)
     p.status='out'
    }
    if(p.eligible==null&&p.status==='open')p.status='out'
    p.issue=unavailable?'unavailable':missing
    p.surplus=money(p.value)&&money(p.cost)?p.value-p.cost:null
    board.push(p)
   }else{
    const reason=unavailable?'unavailable':missing||(!must(p)&&(!p.board||!['likely','uncertain'].includes(p.availability))?'access':
     !p.cost&&!p.manual&&!must(p)?'unverified price':null)
    if(reason||p.status==='out'){
     if(must(p))issues.push({id:p.id,reason})
     excluded.push({id:p.id,reason:reason||'excluded'})
     p.status='out'
    }
   }
   pool.push(p)
  }
  check(!release.size,'Unknown acquisition release')
  check(active.every(p=>pool.some(x=>x.id===p.id)),'Active rotation missing from inputs')
  const fixed=board.filter(must),free=board.filter(p=>p.status==='open')
  const buyers=pool.filter(p=>!p.returner&&p.status!=='out'),mandatory=buyers.filter(must)
  const otherExit=sum(pool.filter(p=>!p.returner&&p.status==='out'),p=>p.exit)
  // A strictly stronger, no dearer substitute with the same eligible minutes
  // can replace an optional player if enough alternatives survive all picks.
  const room=count-fixed.length-mandatory.length
  const optional=buyers.filter(p=>!must(p))
  const reducible=p=>!p.exit&&!p.assignedSplit&&!p.role&&!p.lock
  const removed=new Set()
  if(prune&&!Object.values(opts.goals??{}).some(Boolean)&&!Object.values(opts.floors??{}).some(Boolean)&&!opts.carry){
   const kept=[]
   for(const p of optional.slice().sort((a,b)=>b.impact-a.impact)){
    if(!reducible(p))continue
    let n=0
    for(const q of kept){
     if(+q.impact.toFixed(7)>+p.impact.toFixed(7)&&q.cost<=p.cost&&(q.max??32)>=(p.max??32)&&p.spots.every(j=>q.spots.includes(j)))n++
     if(n>=room)break
    }
    if(n>=room)removed.add(p.id)
    else kept.push(p)
   }
  }
  const reduced=pool.filter(p=>!removed.has(p.id))
  const net=optional.map(p=>p.cost-p.exit).sort((a,b)=>a-b)
  const optionalExit=sum(optional,p=>p.exit)
  const cost=ps=>ps.every(p=>money(p.cost))?sum(ps,p=>p.cost):null
  const forcedExit=otherExit+sum(board.filter(p=>p.status==='out'),p=>p.exit)
  const required=cost([...fixed,...mandatory])
  const preferred=board.filter(p=>p.preferred).map(p=>p.id)
  const activeIds=new Set(active.map(p=>p.id))
  const summary={cap,count,outside,eligible:board.filter(p=>p.eligible===true).length,
   mandatoryRetention:cost(fixed),mandatoryAcquisition:cost(mandatory),forcedExit,
   unallocated:required==null||issues.length?null:cap-outside-required-forcedExit}
  const plans=new Map(),order=[],details=new Map()
  let solver,closed=false,busy=false,epoch=0,indexed=false
  function guard(e=epoch){
   if(closed||e!==epoch||isCurrent?.(snapshot)===false)throw new DOMException('Cancelled or stale','AbortError')
  }
  function cancel(){epoch++;seedSolver?.close();seedSolver=null;solver?.close();solver=null}
  async function project(ps,funds){
   const e=epoch;guard(e)
   const k=JSON.stringify([snapshot,ps.map(p=>[p.id,p.m,p.split,p.cost]),funds])
   if(cache.has(k)){hits++;return copy(cache.get(k))}
   calls++
   const m=await host(copy(ps),copy(funds))
   guard(e)
   check(Number.isFinite(m?.wab)&&m.verified!==false&&!m.provisional,'Missing verified WAB')
   cache.set(k,copy(m));return m
  }
  async function verifyReference(){
   if(!reference)return
   check(sum(active,p=>p.m)===200&&active.every(p=>money(p.cost)&&Array.isArray(p.split)&&sum(p.split,x=>x[1])===p.m),'Invalid reference')
   const total=outside+sum(active,p=>p.cost)
   check(reference.total===total,'Reference cost mismatch')
   const raw=await project(active,{total,committed:outside})
   const norm=x=>Array.isArray(x)?x.map(norm):x&&typeof x==='object'?Object.fromEntries(Object.keys(x).sort().map(k=>[k,norm(x[k])])):x
   check(JSON.stringify(norm(reference.metrics))===JSON.stringify(norm(raw)),'Reference projection mismatch')
   reference.picks=copy(active)
  }
  const wait=()=>new Promise(r=>setTimeout(r,0))
  const tags=ps=>ps.map(p=>p.id)
  const activeKey=JSON.stringify(tags(board.filter(p=>activeIds.has(p.id))).sort())
  function register(keep){
   const retained=tags(keep).sort(),id=JSON.stringify(retained)
   const departed=board.filter(p=>!retained.includes(p.id))
   const exit=otherExit+sum(departed,p=>p.exit)
   const retention=cost(keep)
   const acquisitionBudget=retention==null?null:cap-outside-exit-retention
   let status='financial',reason=null
   const bad=keep.find(p=>p.issue)
   const slots=count-keep.length
   if(bad||issues.length){status='missing';reason=bad?.issue||issues[0].reason}
   else if(slots<mandatory.length||slots>buyers.length){status='infeasible';reason='rotation size'}
   else if(acquisitionBudget<cost(mandatory)+optionalExit+sum(net.slice(0,slots-mandatory.length),x=>x)){status='infeasible';reason='minimum acquisition cost'}
   const row={id,retained,departed:tags(departed),count:keep.length,retention,exit,outside,acquisitionBudget,
    active:id===activeKey,core:preferred.length>0&&preferred.every(k=>retained.includes(k)),status,reason}
   plans.set(id,row)
  }
  async function index(progress=()=>{}){
   guard();if(indexed)return plans.size
   check(!busy,'Already running');busy=true
   const e=epoch
   try{
    await verifyReference();guard(e)
    plans.clear();order.length=0
    const max=Math.min(count-mandatory.length-fixed.length,free.length)
    let total=0,n=1
    for(let k=0;k<=max;k++){total+=n;n=n*(free.length-k)/(k+1)}
    check(total<=100000,'Over 100,000 combinations. Narrow Open classifications before indexing.')
    function* enumerate(i,set){
     yield set
     if(set.length<max)for(let j=i;j<free.length;j++)yield* enumerate(j+1,[...set,free[j]])
    }
    if(max<0){total=1;register(fixed)}
    else for(const set of enumerate(0,[])){
     register([...fixed,...set])
     if(plans.size%256===0){progress(plans.size,total);await wait();guard(e)}
    }
    const buckets=new Map()
    for(const p of plans.values())if(p.status==='financial'){
     if(!buckets.has(p.count))buckets.set(p.count,[])
     buckets.get(p.count).push(p)
    }
    // Reproducible shuffle independent of salary. Alternate by count.
    let seed=17091
    for(const group of buckets.values()){
     for(let i=group.length-1;i>0;i--){
      seed=(Math.imul(seed,1664525)+1013904223)>>>0
      const j=Math.floor((i+1)*seed/4294967296)
      ;[group[i],group[j]]=[group[j],group[i]]
     }
    }
    const pending=sum([...buckets.values()],g=>g.length)
    const groups=[...buckets.values()].sort((a,b)=>Number(b[0].active)-Number(a[0].active))
    for(let i=0;order.length<pending;i++)for(const g of groups)if(g[i])order.push(g[i].id)
    indexed=true;progress(plans.size,total);return plans.size
   }finally{busy=false}
  }
  const requireIndex=()=>{guard();check(indexed,'Index first')}
  async function evaluate(id,e){
   const p=plans.get(id)
   check(p,'Unknown plan')
   if(!['financial','provisional','incomplete'].includes(p.status))return
   if(p.status!=="financial"){solver?.close();solver=null}
   const states=Object.fromEntries(board.map(r=>[r.id,p.retained.includes(r.id)?'must':'out']))
   try{
    solver??=RosterDecisions.session({rows:reduced,cap,outside,opts:stage==='retry'?{...opts,seconds:2*(opts.seconds??3)}:opts,workerURL,project})
    const result=await solver.plan({states})
    guard(e)
    if(result.error){
     if(result.error!=="infeasible"){solver?.close();solver=null}
     if(p.status!=='provisional')Object.assign(p,{status:result.error==='infeasible'?'infeasible':'incomplete',reason:result.error})
     return
    }
    const picks=result.picks,selected=tags(picks)
    check(picks.length===count&&sum(picks,x=>x.m)===200&&picks.every(x=>x.m>0&&x.m<=40),'Invalid rotation')
    check(JSON.stringify(result.retained.slice().sort())===id,'Retention mismatch')
    const incoming=picks.filter(x=>!x.returner)
    const acquisition=cost(incoming)
    const exit=sum(pool.filter(x=>!selected.includes(x.id)),x=>x.exit)
    check(exit===sum(result.exitCosts,x=>x[1])&&result.total===p.retention+acquisition+outside+exit&&result.total<=cap,'Commitment mismatch')
    check(result.metrics.verified!==false,'Unverified host projection')
    const status=result.warning?'provisional':'evaluated'
    const r={...p,status,reason:result.warning??null,exit,acquisitionBudget:cap-p.retention-outside-exit,acquisition,
     incoming:tags(incoming),total:result.total,left:result.left,metrics:copy(result.metrics)}
    plans.set(id,r);details.set(id,result)
   }catch(err){
    guard(e);solver?.close();solver=null
    if(p.status!=='provisional')Object.assign(p,{status:'incomplete',reason:String(err.message)})
   }
  }
  function tally(rs){
   const t={total:rs.length,evaluated:0,provisional:0,missing:0,financial:0,infeasible:0,incomplete:0}
   for(const x of rs)t[x.status]++
   return t
  }
  const verified=()=>[...plans.values()].filter(p=>p.status==='evaluated')
  async function analyze(progress=()=>{},retry=true){
   guard();check(!auto&&!busy,'Already analyzing')
   auto=true;const e=epoch
   try{
    stage='index'
    await index((done,total)=>progress({stage,done,total}));guard(e)
    const pending=order.filter(k=>plans.get(k).status==='financial')
    const counts=[...new Set(pending.map(k=>plans.get(k).count))].sort((a,b)=>a-b)
    const report=async id=>{
     guard(e);progress({stage,id,coverage:tally([...plans.values()])})
     await wait();guard(e)
    }
    const attempt=async id=>{
     guard(e)
     if(plans.get(id)?.status==='financial'){await evaluate(id,e);await report(id)}
    }
    stage='count'
    for(const n of counts){
     if(seeded.has(n))continue
     const states=Object.fromEntries(board.filter(p=>p.issue&&!must(p)).map(p=>[p.id,'out']))
     try{
      seedSolver=RosterDecisions.session({rows:reduced,cap,outside,opts:{...opts,returnCount:n},workerURL,project})
      const r=await seedSolver.plan({states})
      guard(e)
      if(r.error)seedIssues.push({count:n,error:r.error})
      else {
       check(r.retained.length===n,'Wrong retention worker')
       const id=JSON.stringify(r.retained.slice().sort())
       await attempt(id)
      }
     }catch(err){guard(e);seedIssues.push({count:n,error:String(err.message)})}finally{seedSolver?.close();seedSolver=null}
     seeded.add(n)
    }
    stage='core'
    await attempt(activeKey)
    if(preferred.length)for(const n of counts){
     const id=pending.find(k=>{const r=plans.get(k);return r.count===n&&r.core&&r.status==='financial'})
     if(id)await attempt(id)
    }
    stage='all'
    for(const id of pending)await attempt(id)
    if(retry)for(const id of order)if(plans.get(id).status==='incomplete'&&/time|stopped/i.test(plans.get(id).reason)){
     stage='retry'
     await evaluate(id,e);await report(id)
    }
    stage='finished';return view()
   }catch(err){
    stage=e!==epoch||err.name==='AbortError'?'stopped':'error'
    if(stage==='stopped')throw new DOMException('Cancelled','AbortError')
    throw err
   }finally{auto=false}
  }
  function pairs(id,count=null){
   requireIndex();check(board.some(p=>p.id===id),'Unknown athlete')
   const list=[]
   for(const r of plans.values()){
    if(!r.retained.includes(id)||count!=null&&r.count!==count)continue
    const shared=r.retained.filter(k=>k!==id)
    for(const q of free){
     if(r.retained.includes(q.id))continue
     const b=plans.get(JSON.stringify([...shared,q.id].sort()))
     if(!b)continue
     const ok=r.status==='evaluated'&&b.status==='evaluated'
     const blocked=r.status==='infeasible'||b.status==='infeasible'
     const pair={withId:r.id,withoutId:b.id,other:q.id,count:r.count,shared,status:ok?'matched':blocked?'blocked':'unresolved'}
     if(ok)Object.assign(pair,{wab:r.metrics.wab-b.metrics.wab,retention:r.retention-b.retention,
      budget:r.acquisitionBudget-b.acquisitionBudget,acquisition:r.acquisition-b.acquisition,total:r.total-b.total,
      gained:r.incoming.filter(k=>!b.incoming.includes(k)),lost:b.incoming.filter(k=>!r.incoming.includes(k))})
     list.push(pair)
    }
   }
   return list
  }
  const median=xs=>{
   const a=xs.sort((a,b)=>a-b),i=Math.floor(a.length/2)
   return !a.length?null:a.length%2?a[i]:(a[i-1]+a[i])/2
  }
  function insight(p,count){
   const list=pairs(p.id,count),m=list.filter(a=>a.status==='matched')
   const unknown=list.filter(a=>a.status==='unresolved').length
   const distinct=k=>new Set(m.map(x=>JSON.stringify(x[k]))).size
   const by=k=>[...new Set(m.map(a=>a[k]))].map(value=>{
    const sample=m.filter(a=>a[k]===value)
    return {value,n:sample.length,median:median(sample.map(a=>a.wab))}
   })
   const counts=by('count'),others=by('other')
   const status=p.status!=='open'?'fixed':unknown||m.length<4||distinct('other')<2||distinct('shared')<2?'insufficient':'supported'
   const diff=k=>status==='supported'?median(m.map(x=>x[k])):null
   const signs=[...counts,...others].map(a=>a.median)
   return {id:p.id,planned:p.cost,value:p.value,status,matched:m.length,possible:list.length,unknown,blocked:list.length-m.length-unknown,
    wab:diff('wab'),budget:diff('budget'),retention:diff('retention'),acquisition:diff('acquisition'),total:diff('total'),
    byCount:counts,byAlternative:others,mixed:status==='supported'&&signs.some(x=>x>0)&&signs.some(x=>x<0)}
  }
  function view({count=null,advanced=false,priorities=true}={}){
   requireIndex()
   const all=[...plans.values()],v=verified().sort((a,b)=>b.metrics.wab-a.metrics.wab||a.total-b.total)
   const counts=[...new Set(all.map(p=>p.count))].sort((a,b)=>a-b)
   const landscape=counts.map(n=>({count:n,...tally(all.filter(p=>p.count===n)),best:v.find(p=>p.count===n)??null}))
   const target=v.filter(p=>p.metrics.wab>=0)
   const reps=new Map(),absent=[]
   function label(name,p){
    if(!p){absent.push(name);return}
    if(!reps.has(p.id))reps.set(p.id,{plan:p,labels:[]})
    reps.get(p.id).labels.push(name)
   }
   label('Best Overall',v[0])
   label('Best Continuity',target.slice().sort((a,b)=>b.count-a.count)[0])
   label('Preferred Core',v.find(p=>p.core))
   label('Best Financial',target.slice().sort((a,b)=>a.retention-b.retention)[0])
   const coverage=tally(all)
   return copy({stage,summary,board,acquired,reference,optimizedActive:v.find(p=>p.active)??null,landscape,
    strategies:[...reps.values()],absent,coverage,complete:coverage.evaluated+coverage.infeasible===all.length,
    priorities:priorities?board.map(p=>insight(p,count)):[],advanced:advanced?v:undefined,
    diagnostics:{hits,calls,pruned:removed.size,seedIssues,issues,excluded}})
  }
  function detail(id){
   requireIndex();check(plans.has(id),'Unknown plan')
   return copy({row:plans.get(id),result:details.get(id)??null})
  }
  function compare(ids){
   requireIndex()
   check(ids.length>0&&ids.length<=4&&new Set(ids).size===ids.length&&ids.every(id=>plans.get(id)?.status==='evaluated'),'Select 1–4 distinct solved plans')
   return {reference:copy(reference),plans:ids.map(detail)}
  }
  function save(id,name){
   const {row,result}=detail(id)
   check(row.status==='evaluated'&&result.left>=0&&typeof saveCopy==='function'&&typeof name==='string'&&name.trim(),'Need verified funded plan and new name')
   return saveCopy({...result,id:crypto.randomUUID(),snapshot,row,board:copy(board)},name.trim())
  }
  return {index,analyze,view,pairs,detail,compare,save,cancel,close(){closed=true;cancel();cache.clear();details.clear()}}
 }
 return {open}
})()
