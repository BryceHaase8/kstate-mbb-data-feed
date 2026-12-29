const Retention31=(()=>{
 const copy=structuredClone,ok=(x,m='Invalid retention input')=>{if(!x)throw Error(m)}
 const cash=x=>Number.isSafeInteger(x)&&x>=0, sum=(a,f)=>a.reduce((s,x)=>s+f(x),0)
 const unique=a=>new Set(a).size===a.length
 const key=a=>JSON.stringify([...a].sort())
 function quant(a,p){
  if(!a.length)return null
  const b=[...a].sort((a,b)=>a-b),i=p*(b.length-1),j=Math.floor(i)
  return b[j]+(i-j)*(b[Math.ceil(i)]-b[j])
 }
 function stats(a){
  const q=p=>quant(a,p)
  return {min:q(0),q1:a.length>=8?q(.25):null,median:q(.5),q3:a.length>=8?q(.75):null,max:q(1),thin:a.length<8}
 }
 function hash(x){
  let h=2166136261
  for(const z of x)h=Math.imul(h^z.charCodeAt(0),16777619)
  h=Math.imul(h^(h>>>16),0x7feb352d)
  return (h^(h>>>15))>>>0
 }
 const frozen=p=>p.agreed||p.financial==='agreed'||p.salaryLocked
 const locked=p=>frozen(p)||p.protected||p.verifiedCommitment||p.lock||p.roleLocked||p.availability==="committed"||p.recruiting==='committed'||p.status==='must'
 const compatible=(p,s)=>p.max>=s.m&&s.split.every(([j])=>p.spots.includes(j))
 function assign(players,slots){
  const a=players.map(p=>({p,options:slots.map((s,i)=>i).filter(i=>compatible(p,slots[i])&&(!p.fixedSlot||p.fixedSlot===slots[i].id)).sort((i,j)=>{
   const cost=s=>[+(p.home!==s.id),Math.abs(s.m-p.target)]
   const x=cost(slots[i]),y=cost(slots[j])
   return x[0]-y[0]||x[1]-y[1]||i-j
  })})).sort((x,y)=>x.options.length-y.options.length||x.p.id.localeCompare(y.p.id))
  const used=new Map()
  function visit(i){
   if(i===a.length)return true
   for(const j of a[i].options)if(!used.has(j)){
    used.set(j,a[i].p)
    if(visit(i+1))return true
    used.delete(j)
   }
   return false
  }
  return visit(0)?used:null
 }
 function choose(rows){
  const valid=rows.filter(x=>!x.pending&&!x.thin)
  const axes=x=>[x.funded,x.zero,x.q1,x.median,x.flex]
  const frontier=valid.filter(x=>!valid.some(y=>axes(x).every((z,i)=>z<=axes(y)[i])&&axes(x).some((z,i)=>z<axes(y)[i])))
  frontier.sort((a,b)=>b.funded-a.funded||b.zero-a.zero||b.q1-a.q1||b.median-a.median||b.flex-a.flex||a.id.localeCompare(b.id))
  return {leader:frontier[0]?.id??null,alternatives:frontier.slice(1).map(x=>x.id)}
 }
 function open(c){
  const {fixed,slots,returners,board,cap,outside=0,reserve=0,seed='31',cuts=[0,0.03,0.12,0.30],premium=10,raise=0}=copy(Object.fromEntries(['fixed','slots','returners','board','cap','outside','reserve','seed','cuts','premium','raise'].filter(k=>k in c).map(k=>[k,c[k]])))
  const {snapshot,isCurrent,project,accept=()=>true}=c
  const ids=fixed.concat(returners,board).map(p=>p.id)
  ok(snapshot&&ids.every(i=>typeof i==='string'&&i)&&unique(ids.map(i=>i.split(':')[0]))&&unique(slots.map(s=>s.id)))
  ok([cap,outside,reserve,premium,raise].every(cash)&&slots.length<=10&&fixed.concat(returners,board).every(p=>cash(p.cost)&&cash(p.exit??0)&&(!p.missing)))
  ok(fixed.concat(slots).every(s=>cash(s.m)&&s.m<=40&&s.split.every(([j,m])=>[1,2,3,4,5].includes(j)&&cash(m))&&sum(s.split,x=>x[1])===s.m)&&slots.every(s=>s.id&&s.m>0)&&sum(fixed.concat(slots),s=>s.m)===200)
  ok(typeof snapshot==='string'&&slots.every(s=>typeof s.id==='string')&&board.every(p=>!p.eligible||Array.isArray(p.spots)))
  ok(fixed.filter(p=>p.m).every(p=>Number.isFinite(p.impact)))
  const eligible=returners.filter(p=>p.eligible===true&&p.status!=='out')
  ok(returners.every(p=>!locked(p)||eligible.includes(p))&&eligible.every(p=>Number.isFinite(p.impact)&&Number.isFinite(p.target)&&(!p.roleLocked&&!p.lock||p.fixedSlot)))
  const must=eligible.filter(locked),optional=eligible.filter(p=>!locked(p))
  ok(must.length<=slots.length)
  const pool=board.filter(p=>p.eligible===true&&p.board===true&&['likely','uncertain'].includes(p.availability)&&Number.isFinite(p.impact))
   .sort((a,b)=>b.impact-a.impact||a.id.localeCompare(b.id))
  const roles=slots.map(s=>pool.filter(p=>compatible(p,s)))
  const markets=Array.from({length:32},(_,i)=>{
   const block=i%4,phase=i<16?'select':'check',wave=Math.floor(i/4)
   const denied=new Set(),tight=1+hash(seed+"pos"+Math.floor(wave/2))%5
   for(const list of roles){
    ok(cuts.length===4&&cuts.every(v=>Number.isFinite(v)&&v>=0&&v<=1))
    const n=Math.ceil(list.length*cuts[block])
    for(const p of list.slice(0,n))denied.add(p.id)
   }
   const cost=p=>p.cost+(frozen(p)?0:Math.round(p.cost*(wave%2?premium:0)/100))
   const lists=roles.map((list,j)=>list.filter((p,k)=>{
    const salt=hash(JSON.stringify([seed,phase,Math.floor(wave/2),block,p.id]))
    return !denied.has(p.id)&&!(block>=2&&slots[j].split.some(([pos])=>pos===tight)&&k<Math.ceil(list.length*Math.min(1,cuts[block]+.15)))&&salt%4>=block
   }).map(p=>({p,cost:cost(p)})))
   return {i,phase,block,tight,price:wave%2,lists}
  })
  const cores=[]
  function enumerate(a,start){
   const kept=must.concat(a),names=kept.map(p=>p.id),id=key(names)
   const exit=sum(returners.filter(p=>!kept.includes(p)),p=>p.exit||0)
   const spend=sum(kept,p=>p.cost),budget=cap-outside-reserve-exit-sum(fixed,p=>p.cost)-spend
   cores.push({id,n:names.length,names,exit,spend,budget,assignment:assign(kept,slots),cases:[]})
   if(kept.length<slots.length)for(let i=start;i<optional.length;i++)enumerate([...a,optional[i]],i+1)
  }
  enumerate([],0)
  const map=new Map(cores.map(x=>[x.id,x])),cache=new Map()
  let gen=0,busy=false,calls=0,hits=0,screened=0
  function guard(g=gen){if(g!==gen||!isCurrent(snapshot))throw new DOMException('Stale or cancelled','AbortError')}
  function build(x,m){
   const a=x.assignment
   if(!a)return {reason:'role'}
   let left=x.budget
   const base=fixed.map(p=>{
    const extra=m.price&&p.exposed&&!frozen(p)?Math.round(p.cost*premium/100):0
    left-=extra
    return {...p,cost:p.cost+extra}
   })
   const assigned=[],used=new Set()
   for(const [i,p] of a){
    const extra=m.price&&!frozen(p)?Math.round(p.cost*raise/100):0
    left-=extra;assigned[i]={p,cost:p.cost+extra}
   }
   if(left<0)return {reason:'budget',short:-left}
   const open=slots.map((_,j)=>j).filter(j=>!a.has(j))
   for(const j of open){
    const q=m.lists[j].find(o=>!used.has(o.p.id)&&o.cost<=left/(open.length-used.size))
    if(!q)return {reason:'opening',slot:slots[j].id}
    assigned[j]=q;used.add(q.p.id);left-=q.cost
   }
   const rows=base.concat(slots.map(({m,split},j)=>({...assigned[j].p,m,split,cost:assigned[j].cost})))
   const total=cap-reserve-left
   ok(total===sum(rows,p=>p.cost)+outside+x.exit&&unique(rows.map(p=>p.id)))
   if(accept(copy(rows))!==true)return {reason:'host'}
   return {rows,left,total,impact:sum(rows.filter(p=>p.m),p=>p.impact*p.m/40),sig:JSON.stringify(assigned.map(o=>o.p.id))}
  }
  const pause=()=>new Promise(r=>setTimeout(r,0))
  function summarize(x,phase){
   const a=markets.filter(m=>m.phase===phase).map(m=>x.cases[m.i]),funded=a.filter(r=>r?.sig),w=funded.map(r=>cache.get(r.sig)?.wab).filter(Number.isFinite)
   return {id:x.id,n:x.n,names:[...x.names],spend:x.spend,budget:x.budget,total:a.length,screened:a.filter(Boolean).length,funded:funded.length,incomplete:a.filter(r=>r?.reason).length,verified:w.length,pending:a.length-a.filter(r=>r?.reason).length-w.length,zero:w.filter(v=>v>=0).length,flex:quant(funded.map(r=>r.left),.5),...stats(w)}
  }
  const summary=(phase='select')=>{guard();return cores.map(x=>summarize(x,phase))}
  function order(){
   const a=summary(),queues=[]
   const priority=new Map(cores.map(x=>{
    const v=x.cases.slice(0,16).map(r=>r.impact).filter(Number.isFinite)
    return [x.id,[quant(v,.25),quant(v,.5)]]
   }))
   for(const n of new Set(a.map(x=>x.n))){
    const b=a.filter(x=>x.n===n&&x.funded>=8).sort((x,y)=>y.funded-x.funded||y.flex-x.flex||hash(seed+x.id)-hash(seed+y.id))
    const d=[]
    while(b.length){
     const top=b.filter(x=>x.funded===b[0].funded)
     const col=d.length%2
     top.sort((x,y)=>priority.get(y.id)[col]-priority.get(x.id)[col]||priority.get(y.id)[1-col]-priority.get(x.id)[1-col]||y.flex-x.flex)
     d.push(b.splice(b.indexOf(top[0]),1)[0].id)
    }
    queues.push(d)
   }
   return Array.from({length:Math.max(...queues.map(q=>q.length))},(_,i)=>queues.flatMap(q=>q.slice(i,i+1))).flat()
  }
  function shortlist(width){
   const seen=new Map()
   return order().filter(id=>{const n=map.get(id).n;seen.set(n,(seen.get(n)||0)+1);return seen.get(n)<=width})
  }
  function panel(){
   const a=optional.map(p=>p.id).sort((a,b)=>hash(seed+a)-hash(seed+b))
   const base=must.map(p=>p.id)
   const ids=a.flatMap((id,j)=>[key([...base,id]),key([...base,id,a[(j+1)%a.length]])])
   return [...new Set(ids)].filter(i=>map.has(i))
  }
  function leaders(width=2){
   guard()
   const list=shortlist(width)
   return [...new Set(cores.map(x=>x.n))].map(n=>{
    const group=cores.filter(x=>x.n===n),rows=group.filter(x=>list.includes(x.id)).map(x=>summarize(x,'select'))
    const ready=screened===cores.length&&!rows.some(x=>x.pending)
    const decision=ready?choose(rows):{leader:null,alternatives:[]}
    const check=rows.map(x=>summarize(map.get(x.id),'check'))
    return {n,eligible:group.length,reviewed:rows.length,ready,...decision,rows,check,stable:!decision.leader||check.some(x=>x.pending)?null:choose(check).leader===decision.leader}
   })
  }
  async function run({width=2,ids:requested,phase,limit=12,progress=()=>{}}={}){
   guard();ok((!phase||['select','check'].includes(phase))&&!busy&&cash(limit)&&cash(width)&&width>0);busy=true
   const g=gen,start=calls;let lastYield=performance.now()
   try{
    while(screened<cores.length){
     const x=cores[screened]
     x.cases=markets.map(m=>{const {rows,...r}=build(x,m);return r})
     screened++
     if(screened%5===0){progress(counts());await pause();guard(g)}
    }
    const work=requested?[...requested]:shortlist(width)
    for(const m of markets.filter(m=>!phase||m.phase===phase))for(const id of work){
     guard(g)
     const x=map.get(id),r=x.cases[m.i]
     if(!r.sig||r.seen)continue
     if(cache.has(r.sig))hits++
     else{
      if(calls-start>=limit)return false
      const d=build(x,m)
      ok(d.sig===r.sig,'Unstable policy')
      calls++
      const v=await project(copy(d.rows.filter(p=>p.m)),{total:r.total,committed:outside+x.exit+sum(d.rows.filter(p=>!p.m),p=>p.cost)})
      guard(g)
      ok(Number.isFinite(v?.wab)&&!v.provisional&&v.verified!==false&&(v.odds==null||Number.isFinite(v.odds)&&v.odds>=0&&v.odds<=1),'Invalid raw projection')
      cache.set(r.sig,copy(v))
      if(performance.now()-lastYield>=12||calls-start===1){
       progress(counts());await pause();guard(g);lastYield=performance.now()
      }
     }
     r.seen=true
    }
    return true
   }finally{busy=false}
  }
  function detail(id,i){
   guard()
   const x=map.get(id),m=markets[i],d=build(x,m)
   if(d.reason)return d
   const metrics=cache.get(d.sig)
   return copy({...d,exit:x.exit,status:metrics?'verified':'pending',metrics})
  }
  function matched(id,n,phase='select'){
   guard();ok(screened===cores.length)
   const pairs=[]
   for(const x of cores.filter(x=>x.names.includes(id)&&(n==null||x.n===n))){
    const shared=x.names.filter(i=>i!==id)
    for(const p of optional.filter(p=>!x.names.includes(p.id))){
     const y=map.get(key([...shared,p.id]));if(!y)continue
     const delta=[],pair={shared:key(shared),other:p.id,onlyIn:0,onlyOut:0,neither:0,both:0,budget:x.budget-y.budget}
     for(const m of markets.filter(m=>m.phase===phase)){
      const a=x.cases[m.i],b=y.cases[m.i]
      if(a.reason||b.reason){pair[a.reason?(b.reason?'neither':'onlyOut'):'onlyIn']++;continue}
      pair.both++
      if(cache.has(a.sig)&&cache.has(b.sig))delta.push(cache.get(a.sig).wab-cache.get(b.sig).wab)
     }
     pairs.push({...pair,verified:delta.length,improvement:pair.onlyIn-pair.onlyOut,...stats(delta)})
    }
   }
   const full=pairs.filter(p=>p.verified===p.both&&!p.thin)
   const enough=full.length>=4&&uniqueCoverage(full,'shared')&&uniqueCoverage(full,'other')
   const med=(a,k)=>quant(a.map(p=>p[k]),.5)
   return {id,pairs,covered:full.length,total:pairs.length,completion:pairs.length?sum(pairs,p=>p.improvement)/(16*pairs.length):null,budget:med(pairs,'budget'),median:enough?med(full,'median'):null,downside:enough?med(full,'q1'):null}
  }
  function uniqueCoverage(a,k){return new Set(a.map(p=>p[k])).size>=2}
  function counts(){return {cores:cores.length,screened,calls,hits,unique:cache.size}}
  return {panel,counts,summary,shortlist,leaders,detail,matched,run,cancel(){gen++},markets:markets.map(({i,phase,block,price,tight})=>({i,phase,block,price,tight}))}
 }
 return {open,stats,choose}
})()
if(typeof module!=='undefined')module.exports=Retention31
