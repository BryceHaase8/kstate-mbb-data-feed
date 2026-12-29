// V2.2: exact quote math plus opt-in single exchanges. One immutable scenario per session.
const KStateSalary=(()=>{
 const marginal=typeof module==='undefined'?KStateMarginal:require('./marginal')
 const current=typeof module==='undefined'?KStateCurrent:require('./current')
 const copy=structuredClone, cash=n=>Number.isSafeInteger(n)&&n>=0, num=Number.isFinite
 const check=(x,msg)=>{if(!x)throw Error(msg)}
 const sum=(a,f)=>a.reduce((s,p)=>s+f(p),0)
 const protectedRow=p=>!!(p.protected||p.lock||p.roleLocked||p.salaryLocked||p.status==='must'||p.availability==='committed'||p.verifiedCommitment||p.financial==='agreed'||p.recruiting==='committed')
 const valid=m=>num(m?.wab)&&m.verified!==false&&!m.provisional&&(m.odds==null||num(m.odds)&&m.odds>=0&&m.odds<=1)
 const canon=x=>Array.isArray(x)?x.map(canon):x&&typeof x==='object'?Object.fromEntries(Object.keys(x).sort().map(k=>[k,canon(x[k])])):x
 const equal=(a,b)=>JSON.stringify(canon(a))===JSON.stringify(canon(b))
 const wait=()=>new Promise(r=>setTimeout(r,0))
 function open(c){
  const {cap,outside=0,reserve=0,snapshot,isCurrent,project,saveCopy,probe=project}=c
  check(cash(cap)&&cash(outside)&&cash(reserve)&&reserve<=cap&&typeof snapshot==='string'&&snapshot&&typeof isCurrent==='function'&&typeof project==='function','Invalid snapshot')
  const active=copy(c.active),board=copy(c.board),sidebar=copy(c.sidebar)
  const allowed=c.allowed==null?null:new Set(c.allowed)
  const rotation=active.filter(p=>p.m>0),by=new Map(active.map(p=>[p.id,p]))
  const validator=current.open({active,board:[],cap,outside,project})
  validator.close()
  const spent=outside+sum(active,p=>p.cost),committed=outside+sum(active.filter(p=>!p.m),p=>p.cost)
  const room=cap-spent-reserve
  const cache=new Map(),verified=new Set(),failed=new Map(),catalog=new Map(),permissions=new Set(),engines=new Set()
  const counters={screenMs:0,checks:0,projections:0,marginal:0,reused:0}
  let busy=false,closed=false,epoch=0,parity=false
  function guard(e=epoch){
   if(closed||e!==epoch||!isCurrent(snapshot))throw new DOMException('Stale or cancelled','AbortError')
  }
  function quote(id,offer){
   guard()
   const p=by.get(id)
   check(p&&cash(offer),'Select roster player and valid salary')
   const locked=protectedRow(p)
   check(!locked||offer===p.cost,'Protected salary')
   const delta=offer-p.cost,total=spent+delta,left=cap-total,available=left-reserve
   check(Number.isSafeInteger(total),'Invalid total')
   return {id,planned:p.cost,offer,delta,market:p.market,value:p.value,locked,spent,total,left,reserve,available,
    maximum:p.cost+room<0?null:p.cost+room,required:Math.max(0,-available),freed:Math.max(0,-delta),
    needsChange:available<0,state:available<0?'shortfall':delta<0?'freed':'unchanged'}
  }
  function table(id,offer,extra=null){
   const q=quote(id,offer)
   const levels=extra??[Math.round(q.planned*.9),Math.round(q.planned*1.1)]
   return [...new Set(q.locked?[q.planned]:[q.planned,offer,q.maximum,...levels].filter(cash))].sort((a,b)=>a-b).map(x=>quote(id,x))
  }
  const key=ps=>JSON.stringify(ps.map(p=>[p.id,p.m,p.split]))
  const originalKey=key(rotation)
  function checkBase(){
   check(valid(sidebar)&&sum(rotation,p=>p.m)===200&&!rotation.some(p=>p.missing),'Complete rotation and verified reference required')
  }
  async function prove(id,e){
   checkBase()
   if(verified.has(id))return
   const p=by.get(id)
   if(!parity){
    counters.checks++
    const m=await probe(copy(rotation),{total:spent,committed});guard(e)
    check(valid(m)&&equal(m,sidebar),'Raw sidebar mismatch')
    parity=true
   }
   await wait();guard(e)
   const delta=p.cost?-1:1
   counters.checks++
   const m=await probe(copy(rotation.map(q=>q===p?{...q,cost:q.cost+delta}:q)),{total:spent+delta,committed:committed+(p.m?0:delta)})
   guard(e);check(valid(m)&&equal(m,sidebar),'Salary invariance failed')
   verified.add(id)
  }
  function makeMarket(flex=false){
   guard()
   const engine=marginal.open({snapshot,isCurrent:s=>!closed&&isCurrent(s),cap,outside,reserve,sidebar,saveCopy,flex,
    active:active.map(p=>protectedRow(p)?{...p,protected:true}:p),
    board:board.map(p=>protectedRow(p)||p.recruiting==='unavailable'?{...p,available:false}:p),
    project:async(ps,funds)=>{
     guard()
     const k=key(ps)
     if(k!==originalKey&&cache.has(k)){counters.reused++;return copy(cache.get(k).metrics)}
     counters.marginal++
     const m=await project(ps,funds);guard()
     if(k===originalKey){check(valid(m)&&equal(m,sidebar),'Raw sidebar mismatch');parity=true}
     else if(valid(m))cache.set(k,{metrics:copy(m),source:'marginal'})
     return m
    }})
   engines.add(engine);return engine
  }
  function assemble(id,offer,t){
   return active.map(p=>{
    if(p.id===id)return {...p,cost:offer}
    if(p.id===t.out)return {...t.player,split:t.split,m:p.m}
    if(p.id===t.shift?.id)return {...p,split:t.shift.after}
    return p
   })
  }
  function screen(mode){
   if(catalog.has(mode))return catalog.get(mode)
   check(['direct','flexible'].includes(mode),'Invalid search mode')
   const started=performance.now(),market=makeMarket(mode==='flexible'),paths=[],gaps=[]
   try{
    for(const o of rotation){
     if(protectedRow(o)||allowed&&!allowed.has(o.id))continue
     const v=market.view(o.id,mode)
     if(v.gaps.length)gaps.push(o.id)
     for(const r of v.plans){
      const t={...r.moves[0],id:r.id,mode,shift:r.shift,savings:r.savings,exit:r.exit}
      t.key=key(assemble(null,0,t).filter(x=>x.m))
      paths.push(t)
     }
    }
   }finally{market.close();engines.delete(market)}
   const result={paths,gaps}
   counters.screenMs+=performance.now()-started
   catalog.set(mode,result);return result
  }
  function applicable(q,mode){
   const {paths,gaps}=screen(mode)
   const all=paths.filter(t=>t.out!==q.id&&t.shift?.id!==q.id)
   const funded=all.filter(t=>t.savings+q.available>=0)
   return {all,funded,gaps:gaps.filter(x=>x!==q.id)}
  }
  function summarize(q,t,record){
   const o=by.get(t.out),m=record.metrics
   return {id:t.id,mode:t.mode,out:t.out,in:t.player.id,split:t.split,minutes:o.m,shift:t.shift,outSalary:o.cost,
    price:t.player.cost,exit:t.exit,savings:t.savings,additionalSpend:Math.max(0,-t.savings),total:q.total-t.savings,
    left:q.left+t.savings,available:q.available+t.savings,wab:m.wab,delta:m.wab-sidebar.wab,
    odds:m.odds??null,oddsDelta:num(m.odds)&&num(sidebar.odds)?m.odds-sidebar.odds:null,
    rank:m.rank??null,rankGain:num(m.rank)&&num(sidebar.rank)?sidebar.rank-m.rank:null,source:record.source}
  }
  function view(id,offer,{mode='direct',all=false}={}){
   const q=quote(id,offer)
   if(!permissions.has(JSON.stringify([id,mode])))return {quote:q,status:'not requested',results:[]}
   const {all:paths,funded,gaps}=applicable(q,mode)
   if(!verified.has(id)&&funded.length)return {quote:q,status:'unverified',results:[]}
   const a=[],errors=[]
   for(const t of funded){
    const m=cache.get(t.key)
    if(m)a.push(summarize(q,t,m))
    else if(failed.has(t.key))errors.push(t.id)
   }
   a.sort((x,y)=>y.delta-x.delta||y.savings-x.savings)
   const frontier=[]
   let high=-Infinity,last
   for(const r of a)if(r.savings>high||r.savings===high&&last===r.delta){frontier.push(r);last=r.delta;high=r.savings}
   const greatest=frontier.at(-1),best=a[0],max=funded.reduce((b,t)=>!b||t.savings>b.savings?t:b,null)
   const compact=[...new Set([best,greatest,...frontier,...a].filter(Boolean))].slice(0,5)
   const pending=funded.length-a.length-errors.length
   return copy({quote:q,status:pending?'partial':errors.length||gaps.length?'missing':funded.length?'evaluated':'no funded screened swap',
    coverage:{screened:paths.length,eliminated:paths.length-funded.length,funded:funded.length,verified:a.length,pending,missing:errors.length,gaps},
    best:best?.id??null,greatest:greatest?.id??null,maxFinancial:max?{id:max.id,savings:max.savings,verified:cache.has(max.key)}:null,
    frontier:frontier.map(r=>r.id),results:all?a:compact})
  }
  async function search(id,offer,{mode='direct',upgrade=false,max=6,retry=false,progress=()=>{}}={}){
   const q=quote(id,offer)
   check(!busy&&!q.locked&&cash(max)&&max>0,'Busy, protected or invalid depth')
   check(q.needsChange||upgrade,'No corrective move required. Request optional alternatives explicitly.')
   const e=epoch
   busy=true
   try{
    const {funded}=applicable(q,mode)
    permissions.add(JSON.stringify([id,mode]))
    if(!funded.length)return view(id,offer,{mode})
    await wait();guard(e)
    await prove(id,e);guard(e)
    const cached=funded.filter(t=>cache.has(t.key)).length
    counters.reused+=cached
    if(cached)progress(view(id,offer,{mode}))
    await wait();guard(e)
    const impact=t=>(t.player.impact-by.get(t.out).impact)*by.get(t.out).m
    const queue=funded.filter(t=>!cache.has(t.key)&&(retry||!failed.has(t.key)))
    queue.sort((a,b)=>impact(b)-impact(a)||b.savings-a.savings)
    const saver=queue.slice().sort((a,b)=>b.savings-a.savings)[0]
    const order=[...new Set([queue[0],saver,...queue].filter(Boolean))]
    for(const t of order.slice(0,max)){
     guard(e)
     if(cache.has(t.key))continue
     const ps=assemble(id,offer,t),total=q.total-t.savings
     check(total===sum(ps,p=>p.cost)+outside+t.exit&&total+reserve<=cap,'Financial mismatch')
     try{
      counters.projections++
      const m=await project(copy(ps.filter(x=>x.m)),{total,committed:committed+t.exit+(by.get(id).m?0:q.delta)})
      guard(e);check(valid(m),'Missing verified projection')
      cache.set(t.key,{metrics:copy(m),source:'salary'});failed.delete(t.key)
     }catch(err){guard(e);failed.set(t.key,err.message)}
     progress(view(id,offer,{mode}));await wait();guard(e)
    }
    guard(e);return view(id,offer,{mode})
   }finally{busy=false}
  }
  function detail(id,offer,plan=null,mode='direct'){
   const q=quote(id,offer)
   checkBase()
   const before={rows:active,total:spent,left:cap-spent,committed,metrics:sidebar}
   if(plan===null)return copy({before,quote:q,rows:active.map(p=>p.id===id?{...p,cost:offer}:p),total:q.total,left:q.left,committed:committed+(by.get(id).m?0:q.delta),metrics:sidebar,exit:0})
   const t=catalog.get(mode)?.paths.find(x=>x.id===plan)
   check(t&&verified.has(id)&&permissions.has(JSON.stringify([id,mode]))&&t.out!==id&&t.shift?.id!==id&&cache.has(t.key)&&q.available+t.savings>=0,'Unavailable transaction')
   const record=cache.get(t.key)
   return copy({before,quote:q,rows:assemble(id,offer,t),metrics:record.metrics,committed:committed+t.exit+(by.get(id).m?0:q.delta),...summarize(q,t,record)})
  }
  function save(id,offer,plan,name,mode='direct'){
   const d=detail(id,offer,plan,mode)
   check(saveCopy&&name?.trim()&&d.left>=reserve&&sum(d.rows,p=>p.cost)+outside+d.exit===d.total,'Require independent funded save')
   return saveCopy({...d,plan,id:crypto.randomUUID(),snapshot,cap,reserve,outside,name:name.trim()})
  }
  return {quote,table,view,search,detail,save,marginal:makeMarket,counts:()=>({...counters}),cancel(){epoch++},
   close(){closed=true;epoch++;for(const a of engines)a.close();cache.clear();catalog.clear();engines.clear()}}
 }
 return {open}
})()
if(typeof module!=='undefined')module.exports=KStateSalary
