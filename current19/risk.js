// Deterministic, snapshot-scoped current roster stress tests.
const KStateRisk=(()=>{
 const marginal=typeof module==='undefined'?KStateMarginal:require('./marginal')
 const copy=structuredClone,num=Number.isFinite,cash=x=>Number.isSafeInteger(x)&&x>=0
 const check=(x,m)=>{if(!x)throw Error(m)}
 const sum=(a,f)=>a.reduce((s,x)=>s+f(x),0)
 const canonical=x=>Array.isArray(x)?x.map(canonical):x&&typeof x==='object'?Object.fromEntries(Object.keys(x).sort().map(k=>[k,canonical(x[k])])):x
 const key=x=>JSON.stringify(canonical(x))
 const tick=()=>new Promise(r=>setTimeout(r,0))
 const stats=marginal.stats
 function* subsets(xs,n,i=0,a=[]){
  if(!n){yield a;return}
  for(let j=i;j<=xs.length-n;j++)yield* subsets(xs,n-1,j+1,[...a,xs[j]])
 }
 function combinations(ids,n,offset=0,limit=12){
  check([offset,n,limit].every(cash)&&n<=ids.length&&new Set(ids).size===ids.length,'Invalid combination request')
  let total=1
  for(let i=0;i<n;i++)total=total*(ids.length-i)/(i+1)
  const groups=[]
  let i=0
  for(const a of subsets(ids,n)){if(groups.length>=limit)break;if(i++>=offset)groups.push(a)}
  return {total,offset,groups}
 }
 function open(c){
  const {modelVersion,accessVersion,cap,outside=0,snapshot,isCurrent,project,saveCopy}=c
  const sidebar=copy(c.sidebar),active=copy(c.active),board=copy(c.board)
  check(typeof snapshot==='string'&&snapshot&&typeof isCurrent==='function'&&cash(cap)&&cap>0&&cash(outside),'Invalid snapshot')
  const original=outside+sum(active,p=>p.cost)
  const rotation=active.filter(p=>p.m)
  check(sum(rotation,p=>p.m)===200,'Need 200 planned minutes before stress')
  const by=new Map(active.map(p=>[p.id,p]))
  function assumption(p,market=false){
   const financial=p.salaryLocked||p.agreed?'agreed':p.financial??(p.manual?'negotiating':'unknown')
   const recruiting=p.availability==='committed'||p.verifiedCommitment?'committed':p.recruiting??(p.availability==='uncertain'?'uncertain':'unknown')
   check(['agreed','negotiating','estimated','unknown'].includes(financial)&&['committed','priority','uncertain','unavailable','unknown'].includes(recruiting),'Invalid assumption')
   const protectedRole=!!(p.lock||p.protected||p.roleLocked||p.status==='must'||recruiting==='committed')
   return {id:p.id,financial,recruiting,protectedRole,fixed:financial==='agreed',source:p.source??(p.manual?'manual':'model'),
    group:market?'market':p.returner?'retention':'acquisition',planned:p.cost,expected:p.expected??p.cost,low:p.low,high:p.high,m:p.m,split:p.split,
    verifiedCommitment:!!p.verifiedCommitment,exit:p.exit??0}
  }
  check(active.every(p=>p.returner===true||p.returner===false),'Specify retention or acquisition for every planned player')
  const assumptions=active.map(p=>assumption(p)),info=new Map(assumptions.map(p=>[p.id,p]))
  const roster=active.map(p=>({...p,protected:info.get(p.id).protectedRole}))
  const candidates=board.map(p=>p.recruiting==='unavailable'||p.recruiting==='committed'||p.verifiedCommitment?{...p,available:false}:p)
  const api=marginal.open({active:roster,board:candidates,cap,outside,snapshot,isCurrent,project,sidebar,flex:true})
  const edges=new Map(),cases=new Map(),cache=new Map()
  let epoch=0,busy=false,closed=false,calls=0,hits=0,baseline
  function guard(e=epoch){
   if(closed||epoch!==e||!isCurrent(snapshot))throw new DOMException('Cancelled or stale','AbortError')
  }
  function options(id){
   if(!edges.has(id)){
    const d=api.view(id),f=api.view(id,'flexible')
    const moves=[...d.plans,...f.plans].map(x=>({...x.moves[0],shift:x.shift}))
    edges.set(id,{moves,gaps:d.gaps,excluded:d.excluded})
   }
   return edges.get(id)
  }
  async function raw(ps,funds,e){
   guard(e);calls++
   const m=await project(copy(ps),copy(funds));guard(e)
   check(num(m?.wab)&&m.verified!==false&&!m.provisional,'Missing projection')
   return copy(m)
  }
  const signature=ps=>JSON.stringify(ps.map(p=>[p.id,p.m,p.split]))
  async function init(e){
   if(baseline)return
   check(!rotation.some(p=>p.missing),'Missing reference input')
   const committed=outside+sum(active.filter(p=>!p.m),p=>p.cost)
   const m=await raw(rotation,{total:original,committed},e)
   check(key(m)===key(sidebar),'Sidebar mismatch')
   const delta=rotation[0].cost?-1:1
   const probe=rotation.map((p,i)=>i?p:{...p,cost:p.cost+delta})
   check(key(m)===key(await raw(probe,{total:original+delta,committed},e)),'Salary-sensitive projection')
   guard(e);baseline=m;cache.set(signature(rotation),m)
  }
  function price(a,s){
   if(a.fixed)return a.planned
   const b=(a.group==='market'?s.marketAnchor:s.anchor)??'planned'
   if(s.prices?.[a.id]!=null){check(cash(s.prices[a.id]),'Invalid override');return s.prices[a.id]}
   const base=a[b]
   check(['planned','expected','low','high'].includes(b)&&cash(base),'Missing price anchor '+a.id)
   const custom=s.prices?.[a.id]
   const rate=s.individual?.[a.id]??s.rates?.[a.group]??0
   check(num(rate)&&rate>=-1,'Invalid stress')
   const result=custom??(base+Math.round(base*rate))
   check(cash(result),'Invalid stressed cost')
   return result
  }
  function prepare(spec={}){
   guard()
   const s=copy({miss:[],reserve:0,allowed:[],limit:0,...spec})
   check(cash(s.reserve)&&s.reserve<=cap&&[0,1,2,3].includes(s.limit),'Invalid reserve or move limit')
   const miss=new Set(s.miss)
   check(miss.size===s.miss.length&&new Set(s.allowed).size===s.allowed.length,'Duplicate permission')
   for(const k of Object.keys(s.rates??{}))check(['market','retention','acquisition'].includes(k),'Unknown stress group')
   for(const id of [...Object.keys(s.individual??{}),...Object.keys(s.prices??{})])check(by.has(id)||board.some(x=>x.id===id),'Unknown override')
   for(const a of assumptions)if(a.recruiting==='unavailable')miss.add(a.id)
   for(const id of miss)check(info.has(id)&&!info.get(id).protectedRole,'Protected or unknown target '+id)
   for(const id of s.allowed)check(by.get(id)?.m&&!miss.has(id)&&!info.get(id).protectedRole&&!info.get(id).fixed,'Invalid corrective permission')
   s.miss=[...miss]
   const changed=active.map(p=>({...p,cost:price(info.get(p.id),s)}))
   const missed=changed.filter(p=>miss.has(p.id)),remaining=changed.filter(p=>!miss.has(p.id))
   const exit=sum(missed,p=>p.exit??0),released=sum(missed,p=>p.cost),openMinutes=sum(missed,p=>p.m)
   const stressed=outside+sum(changed,p=>p.cost),total=stressed-released+exit
   const protectedSpend=outside+sum(assumptions.filter(a=>a.fixed),a=>a.planned)
   const notes=[]
   if(protectedSpend===original)notes.push('No exposed spending')
   if(stressed===original)notes.push('Zero net planned price change')
   if(!assumptions.some(a=>!a.protectedRole))notes.push('No eligible misses')
   if(!miss.size)notes.push('No missed targets selected')
   if(!openMinutes&&total+s.reserve<=cap)notes.push('Cash covers unchanged rotation')
   const before={original,protectedSpend,exposed:original-protectedSpend,stressed,priceChange:stressed-original,
    retention:sum(remaining.filter(p=>p.returner),p=>p.cost),acquisition:sum(remaining.filter(p=>!p.returner),p=>p.cost),
    outside,exit,released,plannedReleased:sum(missed,p=>by.get(p.id).cost),total,left:cap-total,
    shortfall:Math.max(0,total-cap),required:Math.max(0,stressed-cap),reserveGap:Math.max(0,total+s.reserve-cap),
    missed:missed.map(p=>({...p,planned:by.get(p.id).cost})),remaining,openMinutes,notes}
   return {s,before}
  }
  function pools(s,ids){
   return ids.map(id=>options(id).moves.filter(x=>(!x.shift||s.flex&&!ids.includes(x.shift.id))).map(x=>{
    const cost=price(assumption(x.player,true),s)
    return {...x,player:{...x.player,cost}}
   }).sort((a,b)=>a.player.cost-b.player.cost))
  }
  function* paths(lists,i=0,path=[],used=new Set()){
   if(i===lists.length){yield path;return}
   for(const x of lists[i]){
    const ids=[x.player.id,x.shift?.id].filter(Boolean)
    if(ids.some(id=>used.has(id))){yield null;continue}
    yield* paths(lists,i+1,[...path,x],new Set([...used,...ids]))
   }
  }
  function* search(t){
   const {s,before}=t
   const holes=before.missed.filter(p=>p.m).map(p=>p.id)
   const queue=[]
   const single=new Map()
   for(let k=0;k<=Math.min(s.limit,s.allowed.length);k++)for(const extra of subsets(s.allowed,k)){
    const ids=[...holes,...extra]
    const lists=ids.map(id=>{
     if(!single.has(id))single.set(id,pools(s,[id])[0])
     return s.flex?single.get(id).filter(x=>!x.shift||!ids.includes(x.shift.id)):single.get(id)
    })
    if(!k){
     const shared=new Map()
     lists.forEach((l,i)=>l.forEach(x=>{if(!shared.has(x.player.id))shared.set(x.player.id,new Set());shared.get(x.player.id).add(ids[i])}))
     t.shared=[...shared].filter(([,a])=>a.size>1).map(([id,a])=>({id,openings:[...a]}))
    }
    if(ids.some(id=>options(id).gaps.length))t.gaps=true
    queue.push({extra,g:paths(lists)})
   }
   while(queue.length){
    const item=queue.shift(),step=item.g.next()
    if(!step.done){queue.push(item);yield step.value}
   }
  }
  function build(t,path){
   let exit=t.before.exit
   const rows=[]
   for(const p of active){
    const move=path.find(x=>x.out===p.id)
    if(move){
     if(!t.s.miss.includes(p.id))exit+=p.exit??0
     rows.push({...move.player,m:p.m,split:move.split})
    }else if(!t.s.miss.includes(p.id)){
     const shift=path.find(x=>x.shift?.id===p.id)?.shift
     rows.push({...p,cost:price(info.get(p.id),t.s),split:shift?.after??p.split})
    }
   }
   const total=outside+exit+sum(rows,p=>p.cost)
   return {rows,exit,total,left:cap-total,committed:outside+exit+sum(rows.filter(p=>!p.m),p=>p.cost)}
  }
  function get(id){guard();check(cases.has(id),'Unknown scenario');return cases.get(id)}
  function add(spec){
   const {s,before}=prepare(spec),id=key(s)
   if(!cases.has(id)){
    const t={id,s,before,plans:[],seen:new Set(),visits:0,missing:0,funded:0,possible:0,done:false,started:false,shared:[],gaps:false}
    t.iterator=search(t);cases.set(id,t)
   }
   return id
  }
  async function run(id,{visits=1500,scores=300,progress=()=>{}}={}){
   const t=get(id),e=epoch
   check(!t.invalid,'Correct assumptions and start new scenario')
   check(!busy&&cash(visits)&&cash(scores),'Busy or invalid bounds')
   busy=true
   try{
    await init(e);guard(e);t.started=true;t.cancelled=false
    let n=0,count=0
    while(!t.done&&n<visits&&count<scores){
     guard(e)
     let step
     try{step=t.pending??t.iterator.next()}catch(err){t.invalid=err.message;t.error=err.message;break}
     if(step.done){t.done=true;break}
     t.pending=step
     const path=step.value
     if(path){
      const a=build(t,path),ps=a.rows.filter(p=>p.m),k=signature(ps)
      if(!t.seen.has(k)){
       const funded=a.left>=t.s.reserve
       if(funded){
        try{
         let m=cache.get(k)
         if(m)hits++
         else {m=await raw(ps,{total:a.total,committed:a.committed},e);guard(e);cache.set(k,m)}
         t.plans.push({id:t.plans.length,path,total:a.total,left:a.left,exit:a.exit,metrics:m,delta:m.wab-baseline.wab,
          changes:path.length,shifts:path.filter(x=>x.shift).length})
        }catch(err){guard(e);t.missing++;t.error=err.message}
        t.funded++;count++
       }
       t.possible++;t.seen.add(k)
      }
     }
     t.pending=null;t.visits++;n++
     if(n===1||n%32===0){progress({id,visits:t.visits,verified:t.plans.length});await tick();guard(e)}
    }
    return view(id)
   }catch(err){if(err.name==='AbortError')t.cancelled=true;throw err}
   finally{busy=false}
  }
  function summary(t,need){
   const a=t.plans.slice().sort((x,y)=>y.metrics.wab-x.metrics.wab||x.total-y.total)
   const pick=f=>a.filter(x=>num(f(x))).sort((x,y)=>f(y)-f(x))[0]?.id??null
   const choices={wab:a[0]?.id??null,cash:pick(x=>-x.total),offense:pick(x=>x.metrics.adjO),
    defense:pick(x=>num(x.metrics.adjD)?-x.metrics.adjD:null),continuity:pick(x=>-100*x.changes-x.shifts),
    need:need?pick(x=>x.metrics.construction?.find(y=>y.label===need)?.minutes):null}
   const frontier=[]
   let low=Infinity,last
   for(const p of a)if(p.total<low||p.total===low&&last===p.metrics.wab){
    frontier.push(p.id);last=p.metrics.wab;low=p.total
   }
   const complete=t.done&&!t.missing&&!t.gaps
   const status=t.invalid?'missing':t.cancelled?'cancelled':!t.started?'unevaluated':!complete?a.length?'provisional':t.missing||t.gaps?'missing':'limit':
    a.length?'verified':!t.before.openMinutes?'unfunded':'infeasible within permitted pool'
   return {status,complete,choices,frontier,best:a[0]??null,coverage:{visits:t.visits,unique:t.possible,funded:t.funded,
    verified:a.length,missing:t.missing,gaps:t.gaps,exhausted:t.done},error:t.error}
  }
  function view(id,need){
   const t=get(id)
   return copy({id,assumptions:t.s,before:{...t.before,metrics:t.before.openMinutes?null:baseline??null},
    shared:t.shared,plans:t.plans,...summary(t,need)})
  }
  function detail(id,index){
   const t=get(id),p=t.plans[index];check(p,'Unknown plan')
   return copy({scenario:id,snapshot,cap,outside,assumptions:t.s,reference:{rows:active,metrics:baseline,total:original},
    before:{...t.before,metrics:t.before.openMinutes?null:baseline},...p,...build(t,p.path),status:summary(t).status})
  }
  function save(id,index,name){
   const x=detail(id,index)
   check(x.status==='verified'&&x.left>=x.assumptions.reserve&&name?.trim()&&saveCopy,'Need complete funded plan')
   return saveCopy({...x,id:crypto.randomUUID(),name:name.trim()})
  }
  function risk(id){
   const t=get(id),{s}=t
   check(s.miss.length===1,'Choose individual miss')
   const target=s.miss[0],a=info.get(target),r=summary(t),b=r.best
   const constructionDelta=(Array.isArray(b?.metrics.construction)?b.metrics.construction:[]).map(x=>{
    const old=baseline.construction?.find(y=>y.label===x.label)
    return {label:x.label,grade:num(old?.grade)&&num(x.grade)?x.grade-old.grade:null,minutes:num(old?.minutes)&&num(x.minutes)?x.minutes-old.minutes:null}
   })
   const lines=a.m?pools({...s,flex:false},[target])[0]:[]
   const direct=t.plans.filter(x=>x.changes===1&&!x.shifts&&x.path[0].out===target)
   return copy({target:a,compatible:lines.length,affordable:lines.filter(x=>x.player.cost+t.before.total+s.reserve<=cap).length,
    gaps:a.m?options(target).gaps:[],directVerified:direct.length,directWab:stats(direct.map(x=>x.metrics.wab)),...r,
    net:b?b.total-original:null,correction:b?b.total-t.before.total:null,oddsDelta:num(b?.metrics.odds)&&num(baseline?.odds)?b.metrics.odds-baseline.odds:null,
    constructionDelta,originalConstruction:baseline?.construction,afterConstruction:b?.metrics.construction,distribution:stats(t.plans.map(x=>x.metrics.wab))})
  }
  function cell(ids,metric='wab',lower=['rank','adjD','shortfall','required','openMinutes'].includes(metric)){
   const values=[...new Set(ids)].map(id=>{
    const t=get(id),r=summary(t)
    const value=['shortfall','required','openMinutes','reserveGap'].includes(metric)?t.before[metric]:
     metric==='left'?r.best?.left:r.best?.metrics[metric]
    return {id,status:r.status,complete:r.complete,plan:r.best?.id??null,value:num(value)?value:null}
   })
   const valid=values.filter(x=>num(x.value)).sort((a,b)=>(lower?1:-1)*(a.value-b.value))
   return {values,stats:stats(valid.map(x=>x.value)),best:valid.at(0),worst:valid.at(-1),unknown:values.length-valid.length,incomplete:values.filter(x=>!x.complete).length}
  }
  function reserves(ids,amounts){
   return amounts.map(x=>{
    const amount=num(x)?x:Math.round(x.fraction*cap)
    check(cash(amount)&&amount<=cap,'Invalid reserve')
    const cashNow=Math.max(0,cap-original)
    const protectedNow=Math.min(cashNow,amount)
    const results=ids.map(id=>{
     const t=get(id),b=t.before
     const best=t.plans.filter(p=>p.left>=amount).sort((a,b)=>b.metrics.wab-a.metrics.wab)[0]
     return {id,priceChange:b.priceChange,coveredByProtectedCash:b.priceChange<=protectedNow,existingCashGap:Math.max(0,b.priceChange-cashNow),absorbed:Math.min(protectedNow,Math.max(0,b.priceChange)),
      preserveGap:b.required,holdGap:Math.max(0,amount-b.left),funded:b.left>=amount&&!b.openMinutes,
      plan:best?.id??null,metrics:best?.metrics??null,complete:summary(t).complete&&t.s.reserve<=amount}
    })
    return copy({amount,fraction:amount/cap,protectedNow,establishGap:Math.max(0,original+amount-cap),results})
   })
  }
  function report(ids){
   guard()
   const data=cell(ids),ts=data.values.map(x=>get(x.id))
   const exposure=sum(assumptions.filter(x=>!x.fixed),x=>x.planned)
   return copy({snapshot,cap,original,rotation:rotation.length,assumptions,access:accessVersion,model:modelVersion,
    policy:ts.map(t=>t.s),data,baseline:baseline?.wab,worst:data.stats.min,median:data.stats.median,
    largestDecline:data.stats.n?Math.max(0,baseline.wab-data.stats.min):null,
    maxShortfall:stats(ts.map(t=>t.before.shortfall)).max,exposed:exposure,protectedSpend:original-exposure,
    funded:ts.filter(t=>t.funded>0).length,competitive:data.values.filter(x=>num(x.value)&&x.value>=0).length})
  }
  function defaults(selected=[],moderate=.2,severe=.4){
   const rates=v=>({retention:v,acquisition:v,market:v})
   const specs=[{name:'Expected'},{name:'Favorable',rates:rates(-.1)},{name:'Moderate',rates:rates(moderate)},{name:'Severe',rates:rates(severe)}]
   if(selected.length){
    specs.push({name:'Miss one',miss:selected.slice(0,1)})
    if(selected.length>1)specs.push({name:'Miss group',miss:selected})
    specs.push({name:'Combined',rates:rates(moderate),miss:selected})
   }
   return specs.map(add)
  }
  async function batch(ids,options={},onResult=()=>{}){
   const e=epoch
   for(const id of ids){guard(e);await run(id,options);guard(e);onResult(id,copy(summary(get(id))));guard(e)}
  }
  function cancel(){epoch++}
  function market(id){
   guard();check(by.get(id)?.m&&!info.get(id).protectedRole,'No permitted opening')
   const {moves,gaps,excluded}=options(id)
   return copy({direct:moves.filter(x=>!x.shift).map(x=>x.player.id),flexible:moves.filter(x=>x.shift).map(x=>[x.player.id,x.shift.id]),gaps,excluded})
  }
  return {market,add,defaults,batch,run,view,detail,save,cell,reserves,risk,report,cancel,assumptions:copy(assumptions),
   targets:(kind='all')=>assumptions.filter(a=>!a.protectedRole&&a.m&&(kind==='all'||a.recruiting===kind)).map(a=>a.id),
   counts:()=>({calls,hits}),close(){closed=true;cancel();api.close();cache.clear();cases.clear()}}
 }
 function compare(reports){
  check(reports.length>=1&&reports.length<=4,'Use 1–4 rosters')
  const differences=['cap','access','model','policy','rotation','assumptions'].filter(k=>new Set(reports.map(r=>key(r[k]))).size>1)
  return {reports:copy(reports),differences,commonPolicy:reports.every(r=>r.access&&r.model)&&!differences.some(k=>['cap','access','model','policy'].includes(k))}
 }
 return {open,compare,combinations}
})()
if(typeof module!=='undefined')module.exports=KStateRisk
