// Roster Decisions 1.4. Site supplies real projections and authorized candidate data.
const KStatePlanning=(()=>{
 const check=(v,msg)=>{if(!v)throw Error(msg)}
 const cash=v=>Number.isSafeInteger(v)&&v>=0
 const sum=(a,f)=>a.reduce((s,p)=>s+f(p),0)
 const max=a=>a.length?Math.max(...a):null
 const add=(a,b)=>a.filter(x=>!b.some(y=>y.id===x.id))
 function thresholds(without,steps,planned){
  const ok=r=>r.metrics&&Number.isFinite(r.metrics.wab)
  const incomplete=steps.some(r=>!ok(r)&&(r.error!=='infeasible'||r.warning)||r.warning)
  const prices=f=>max(steps.filter(r=>ok(r)&&f(r.metrics.wab)).map(r=>r.salary))
  const sustainable=incomplete?null:prices(x=>x>=0)
  const valid=ok(without)&&!without.warning&&!incomplete
  const replacement=valid?prices(x=>x>=without.metrics.wab):null
  const adjusted=valid?prices(x=>x>=0&&x>=without.metrics.wab):null
  const best=steps.find(r=>r.salary===adjusted)
  return {sustainable,replacement,adjusted,room:adjusted!==null&&cash(planned)?adjusted-planned:null,
   atTop:adjusted!==null&&adjusted===max(steps.map(r=>r.salary)),
   status:incomplete?'incomplete':!valid?'no comparison':best?'tested':'no qualifying point'}
 }
 function search(rows,q={}){
  const {positions=[],primaryOnly=false,archetype,skills={},minImpact,minFit,maxCost,minYears,colors=[],categories=[]}=q
  const found=new Map()
  const match=(n,t)=>t==null||Number.isFinite(n)&&n>=t
  for(const p of rows){
   if(p.eligible!==true||p.available===false||p.status==='out'||p.returner||p.lock)continue
   if(positions.length&&!positions.some(j=>primaryOnly?p.primary===j:p.spots?.includes(j)))continue
   if(archetype&&p.archetype!==archetype)continue
   if(!match(p.impact,minImpact)||!match(p.fit??p.skills?.fit,minFit)||!match(p.years,minYears))continue
   if(maxCost!=null&&(!cash(p.cost)||p.cost>maxCost))continue
   if(colors.length&&!colors.includes(p.color)||categories.length&&!categories.includes(p.category))continue
   if(!Object.entries(skills).every(([k,v])=>match(p.skills?.[k],v)))continue
   const key=p.id.split(':')[0]
   if(!found.has(key))found.set(key,p)
  }
  return [...found.values()].sort((a,b)=>(b.impact??-Infinity)-(a.impact??-Infinity))
 }
 function market(national,board,q={},budget,high){
  function stats(players){
   const prices=players.map(p=>p.cost).filter(cash).sort((a,b)=>a-b),n=prices.length
   const rated=players.filter(p=>Number.isFinite(p.impact))
   return {count:players.length,ids:players.map(p=>p.id),priced:n,
    median:n?(prices[Math.floor(n/2)]+prices[Math.floor((n-1)/2)])/2:null,
    high:Number.isFinite(high)?rated.filter(p=>p.impact>=high).length:null,
    affordable:cash(budget)?players.filter(p=>cash(p.cost)&&p.cost<=budget).map(p=>p.id):null,
    drop:rated.length>=3?rated[0].impact-rated[2].impact:null}
  }
  function group(label,filter){
   return {label,national:stats(search(national,{...filter,colors:[],categories:[]})),board:stats(search(board,filter))}
  }
  const roles=[...new Set([...national,...board].map(p=>p.archetype).filter(Boolean))].sort()
  return {matches:group('Search',q),positions:[1,2,3,4,5].map(j=>group(String(j),{...q,positions:[j]})),
   roles:roles.map(role=>group(role,{...q,archetype:role}))}
 }
 function open(config){
  const rows=structuredClone(config.rows),by=new Map(rows.map(p=>[p.id,p]))
  for(const p of rows){
   check(p.eligible===true||p.status==='out'||p.available===false,'Confirm eligibility or exclude '+p.id)
   if(p.availability==='unavailable')p.available=false
   if(p.availability==='likely')p.uncertain=false
   if(p.availability==='committed')p.status='must'
   if(p.availability==='uncertain')p.uncertain=true
   if(p.available===false||p.status==='out')continue
   check(cash(p.cost)&&cash(p.low??p.cost)&&cash(p.high??p.cost)&&(p.low??p.cost)<=p.cost&&p.cost<=(p.high??p.cost),'Check prices for '+p.id)
  }
  const s=RosterDecisions.session({...config,rows})
  const free=p=>!p.lock&&(p.status??'open')==='open'&&p.available!==false&&p.eligible===true
  function offer(p){
   const offers={},states={},roles={}
   for(const x of p.entries){
    check(by.has(x.id)&&!Object.hasOwn(states,x.id),'Unknown or duplicate offer')
    states[x.id]=x.state??'must'
    if(states[x.id]==='out')continue
    if(x.cost!=null){check(cash(x.cost),'Invalid offer');offers[x.id]=x.cost}
    if(x.split)roles[x.id]=x.split
   }
   return {name:p.name,offers,states,roles}
  }
  async function packages(list){
   check(list.length>=2&&list.length<=4,'Compare 2–4 packages')
   return s.batch(list.map(offer))
  }
  async function salary(id,{start,end,step,target,split}){
   check([start,end,step,target].every(cash)&&end>=start&&step>0&&Math.ceil((end-start)/step)<=29,'Use up to 30 salary points')
   const p=by.get(id)
   check(p&&p.status!=='out'&&p.available!==false,'Select an available player')
   const role=split??p.split??p.assignedSplit??(p.lock&&p.spots.length===1?[[p.spots[0],p.lock]]:null)
   check(role,'Assign the role for the comparison')
   const q=config.model.quote(id,role,p.cost)
   const grid=[start]
   while(grid.at(-1)<end)grid.push(Math.min(end,grid.at(-1)+step))
   const r=await s.range(id,[...new Set([...grid,p.cost])].filter(x=>x!==target&&x!==q?.value),target,q?.value,role)
   return {...r,current:p.cost,market:q?.market,role}
  }
  async function marginal(id,settings){
   const p=by.get(id)
   check(p&&free(p),'Explicitly unlock the selected decision to compare replacement')
   const without=await s.plan({name:'Without',states:{[id]:'out'}})
   const range=await salary(id,settings)
   const actual=range.steps.find(r=>r.salary===p.cost)
   const comparable=actual?.picks&&without.picks
   const gap=k=>comparable&&[actual.metrics[k],without.metrics[k]].every(Number.isFinite)?actual.metrics[k]-without.metrics[k]:null
   return {range,without,actual,...thresholds(without,range.steps,p.cost),delta:{wab:gap('wab'),adjem:gap('adjem'),wins:gap('wins'),ncaaOdds:gap('ncaaOdds'),rank:gap('rank')===null?null:-gap('rank')},
    alternatives:comparable?add(without.picks,actual.picks):[]}
  }
  async function uncertainty(){
   const miss=rows.filter(p=>free(p)&&p.uncertain).map(p=>p.id)
   const plans=await s.batch([{name:'Expected'},{name:'Favorable',price:'low'},{name:'Expensive',price:'high'},{name:'Miss uncertain',miss},{name:'Combined',miss,price:'high'}])
   const expected=plans[0]
   if(!expected.picks)return {plans,reserve:null}
   const premium=sum(expected.picks,p=>p.manual||p.lock?0:(p.high??p.cost)-p.cost)
   return {plans,premium,reserve:Math.max(0,premium-expected.left)}
  }
  async function risks(){
   const base=await s.plan()
   if(!base.picks)return {base,risks:[]}
   const risks=[]
   for(const p of base.picks.filter(x=>free(by.get(x.id)))){
    const alt=await s.plan({name:p.id,miss:[p.id]})
    const odds=[base.metrics.ncaaOdds,alt.metrics?.ncaaOdds]
    risks.push({id:p.id,alt,lost:alt.picks?base.metrics.wab-alt.metrics.wab:null,
     oddsLost:odds.every(Number.isFinite)?odds[0]-odds[1]:null,alternatives:alt.picks?add(alt.picks,base.picks):[]})
   }
   return {base,risks:risks.sort((a,b)=>(b.lost??Infinity)-(a.lost??Infinity))}
  }
  function depth(q,budget,high){
   return market(config.national,rows.filter(p=>p.board===true),q,budget,high)
  }
  // Direct replacements hold all other contracts and minutes fixed. Run on demand.
  async function replacements(id,reference){
   const person=by.get(id)
   check(person&&free(person)&&reference?.picks,'Use a complete reference roster and open player')
   const slot=reference.picks.find(x=>x.id===id)
   check(slot,'Missing role')
   const matches=[]
   for(const candidate of rows){
    if(!free(candidate)||!candidate.board||candidate.returner||reference.picks.some(x=>x.id===candidate.id))continue
    if(!slot.split.every(([j])=>candidate.spots.includes(j))||slot.m>(candidate.max??32)||slot.m<8)continue
    const committed=reference.committed+(person.exit??0)-(candidate.exit??0)
    const total=reference.total-reference.committed+committed-slot.cost+candidate.cost
    if(total>config.cap)continue
    const picks=reference.picks.map(x=>x.id===id?{...candidate,m:slot.m,split:slot.split}:x)
    const floors={...config.opts?.floors,years:config.opts?.carry??0}
    if(Object.entries(floors).some(([k,n])=>sum(picks,p=>(k==='years'?p.years>=2:p.skills?.[k]>=(k==='Shooting'?65:60))?p.m:0)<n))continue
    matches.push({id:candidate.id,total,committed,picks,impact:candidate.impact,cost:candidate.cost})
   }
   const top=matches.sort((a,b)=>b.impact-a.impact||a.total-b.total).slice(0,3)
   for(const r of top)r.metrics=await config.project(structuredClone(r.picks),{total:r.total,committed:r.committed})
   return top
  }
  async function overview(requests,progress=()=>{}){
   const list=[]
   for(const {id,settings} of requests){
    const p=by.get(id)
    check(p,'Unknown player')
    const r=free(p)?await marginal(id,settings):null
    const quote=config.model.quote(id,settings?.split??p.split??p.assignedSplit??null)
    const record={id,current:p.cost,market:r?.range.market??quote?.market,value:r?.range.value??quote?.value,
     adjusted:r?.adjusted,room:r?.room,status:r?.status??'fixed or excluded',details:r}
    list.push(record);progress(record)
   }
   return list
  }
  function needs(current,options){
   // Host supplies valid one-for-one trials and its actual construction scores.
   return current.map(({label,minutes,grade})=>{
    const ids=new Set(),affordable=new Set()
    for(const x of options){
     const p=by.get(x.id)
     if(!p?.board||!free(p)||p.returner)continue
     const v=x.construction?.find(a=>a.label===label)
     if(v&&v.minutes>minutes){
      ids.add(p.id)
      if(cash(x.total)&&x.total<=config.cap)affordable.add(p.id)
     }
    }
    return {label,minutes,grade,short:40-minutes,options:[...ids],affordable:[...affordable]}
   }).sort((a,b)=>Number(!a.short)-Number(!b.short)||a.affordable.length-b.affordable.length||b.short-a.short)
  }
  return {...s,packages,uncertainty,risks,marginal,salary,depth,replacements,overview,needs}
 }
 return {open,market,thresholds,search}
})()
