// V1.5. Bounded search over real, role-preserving exchanges.
const KStateCurrent = (() => {
 const cash=x=>Number.isSafeInteger(x)&&x>=0
 const check=(b,m)=>{if(!b)throw Error(m)}
 const sum=a=>a.reduce((s,p)=>s+p.cost,0)
 const copy=structuredClone
 const key=p=>p.id.split(':')[0]
 const hard=p=>p.lock||p.status==='must'||p.availability==='committed'
 const fixed=p=>hard(p)||p.salaryLocked
 const role=s=>Array.isArray(s)&&s.every(([j,m])=>Number.isInteger(j)&&j>=1&&j<=5&&Number.isInteger(m)&&m>0)
 const mins=s=>s.reduce((n,x)=>n+x[1],0)
 const fits=(p,s)=>s.every(([j])=>p.spots.includes(j))
 function open({active,board,cap,outside=0,project,limit=0,flex=false,maxVisits=20000,maxScores=250,saveCopy}){
  check(cash(cap)&&cash(outside)&&[0,1,2,3].includes(limit)&&typeof project==='function','Check snapshot')
  const base=copy(active), by=new Map(base.map(p=>[p.id,p]))
  check(new Set(base.map(key)).size===base.length,'Duplicate active athlete')
  for(const p of base)check(cash(p.cost)&&cash(p.exit??0)&&role(p.split)&&mins(p.split)===p.m&&p.m<=40,'Invalid active row '+p.id)
  const used=new Set(base.map(key)), excluded=[],pool=[]
  for(const p of copy(board)){
   const reason=typeof p.id!=='string'||!p.id?'missing id':used.has(key(p))?'duplicate':!p.board?'off board':p.eligible!==true?'eligibility':
    p.available===false||!['likely','uncertain'].includes(p.availability)||p.status==='out'?'availability':
    hard(p)||p.exit?'unresolved commitment':!cash(p.cost)||(!p.cost&&!p.manual)?'missing quote':
    ['high','low'].some(k=>p[k]!=null&&(!cash(p[k])||(k==='high'?p[k]<p.cost:p[k]>p.cost)))?'invalid price range':
    !Array.isArray(p.spots)||!p.spots.length||!p.spots.every(j=>Number.isInteger(j)&&j>=1&&j<=5)?'position':!Number.isFinite(p.impact)?'impact':p.missing
   if(reason)excluded.push({id:p.id,reason})
   else {used.add(key(p));pool.push(p)}
  }
  const get=id=>{check(by.has(id),'Unknown roster player');return by.get(id)}
  let closed=false
  const guard=()=>check(!closed,'Cancelled')
  async function score(rows,fees,prior){
   guard()
   const total=outside+fees+sum(rows),minutes=rows.reduce((n,p)=>n+p.m,0)
   const committed=outside+fees+sum(rows.filter(p=>!p.m))
   let metrics=null
   if(prior)metrics=copy(prior.metrics)
   else if(minutes===200&&!rows.some(p=>p.m&&p.missing)){
    const r=await project(copy(rows.filter(p=>p.m)),{total,committed})
    guard()
    if(Number.isFinite(r?.wab))metrics=copy(r)
   }
   return {rows:copy(rows),minutes,total,left:cap-total,committed,fees,metrics}
  }
  let snap
  const baseline=()=>snap??=score(base,0)
  async function run({prices={},moves=[],miss=[],target=[],upgrade=false,stress=null}={}){
   guard()
   const original=copy(await baseline())
   for(const [id,c] of Object.entries(prices)){
    const p=get(id)
    check(cash(c)&&(!fixed(p)||p.cost===c),'Invalid or locked price')
   }
   const price=p=>{
    const cost=prices[p.id]??(stress&&!fixed(p)&&!p.manual?p[stress]??p.cost:p.cost)
    check(cash(cost)&&(!(stress==='high')||cost>=p.cost)&&(!(stress==='low')||cost<=p.cost),'Invalid price range')
    return {...p,cost}
   }
   const before=base.map(price), candidates=pool.filter(p=>!miss.includes(p.id)).map(price)
   for(const id of miss)check(by.has(id)||pool.some(p=>p.id===id),"Unknown departure")
   const gone=new Set(miss.filter(id=>by.has(id)))
   for(const id of gone)check(!hard(get(id))&&!target.includes(id),'Protected departure')
   const initial=await score(before.filter(p=>!gone.has(p.id)),[...gone].reduce((s,id)=>s+(get(id).exit??0),0),gone.size?null:original)
   if(!gone.size)initial.metrics=copy(original.metrics)
   const result={candidateCount:candidates.length,original,initial,prices:copy(prices),gone:[...gone],solutions:[],visits:0,scores:0,excluded:copy(excluded)}
   let rows=before.slice(),changes=[],fees=0
   function swap(out,p,split){
    const old=out?get(out):null
    if(old)check(!hard(old)&&!old.roleLocked&&!target.includes(out)&&rows.some(x=>x.id===out),'Protected or duplicate removal')
    check(p&&!rows.some(x=>x.id===p.id)&&role(split)&&fits(p,split)&&mins(split)>0&&mins(split)<=40,'Invalid acquisition')
    const exit=old?.exit??0
    const add={...p,m:mins(split),split:copy(split)}
    if(old)rows[rows.findIndex(x=>x.id===out)]=add
    else rows.push(add)
    fees+=exit
    changes.push({out,in:p.id,exit,net:(old?.cost??0)-exit-p.cost,split:copy(split)})
   }
   for(const m of moves){
    const p=candidates.find(x=>x.id===m.id)
    check(p&&(!fixed(p)||m.cost==null||m.cost===p.cost)&&cash(m.cost??p.cost),'Unavailable or invalid offer')
    swap(m.out,{...p,cost:m.cost??p.cost},m.split??get(m.out).split)
   }
   check(rows.reduce((s,p)=>s+p.m,0)<=200,'Over 200 minutes')
   const removed=changes.filter(x=>x.out).length
   check(removed<=limit,'Increase replacement limit explicitly')
   for(const id of gone)if(!get(id).m){rows=rows.filter(p=>p.id!==id);fees+=get(id).exit??0}
   const pending=[...gone].filter(id=>get(id).m&&!changes.some(c=>c.out===id))
   const flexible=rows.filter(p=>by.has(p.id)&&!hard(p)&&!p.roleLocked&&!gone.has(p.id)&&!target.includes(p.id)&&!(p.id in prices)&&p.m>0)
   let stopped=false
   // One retained player may cover the opening from a verified secondary position.
   function* roles(o,p){
    if(fits(p,o.split)){yield {split:o.split};return}
    if(!flex||o.split.length!==1)return
    const [vacancy,m]=o.split[0]
    for(const q of rows){
     if(q===o||!by.has(q.id)||q.split.length!==1||q.m<m||hard(q)||q.roleLocked||
        !q.spots?.includes(vacancy)||target.includes(q.id)||q.id in prices||
        gone.has(q.id)||changes.some(c=>c.shift?.id===q.id))continue
     const from=q.split[0][0]
     if(!p.spots.includes(from))continue
     const after=[[vacancy,m]]
     if(q.m>m)after.push([from,q.m-m])
     yield {split:[[from,m]],shift:{id:q.id,before:q.split,after}}
    }
   }
   async function search(left,start,forced){
    if(stopped)return
    if(++result.visits>maxVisits){stopped=true;return}
    if(result.visits%128===0){await new Promise(r=>setTimeout(r,0));guard()}
    if(!left){
     if(sum(rows)+fees+outside>cap)return
     if(result.scores>=maxScores){stopped=true;return}
     result.scores++
     const plan=changes.length?await score(rows,fees):copy(initial)
     if(upgrade&&!(plan.metrics&&original.metrics&&plan.metrics.wab>original.metrics.wab))return
     plan.changes=copy(changes)
     plan.shifted=changes.filter(c=>c.shift).length
     plan.preferredLost=changes.filter(c=>by.get(c.out)?.preferred).length
     result.solutions.push(plan)
     return
    }
    for(let i=start;i<(forced.length?start+1:flexible.length);i++){
     const o=forced.length?get(forced[0]):flexible[i]
     if(!o.m||changes.some(c=>c.shift?.id===o.id))continue
     for(const p of candidates){
      if(stopped)return
      if(rows.some(r=>r.id===p.id))continue
      if(!forced.length&&!upgrade&&p.cost+(o.exit??0)>=o.cost)continue
      for(const {split,shift} of roles(o,p)){
      const prior=rows.slice(),priorFees=fees
      swap(o.id,p,split)
      if(shift){
       rows=rows.map(q=>q.id===shift.id?{...q,split:shift.after}:q)
       changes.at(-1).shift=shift
      }
      await search(left-1,forced.length?start:i+1,forced.slice(1))
      rows=prior;fees=priorFees;changes.pop();if(stopped)return
      }
     }
    }
   }
   for(let n=pending.length+(upgrade?1:0);n<=limit-removed&&!stopped&&!result.solutions.length;n++)await search(n,0,pending)
   const rank=x=>x.metrics?.wab??-Infinity
   result.solutions.sort((a,b)=>a.preferredLost-b.preferredLost||a.shifted-b.shifted||rank(b)-rank(a)||b.left-a.left)
   result.solutions.length=Math.min(3,result.solutions.length)
   result.best=result.solutions[0]??null
   result.status=stopped?'truncated':!result.best?'infeasible':!result.best.metrics?'incomplete':'ok'
   guard()
   return result
  }
  async function salary(id,grid){
   const p=get(id),steps=[]
   check(grid.length<=32,'Too many salary points')
   for(const salary of [...new Set([p.cost,...grid])].sort((a,b)=>a-b)){
    const r=await run({prices:{[id]:salary}})
    steps.push({...r,salary,optional:salary<p.cost&&r.initial.left>=0&&limit?await run({prices:{[id]:salary},upgrade:true}):null})
   }
   const ok=steps.filter(s=>s.status==='ok'&&s.best.metrics.wab>=0)
   return {steps,highestTested:ok.at(-1)?.salary??null}
  }
  async function marginal(id,grid){
   const without=await run({miss:[id]}),series=await salary(id,grid)
   const valid=without.status==='ok'&&series.steps.every(s=>['ok','infeasible'].includes(s.status))
   const adjusted=valid?series.steps.filter(s=>s.status==='ok'&&s.best.metrics.wab>=Math.max(0,without.best.metrics.wab)).at(-1)?.salary??null:null
   return {...series,without,adjusted,room:adjusted===null?null:adjusted-get(id).cost}
  }
  async function packages(list){
   check(list.length<=4,'Four packages maximum')
   const results=[]
   for(const {name,...args} of list)results.push({name,...await run(args)})
   return results
  }
  async function uncertainty(miss=base.filter(p=>!hard(p)&&p.availability==='uncertain').map(p=>p.id)){
   const results=[]
   for(const args of [{},{stress:'low'},{stress:'high'},{miss},{miss,stress:'high'}])results.push({...args,...await run(args)})
   return results
  }
  // Evaluate explicit follow-on plans without invoking the rebuild search.
  async function opportunity(id,offer,plans,{reserve=0,entry=null,onProgress}={}){
   guard()
   const boardBy=new Map(pool.map(p=>[p.id,p]))
   const subject=entry?boardBy.get(id):get(id)
   check(subject&&!fixed(subject)&&cash(offer)&&cash(reserve),'Check offer, lock or reserve')
   const planned=subject.cost,delta=offer-planned
   const activeLeft=cap-outside-sum(base)
   const evaluate=async({name,moves=[],prices={}})=>{
    let rows=copy(base),fees=0
    const changed=new Set([id]),transactions=[]
    for(const [k,c] of Object.entries(prices)){
     const p=get(k)
     check(k!==id&&!fixed(p)&&cash(c),'Conflicting retention price')
     rows.find(x=>x.id===k).cost=c
     changed.add(k)
    }
    const list=entry?[{...entry,id,cost:planned},...moves]:moves
    check(list.filter(m=>m.out).length<=limit,'Replacement limit exceeded')
    for(const m of list){
     const p=boardBy.get(m.id),o=m.out?get(m.out):null
     check(p&&!rows.some(x=>x.id===p.id),'Duplicate or unscreened acquisition')
     check(!o||(!hard(o)&&!changed.has(o.id)&&!o.roleLocked),'Protected or duplicate departure')
     const split=o?o.split:m.split
     check(role(split)&&mins(split)>0&&mins(split)<=40&&fits(p,split),'No compatible role')
     const cost=m.cost===undefined?p.cost:m.cost
     check(cash(cost)&&(!fixed(p)||cost===p.cost),'Invalid or locked quote')
     const added={...p,split:copy(split),m:mins(split),cost}
     if(o){rows[rows.findIndex(x=>x.id===o.id)]=added;changed.add(o.id)}
     else rows.push(added)
     const exit=o?.exit??0
     fees+=exit
     transactions.push({id:p.id,out:o?.id,cost,exit,netCost:cost+exit-(o?.cost??0),availability:p.availability})
    }
    const minutes=rows.reduce((s,p)=>s+p.m,0)
    check(minutes<=200,'No open minutes')
    const left=cap-outside-fees-sum(rows)
    const before=left-reserve,after=before-delta
    const status=before>=0?(after>=0?'kept':'lost'):(after>=0?'opened':'already short')
    const ceiling=planned+before
    if(delta<0)rows.find(p=>p.id===id).cost=offer
    let metrics=null,projectionError=null
    if(Math.max(before,after)>=0){
     try{metrics=(await score(rows,fees)).metrics}
     catch(e){guard();projectionError='Projection unavailable'}
    }
    return {name,status,minutes,transactions,fees,prices:copy(prices),before,after,
     beforeCash:left,afterCash:left-delta,needed:Math.max(0,-after),
     maxOffer:ceiling>=0?ceiling:null,projectionError,metrics,projectionAvailable:!!metrics}
   }
   const snapshot=copy(plans)
   entry=copy(entry)
   const main=await evaluate({name:'Offer alone'}),options=[]
   for(const plan of snapshot){
    if(options.length%32===0){
     onProgress?.(options.length,snapshot.length)
     await new Promise(r=>setTimeout(r,0))
    }
    guard()
    try{options.push(await evaluate(plan))}
    catch(e){guard();options.push({name:plan.name,status:'unverified',reason:e.message})}
   }
   guard()
   onProgress?.(snapshot.length,snapshot.length)
   guard()
   return {id,planned,offer,delta,reserve,activeLeft,main,options}
  }
  async function scan(id,offer,{entry=null,reserve=0,prices={},moves=[],openings=[],replaceable=null,onProgress}={}){
   guard()
   const fixedPlan=copy({prices,moves})
   const reserved=new Set([id,entry?.out,...Object.keys(prices),...moves.flatMap(m=>[m.out,m.id])])
   const slots=openings.map(split=>{check(role(split)&&mins(split)>0&&mins(split)<=40,'Invalid vacancy');return {split:copy(split)}})
   if(limit>moves.filter(m=>m.out).length+Number(!!entry?.out)){
    for(const p of base)if(!reserved.has(p.id)&&!hard(p)&&!p.roleLocked&&p.m&&
      (replaceable?replaceable.includes(p.id):!p.preferred))slots.push({out:p.id})
   }
   const plans=[{...fixedPlan,name:'Protected plan'}],index=[]
   for(const p of pool){
    if(reserved.has(p.id))continue
    for(const slot of slots){
     if(!fits(p,slot.split??get(slot.out).split))continue
     index.push(p.id)
     plans.push({name:p.id,prices,moves:[...moves,{...slot,id:p.id}]})
    }
   }
   const r=await opportunity(id,offer,plans,{entry,reserve,onProgress})
   const [reference,...trials]=r.options
   check(reference.status!=='unverified',reference.reason)
   const groups=new Map(),invalid=[]
   trials.forEach((t,i)=>{
    if(t.status==='unverified'){invalid.push({id:index[i],reason:t.reason});return}
    if(!groups.has(index[i]))groups.set(index[i],[])
    groups.get(index[i]).push(t)
   })
   const best=(list,side)=>list.filter(t=>t[side]>=0&&t.metrics).sort((a,b)=>b.metrics.wab-a.metrics.wab||b[side]-a[side])[0]??null
   const results=[]
   for(const [candidate,paths] of groups){
    const before=paths.some(t=>t.before>=0),after=paths.some(t=>t.after>=0)
    const status=before?(after?'kept':'lost'):(after?'opened':'already short')
    results.push({id:candidate,status,needed:Math.min(...paths.map(t=>t.needed)),bestBefore:best(paths,'before'),bestAfter:best(paths,'after'),paths})
   }
   const valid=[reference,...trials.filter(t=>t.status!=='unverified')]
   const summarize=side=>{
    const top=best(valid,side),unknown=valid.some(t=>t[side]>=0&&!t.metrics)
    return {top,unknown,zeroWab:top?.metrics.wab>=0?true:unknown||!top?null:false}
   }
   const before=summarize('before'),after=summarize('after')
   const delta={}
   if(!before.unknown&&!after.unknown)for(const k of ['wab','wins','rank','adjem','ncaaOdds']){
    const a=before.top?.metrics[k],b=after.top?.metrics[k]
    if(Number.isFinite(a)&&Number.isFinite(b))delta[k]=b-a
   }
   const needs=(reference.metrics?.construction??[]).filter(x=>x.minutes<40).map(({label,minutes})=>{
    const options=side=>results.filter(q=>q.paths.some(t=>t[side]>=0&&
     t.metrics?.construction?.some(c=>c.label===label&&c.minutes>minutes))).map(q=>q.id)
    return {label,minutes,before:options('before'),after:options('after')}
   })
   return {reference,before,after,delta,needs,results,invalid,excluded:copy(excluded),slots:slots.length,deltaCost:r.delta}
  }
  function fullInputs(){
   guard()
   const rotation=base.filter(p=>p.m)
   for(const p of rotation)check(p.eligible===true&&Number.isFinite(p.impact)&&p.spots?.length&&!p.missing,'Check active optimizer data '+p.id)
   const rows=[...rotation,...pool].map(p=>fixed(p)?{...p,manual:true}:p)
   return copy({rows,outside:outside+sum(base.filter(p=>!p.m)),cap})
  }
  return {scan,opportunity,fullInputs,screened:()=>copy(pool),run,salary,marginal,packages,uncertainty,excluded:copy(excluded),close(){closed=true},
   async save(plan,name){guard();check(plan?.metrics&&plan.left>=0&&name,'Invalid plan');return saveCopy(copy({...plan,cap,outside}),name)}}
 }
 return {open}
})()
if(typeof module!=='undefined')module.exports=KStateCurrent
