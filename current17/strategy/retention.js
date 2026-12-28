// Retention Decision Explorer. Each solve fixes a returner set in the existing planner.
const KStateRetention=(()=>{
 const copy=structuredClone
 const money=x=>Number.isSafeInteger(x)&&x>=0
 const check=(x,msg)=>{if(!x)throw Error(msg)}
 const sum=(xs,f)=>xs.reduce((s,x)=>s+f(x),0)
 const athlete=id=>id.split(':')[0]
 const must=p=>!!p.lock||p.status==='must'||p.availability==='committed'
 function open(config){
  const {cap,outside=0,project,saveCopy,snapshot,isCurrent,workerURL}=config
  const input=copy(config.rows),reference=copy(config.reference??null)
  const active=copy(config.active??[]).filter(p=>p.m>0)
  const count=config.opts?.count??(active.length>=5?active.length:10)
  const opts={...copy(config.opts??{}),count}
  check(money(cap)&&money(outside)&&Number.isInteger(count)&&count>=5&&count<=200,'Invalid cap or rotation')
  check(typeof snapshot==='string'&&snapshot&&typeof project==='function','Need versioned host projection')
  check(Object.keys(opts).every(k=>['count','goals','carry','floors','seconds'].includes(k)),'Unsupported optimizer override')
  const seen=new Set(),board=[],pool=[],excluded=[],issues=[]
  for(const p of input){
   check(typeof p.id==='string'&&p.id&& !seen.has(athlete(p.id)),'Duplicate or missing athlete')
   seen.add(athlete(p.id))
   if(!p.returner&&active.some(x=>x.id===p.id)&&!p.releaseAllowed){
    check(p.status!=='out','Explicit departure permission required')
    p.status='must'
   }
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
  check(active.every(p=>pool.some(x=>x.id===p.id)),'Active rotation missing from inputs')
  const fixed=board.filter(must),free=board.filter(p=>p.status==='open')
  const buyers=pool.filter(p=>!p.returner&&p.status!=='out'),mandatory=buyers.filter(must)
  const otherExit=sum(pool.filter(p=>!p.returner&&p.status==='out'),p=>p.exit)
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
  function cancel(){epoch++;solver?.close();solver=null}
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
   else if(acquisitionBudget<cost(mandatory)){status='infeasible';reason='fixed costs'}
   const row={id,retained,departed:tags(departed),count:keep.length,retention,exit,outside,acquisitionBudget,
    active:id===activeKey,core:preferred.length>0&&preferred.every(k=>retained.includes(k)),status,reason}
   plans.set(id,row)
  }
  async function index(progress=()=>{}){
   guard();if(indexed)return plans.size
   check(!busy,'Already running');busy=true
   const e=epoch
   try{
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
    for(const group of buckets.values())group.sort((a,b)=>Number(b.active)-Number(a.active)||Number(b.core)-Number(a.core)||b.acquisitionBudget-a.acquisitionBudget)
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
    solver??=RosterDecisions.session({rows:pool,cap,outside,opts,workerURL,project})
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
  async function run(n=8,progress=()=>{},ids=null){
   requireIndex();check(!busy&&Number.isInteger(n)&&n>=1,'Busy or invalid batch')
   const list=ids?[...new Set(ids)]:order.filter(id=>plans.get(id).status==='financial')
   const e=epoch;busy=true
   try{
    for(const [i,k] of list.slice(0,n).entries()){
     guard(e);await evaluate(k,e);guard(e)
     progress(copy(plans.get(k)),i+1,Math.min(n,list.length))
     await wait();guard(e)
    }
   }finally{busy=false}
  }
  function view(f={}){
   requireIndex()
   const all=[...plans.values()]
   const grade=(p,k)=>p.metrics?.construction?.[k]
   const atLeast=(x,y)=>y==null||Number.isFinite(x)&&x>=y
   const rows=all.filter(p=>
    (f.include??[]).every(k=>p.retained.includes(k))&&
    !(f.exclude??[]).some(k=>p.retained.includes(k))&&
    (f.count==null||p.count===f.count)&&atLeast(p.retention,f.minSpend)&&
    (f.maxSpend==null||p.retention!=null&&p.retention<=f.maxSpend)&&
    atLeast(p.metrics?.wab,f.minWab)&&atLeast(p.metrics?.odds,f.minOdds)&&
    Object.entries(f.needs??{}).every(([k,v])=>atLeast(grade(p,k)?.grade,v.grade)&&atLeast(grade(p,k)?.coverage,v.coverage)))
   function tally(ps){
    const counts={total:ps.length,evaluated:0,financial:0,missing:0,incomplete:0,infeasible:0,provisional:0}
    for(const p of ps)counts[p.status]++
    return counts
   }
   const wab=p=>p.metrics.wab
   function best(ps,score=wab){
    let winner=null,max=-Infinity
    for(const p of ps){
     const s=score(p)
     if(Number.isFinite(s)&&(s>max||s===max&&wab(p)>wab(winner))){winner=p;max=s}
    }
    return winner?.id??null
   }
   const verified=ps=>ps.filter(p=>p.status==='evaluated')
   const good=verified(rows),target=good.filter(p=>wab(p)>=0)
   const landscape=[...new Set(rows.map(p=>p.count))].sort((a,b)=>a-b).map(count=>{
    const ps=rows.filter(p=>p.count===count)
    return {count,...tally(ps),best:best(verified(ps)),provisionalBest:best(ps.filter(p=>p.status==='provisional'))}
   })
   const shortcuts={highest:best(good),most:best(target,p=>p.count),cheapest:best(target,p=>-p.retention),
    core:best(good.filter(p=>p.core)),offense:best(good,p=>p.metrics.adjO),
    defense:best(good,p=>Number.isFinite(p.metrics.adjD)?-p.metrics.adjD:null),
    need:f.need?best(good,p=>grade(p,f.need)?.[f.by==='coverage'?'coverage':'grade']):null}
   const competitive=good.filter(p=>wab(p)>=(f.threshold??0))
   const insights=board.map(p=>{
    const has=r=>r.retained.includes(p.id)
    const yes=good.filter(has),no=good.filter(r=>!has(r))
    const kept=competitive.filter(has).length
    const withId=best(yes),withoutId=best(no)
    const a=plans.get(withId),b=plans.get(withoutId)
    return {id:p.id,planned:p.cost,market:p.market,value:p.value,withId,withoutId,
     withCount:yes.length,withoutCount:no.length,withWab:a?.metrics.wab??null,withoutWab:b?.metrics.wab??null,
     insufficient:!a||!b,kept,competitive:competitive.length,frequency:competitive.length?kept/competitive.length:null}
   })
   return copy({summary,reference,board,excluded,issues,coverage:tally(all),filtered:tally(rows),rows,landscape,shortcuts,insights})
  }
  function detail(id){
   requireIndex();check(plans.has(id),'Unknown plan')
   return copy({row:plans.get(id),result:details.get(id)??null})
  }
  function compare(ids){
   requireIndex()
   check(ids.length>0&&ids.length<=4&&new Set(ids).size===ids.length&&ids.every(id=>details.has(id)),'Select 1–4 distinct solved plans')
   return {reference:copy(reference),plans:ids.map(detail)}
  }
  function save(id,name){
   const {row,result}=detail(id)
   check(row.status==='evaluated'&&result.left>=0&&typeof saveCopy==='function'&&typeof name==='string'&&name.trim(),'Need verified funded plan and new name')
   return saveCopy({...result,snapshot,row,board:copy(board)},name.trim())
  }
  return {index,view,detail,compare,save,run,cancel,close(){closed=true;cancel()},one:(id,progress)=>run(1,progress,[id])}
 }
 return {open}
})()
