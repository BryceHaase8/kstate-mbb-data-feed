const KStateMarginal=(()=>{
 const current=typeof module==='undefined'?KStateCurrent:require('./current')
 const negotiation=typeof module==='undefined'?KStateNegotiation:require('./negotiation')
 const clone=structuredClone,num=Number.isFinite,cash=x=>Number.isSafeInteger(x)&&x>=0
 const check=(x,m)=>{if(!x)throw Error(m)}
 const fixed=p=>p.lock||p.roleLocked||p.protected||p.status==='must'||p.availability==='committed'
 const fits=(p,s)=>s.every(([j])=>p.spots.includes(j))
 const sum=(a,f)=>a.reduce((s,p)=>s+f(p),0)
 const canonical=x=>Array.isArray(x)?x.map(canonical):x&&typeof x==='object'?Object.fromEntries(Object.keys(x).sort().map(k=>[k,canonical(x[k])])):x
 const valid=m=>num(m?.wab)&&m.verified!==false&&!m.provisional
 const wait=()=>new Promise(r=>setTimeout(r,0))
 function stats(a){
  a=a.filter(num).sort((x,y)=>x-y)
  const n=a.length
  function q(t){const i=(n-1)*t,j=Math.floor(i);return n?a[j]+(a[Math.ceil(i)]-a[j])*(i-j):null}
  return {n,min:q(0),q1:q(.25),median:q(.5),q3:q(.75),max:q(1),mean:n?sum(a,x=>x)/n:null}
 }
 function open(config){
  const {snapshot,isCurrent,cap,outside=0,reserve=0,project,saveCopy,flex=false}=config
  check(snapshot&&typeof snapshot==='string'&&typeof isCurrent==='function'&&cash(reserve),'Version, freshness and reserve required')
  const active=clone(config.active),board=clone(config.board),sidebar=clone(config.sidebar)
  const safeBoard=board.map(p=>p.protected||p.roleLocked?{...p,available:false}:p)
  check(active.every(p=>typeof p.id==='string'&&p.id&&p.m>=0),'Invalid active roster')
  const api=current.open({active,board:safeBoard,cap,outside,project})
  const identities=new Set([...active,...api.screened()].map(x=>x.id.split(':')[0]))
  const unresolved=[]
  const uniqueBoard=new Set(safeBoard.filter(p=>p.board&&typeof p.id==='string'&&p.id).map(p=>p.id.split(':')[0]))
  for(const x of safeBoard){
   if(!x.board||!x.id||typeof x.id!=='string'||identities.has(x.id.split(':')[0])||x.eligible!==true||x.available===false||
    !['likely','uncertain'].includes(x.availability)||x.status==='out'||fixed(x)||x.exit||!Array.isArray(x.spots)||!x.spots.length||
    !x.spots.every(j=>Number.isInteger(j)&&j>=1&&j<=5))continue
   identities.add(x.id.split(':')[0])
   unresolved.push({id:x.id,spots:x.spots,priced:cash(x.cost)&&(x.cost>0||!!x.manual)&&
    (x.low==null||cash(x.low)&&x.low<=x.cost)&&(x.high==null||cash(x.high)&&x.high>=x.cost)})
  }
  const pool=api.screened(),rotation=active.filter(p=>p.m),by=new Map(rotation.map(p=>[p.id,p]))
  const total=outside+sum(active,p=>p.cost),committed=outside+sum(active.filter(p=>!p.m),p=>p.cost)
  const base={rows:active,total,left:cap-total,committed,metrics:null}
  const plans=new Map(),groups=new Map(),cache=new Map(),saved=new Set()
  let closed=false,epoch=0,busy=false,calls=0,hits=0,ready=false
  function guard(e=epoch){
   if(closed||e!==epoch||!isCurrent(snapshot))throw new DOMException('Stale or cancelled','AbortError')
  }
  function rows(r){
   return active.map(p=>{
    const move=r.moves.find(x=>x.out===p.id)
    if(move)return {...move.player,split:move.split,m:p.m}
    return r.shift?.id===p.id?{...p,split:r.shift.after}:p
   })
  }
  async function score(ps,funds,e){
   guard(e)
   const key=JSON.stringify([snapshot,funds,ps.map(p=>[p.id,p.m,p.split,p.cost])])
   if(cache.has(key)){hits++;return cache.get(key)}
   calls++
   const result=await project(clone(ps),clone(funds))
   guard(e)
   if(!valid(result))throw Error('Missing verified projection')
   cache.set(key,clone(result));return cache.get(key)
  }
  async function init(e){
   if(ready)return
   check(sum(rotation,p=>p.m)===200&&!rotation.some(p=>p.missing)&&valid(sidebar),'Need complete 200-minute reference and sidebar')
   const m=await score(rotation,{total,committed},e)
   guard(e)
   check(JSON.stringify(canonical(m))===JSON.stringify(canonical(sidebar)),'Raw sidebar mismatch')
   base.metrics=m;ready=true
  }
  function add(g,mode,moves,shift=null){
   const acquisition=sum(moves,x=>x.player.cost),exit=sum(moves,x=>by.get(x.out).exit??0)
   const net=acquisition+exit-sum(moves,x=>by.get(x.out).cost)
   const id=JSON.stringify([snapshot,mode,moves.map(x=>[x.out,x.player.id]),shift?.id])
   check(!plans.has(id),'Duplicate transaction')
   const left=base.left-net
   const r={id,mode,moves,shift,player:moves[0].player.id,acquisition,exit,net,savings:-net,
    total:total+net,left,affordable:left>=reserve,status:left>=reserve?'pending':'unaffordable',metrics:null,delta:null}
   plans.set(id,r);g[mode].push(r)
  }
  const extra=clone(config.extra??[])
  for(const p of rotation){
   const g={p,direct:[],flexible:[],package:[],other:[],protected:!!fixed(p),cancelled:new Set()}
   groups.set(p.id,g)
   if(g.protected)continue
   for(const c of pool){
    if(fits(c,p.split)){add(g,'direct',[{out:p.id,player:c,split:p.split}]);continue}
    let possible=false
    if(p.split.length===1)for(const q of rotation){
     if(q===p||fixed(q)||q.split.length!==1||q.m<p.m||!q.spots?.includes(p.split[0][0])||!fits(c,q.split))continue
     possible=true
     if(!flex)break
     const j=q.split[0][0],after=[...p.split]
     if(q.m>p.m)after.push([j,q.m-p.m])
     add(g,'flexible',[{out:p.id,player:c,split:[[j,p.m]]}],{id:q.id,before:q.split,after})
    }
    if(!possible||!flex)g.other.push({id:c.id,reason:possible?'flex permission':'outside one-swap roles'})
   }
  }
  for(const list of extra){
   check(list.length>=2&&list.length<=3&&new Set(list.map(x=>x.out)).size===list.length&&new Set(list.map(x=>x.id)).size===list.length,'Invalid package')
   const moves=list.map(({out,id})=>{
    const p=by.get(out),player=pool.find(x=>x.id===id)
    check(p&&!fixed(p)&&player&&fits(player,p.split),'Unauthorized package')
    return {out,player,split:p.split}
   })
   add(groups.get(moves[0].out),'package',moves)
  }
  function group(id){guard();check(groups.has(id),'Unknown rotation player');return groups.get(id)}
  function modeRows(g,mode){check(['direct','flexible','package'].includes(mode),'Unknown mode');return g[mode]}
  async function run(ids=[...groups.keys()],{mode='direct',batch=32,max=Infinity,retry=false,progress=()=>{}}={}){
   guard();check(!busy&&Number.isInteger(batch)&&batch>0,'Busy or invalid batch')
   const gs=[...new Set(ids)].map(group),e=epoch
   const jobs=gs.flatMap(g=>modeRows(g,mode).filter(r=>r.status==='pending'||retry&&r.status==='missing')).slice(0,max)
   busy=true
   try{
    await init(e);guard(e)
    for(const g of gs)g.cancelled.delete(mode)
    let done=0
    for(const r of jobs){
     guard(e)
     try{
      const m=await score(rows(r).filter(p=>p.m),{total:r.total,committed:committed+r.exit},e)
      guard(e);r.metrics=m;r.delta=m.wab-base.metrics.wab;r.status='verified';r.error=null
     }catch(err){guard(e);r.error=err.message;r.status='missing'}
     done++
     if(done===1||done%batch===0||done===jobs.length){
      progress({done,jobs:jobs.length,target:r.moves[0].out,id:r.id});await wait();guard(e)
     }
    }
   }catch(err){if(err.name==='AbortError')for(const g of gs)g.cancelled.add(mode);throw err}
   finally{busy=false}
  }
  function view(id,mode='direct',need=null){
   const g=group(id),p=g.p,list=modeRows(g,mode)
   const funded=list.filter(r=>r.affordable),v=funded.filter(r=>r.status==='verified')
   const pending=funded.filter(r=>r.status==='pending').length,missing=funded.length-v.length-pending
   const unique=a=>new Set(a.map(r=>r.player)).size
   const count=f=>v.filter(f).length
   const gaps=mode==='direct'&&!g.protected?unresolved.filter(x=>fits(x,p.split)):[]
   const counts={compatible:unique(list)+gaps.length,priced:unique(list)+gaps.filter(x=>x.priced).length,unresolved:gaps.length,submitted:board.length,screened:uniqueBoard.size,usable:pool.length,
    candidates:unique(list),plans:list.length,affordable:funded.length,affordablePlayers:unique(funded),
    unaffordable:list.length-funded.length,verified:v.length,verifiedPlayers:unique(v),pending,missing,
    cheaper:funded.filter(r=>r.net<0).length,better:count(r=>r.delta>0),
    betterCheaper:count(r=>r.delta>0&&r.net<0),worseCostlier:count(r=>r.delta<0&&r.net>0)}
   const distributions={acquisition:stats(funded.map(r=>r.acquisition)),net:stats(funded.map(r=>r.net)),delta:stats(v.map(r=>r.delta))}
   for(const k of ['wab','odds','adjEM','adjO','adjD','possession','wins','rank'])distributions[k]=stats(v.map(r=>r.metrics[k]))
   const sorted=v.slice().sort((a,b)=>b.delta-a.delta||a.net-b.net)
   const best=sorted[0],cheap=funded.slice().sort((a,b)=>a.net-b.net)[0]
   function pick(f){return sorted.filter(r=>num(f(r))).sort((a,b)=>f(b)-f(a))[0]?.id??null}
   const choices={wab:best?.id??null,offense:pick(r=>r.metrics.adjO),defense:pick(r=>num(r.metrics.adjD)?-r.metrics.adjD:null),
    savings:cheap?.id??null,betterCheaper:sorted.find(r=>r.net<0&&r.delta>0)?.id??null,
    continuity:pick(r=>-r.moves.length-Number(!!r.shift)),
    coverage:need?pick(r=>r.metrics.construction?.find(c=>c.label===need)?.minutes):null}
   let low=Infinity,last
   const frontier=[]
   for(const r of sorted){
    if(r.net<low||r.net===low&&last===r.delta){frontier.push(r.id);low=r.net;last=r.delta}
   }
   const status=g.protected?'protected':(mode==='package'&&!list.length||mode==='flexible'&&!flex)?'disabled':g.cancelled.has(mode)&&pending?'cancelled':
    pending||missing||gaps.length?v.length?'partial':missing||gaps.length?'unavailable':'pending':'complete'
   const overview={id,planned:p.cost,market:p.market,value:p.value,surplus:cash(p.value)?p.value-p.cost:null,split:p.split,m:p.m,
    counts,status,medianDelta:distributions.delta.median,best:best?.id??null,bestDelta:best?.delta??null,
    bestSavings:best?.savings??null,maxSavings:cheap?.savings??null,maxSavingsId:cheap?.id??null}
   return clone({overview,choices,frontier,distributions,plans:list,gaps,other:g.other,excluded:api.excluded,base})
  }
  function detail(id){
   guard();const r=plans.get(id);check(r,'Unknown plan')
   const after=rows(r)
   return clone({base,plan:r,rows:after,outside,cap,reserve,committed:committed+r.exit,retained:active.filter(p=>after.includes(p)||after.some(q=>q.id===p.id)).map(p=>p.id)})
  }
  async function salary(id,benchmark,grid,options={}){
   const g=group(id),p=g.p,b=plans.get(benchmark),e=epoch
   check([0,1,2,3].includes(options.limit??0),'Invalid additional move limit')
   const maximum=p.cost+base.left-reserve
   const header={maximum:maximum<0?null:maximum,premium:null,planned:p.cost}
   if(g.protected||p.salaryLocked)return {...header,status:'protected'}
   check(!busy,'Busy')
   if(b)check(b.moves[0].out===id,'Wrong target')
   const usable=b?.status==='verified'
   if(!ready)return {...header,status:'baseline pending'}
   const limit=options.limit??0
   const allowed=new Set(options.allowed??[])
   const locked=active.map(q=>q.id===id||limit&&allowed.has(q.id)&&!fixed(q)?q:{...q,roleLocked:true})
   const engine=negotiation.open({active:locked,board:safeBoard,cap,outside,snapshot,sidebar,limit,flex:flex&&!!options.flex,
    isCurrent:()=>e===epoch&&!closed&&isCurrent(snapshot),project:async(ps,f)=>{
     const m=await project(ps.map(q=>({...q,roleLocked:by.get(q.id)?.roleLocked})),f)
     guard(e);return valid(m)?m:null
    }})
   busy=true
   try{
    const range=await engine.range(id,grid,{reserve,progress:options.progress})
    guard(e)
    const steps=range.steps.map(s=>{
     const plans=[s.baseline,...s.alternatives].filter(x=>x.left>=reserve&&valid(x.metrics))
     const best=plans.sort((a,b)=>b.metrics.wab-a.metrics.wab)[0]
     const wab=best?.metrics.wab??null
     return {salary:s.salary,wab,plan:best??null,competitive:num(wab)&&wab>=0,matches:usable&&num(wab)?wab>=b.metrics.wab:null}
    })
    const high=f=>steps.filter(f).at(-1)?.salary??null
    const zero=high(s=>s.competitive),match=high(s=>s.matches),both=high(s=>s.matches&&s.competitive)
    const status=b?.status==='pending'?'incomplete':usable&&view(id,b.mode).overview.status!=='complete'?'incomplete':!range.complete?'incomplete':!usable?b?.status==='missing'?'projection missing':'replacement unavailable':
     both!=null?'both met':zero==null&&match==null?'neither met':zero==null?'below zero':'below replacement'
    return {...header,status,benchmark:usable?detail(benchmark):null,zero,match,both,steps,complete:range.complete&&status!=='incomplete',
     premium:status==='both met'?Math.max(0,both-p.cost):null,change:status==='both met'?both-p.cost:null}
   }finally{engine.close();busy=false}
  }
  function save(id,name){
   const d=detail(id)
   check(d.plan.status==='verified'&&d.plan.left>=reserve&&name?.trim()&&saveCopy,'Only verified funded copies')
   const newId=crypto.randomUUID()
   check(!saved.has(newId),'Duplicate ID');saved.add(newId)
   return saveCopy({...d,snapshot,id:newId,name:name.trim()})
  }
  return {run,view,detail,save,salary,overview:()=>[...groups.keys()].map(id=>view(id).overview),
   counts:()=>({calls,hits}),cancel(){epoch++},close(){closed=true;epoch++;api.close();cache.clear()}}
 }
 return {open,stats}
})()
if(typeof module!=='undefined')module.exports=KStateMarginal
