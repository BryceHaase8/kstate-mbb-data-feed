// Local-only controller. Existing website owns the projection and persistence callbacks.
function mountRosterDesk(root,config){
 const rows=structuredClone(config.rows),by=new Map(rows.map(p=>[p.id,p]))
 const cash=n=>Number.isSafeInteger(n)&&n>=0
 const money=n=>cash(n)?'$'+n.toLocaleString('en-US'):'—'
 const name=id=>by.get(id)?.name||id
 const el=(par,tag,t='')=>{const e=document.createElement(tag);e.textContent=t;par.append(e);return e}
 const field=(parent,label,tag)=>el(el(parent,'label',label),tag)
 function choices(parent,label,items){
  const input=field(parent,label,'select')
  for(const [value,title] of items)input.add(new Option(title,value))
  return input
 }
 function amount(parent,label,v){
  const e=field(parent,label,'input')
  e.type='number';e.min='0';e.step='1';e.value=v??''
  return e
 }
 const read=e=>{if(!cash(e.valueAsNumber))throw Error('Enter a whole dollar amount');return e.valueAsNumber}
 const button=(parent,title,fn)=>{const b=el(parent,'button',title);b.type='button';b.onclick=fn;return b}
 root.replaceChildren()
 const wrap=el(root,'section');wrap.className='ks-desk'
 const pick=choices(wrap,'Player',rows.map(p=>[p.id,name(p.id)]))
 const target=amount(wrap,'Target offer',null),step=amount(wrap,'Offer step',100000)
 const detail=el(wrap,'details');el(detail,'summary','Retention, commitments and availability')
 const filters=field(detail,'Find player','input')
 const grid=el(detail,'div');grid.className='ks-grid'
 const controls=new Map()
 function edit(p){
  if(controls.has(p.id))return
  const line=el(grid,'div');el(line,'strong',name(p.id))
  const status=choices(line,'Decision',[['open','Open'],['must',p.returner?'Must retain':'Required'],['out',p.returner?'Do not retain':'Exclude']])
  status.value=p.lock?'must':p.status??'open'
  status.disabled=!!p.lock||p.available===false||p.eligible===false
  if(p.available===false||p.eligible===false)status.value='out'
  const cost=amount(line,'Expected',p.cost),exit=amount(line,'If out',p.exit??0)
  const low=amount(line,'Low',p.low),high=amount(line,'High',p.high)
  const uncertain=field(line,'Uncertain','input');uncertain.type='checkbox';uncertain.checked=!!p.uncertain
  if(p.lock||p.manual){low.disabled=high.disabled=true}
  if(p.lock){uncertain.disabled=true;el(line,'small','Minutes locked')}
  controls.set(p.id,{line,status,cost,exit,low,high,uncertain})
 }
 rows.filter(p=>p.returner||p.lock).forEach(edit)
 button(detail,'Include selected recruit in editor',()=>{edit(by.get(pick.value));filters.value='';filters.oninput()})
 filters.oninput=()=>{for(const [id,c] of controls)c.line.hidden=!name(id).toLowerCase().includes(filters.value.toLowerCase())}
 const packages=el(wrap,'details');el(packages,'summary','Package A and B')
 const edits=[new Map(),new Map()]
 edits.forEach((map,i)=>{
  const box=el(packages,'div'),label=i?'B':'A'
  button(box,'Add selected player to '+label,()=>{
   const id=pick.value
   if(map.has(id))return
   const row=el(box,'div');el(row,'strong',name(id))
   const state=choices(row,'Package '+label,[['must','Include'],['out','Replace'],['open','Optional']])
   const cost=amount(row,'Offer',by.get(id).cost)
   state.onchange=()=>cost.disabled=state.value==='out'
   map.set(id,{state,cost})
   button(row,'Remove',()=>{map.delete(id);row.remove();reset()})
   reset()
  })
 })
 const actions=el(wrap,'div'),output=el(wrap,'div');output.setAttribute('aria-live','polite')
 let active
 function reset(){active?.close();active=null;output.replaceChildren()}
 function refresh(){target.value=by.get(pick.value)?.cost??'';reset()}
 pick.onchange=refresh;refresh()
 wrap.addEventListener('input',e=>{if(!output.contains(e.target)&&e.target!==filters)reset()})
 function inputRows(){
  return rows.map(p=>{
   const c=controls.get(p.id)
   if(!c)return p
   const cost=read(c.cost),status=c.status.value
   const low=c.low.value===''?cost:read(c.low),high=c.high.value===''?cost:read(c.high)
   if(!c.low.disabled&&(low>cost||high<cost))throw Error('Check salary range for '+name(p.id))
   return {...p,status,cost,low,high,exit:read(c.exit),uncertain:c.uncertain.checked}
  })
 }
 function packageData(map,i){
  const offers={},states={}
  for(const [id,c] of map){
   states[id]=c.state.value
   if(states[id]!=='out')offers[id]=read(c.cost)
  }
  return {name:i?'Package B':'Package A',states,offers}
 }
 const fmt=n=>Number.isFinite(n)?n.toFixed(2):'—'
 function render(s,plans){
  const table=el(output,'table'),header=el(table,'tr')
  for(const h of ['Plan','Rank','AdjEM','Wins','WAB','NCAA','Spent','Left','Changes'])el(header,'th',h)
  const first=plans.find(p=>p.picks)
  for(const r of plans){
   const tr=el(table,'tr');el(tr,'th',cash(r.salary)?money(r.salary):r.name)
   if(r.error){el(tr,'td',r.error).colSpan=8;continue}
   const m=r.metrics
   for(const v of [m.rank??'—',fmt(m.adjem),fmt(m.wins),fmt(m.wab),Number.isFinite(m.ncaaOdds)?m.ncaaOdds.toFixed(1)+'%':'—',money(r.total),money(r.left)])el(tr,'td',v)
   const d=el(el(tr,'td'),'details')
   const added=r.picks.filter(p=>!first.picks.some(q=>q.id===p.id))
   el(d,'summary',r===first?'Rotation':added.length?'Add '+added.map(p=>name(p.id)).join(', '):'Same players')
   el(d,'p','Retain: '+(r.retained.map(name).join(', ')||'None')+' · Depart: '+(r.departed.map(name).join(', ')||'None'))
   el(d,'p','Other commitments: '+money(r.committed))
   if(r.changes?.lost.length)el(d,'p','Out since prior point: '+r.changes.lost.map(name).join(', '))
   if(cash(r.unchangedRosterLimit))el(d,'p','This rotation fits up to '+money(r.unchangedRosterLimit)+' with other costs fixed.')
   for(const p of r.picks)el(d,'div',name(p.id)+' · '+p.m+' min · '+money(p.cost))
   if(r.warning)el(d,'p',r.warning)
   config.renderDetails?.(d,r)
   if(config.saveCopy)button(d,'Save as new scenario',async e=>{
    const b=e.currentTarget,t=prompt('New scenario name')
    if(!t?.trim())return
    b.disabled=true
    try{await s.save(r,t);b.textContent='Saved'}catch(err){b.disabled=false;el(d,'small',err.message)}
   })
  }
 }
 function action(title,fn){
  button(actions,title,async()=>{
   reset()
   try{
    const data=inputRows()
    const s=active=RosterDecisions.session({...config,rows:data})
    output.textContent='Building rotations…'
    const result=await fn(s,pick.value,data)
    if(s!==active)return
    output.replaceChildren()
    if(result.note)el(output,'p',result.note)
    if(result.plans)render(s,result.plans)
    if(result.depth){
     const table=el(output,'table'),head=el(table,'tr')
     for(const k of ['Group','National','Board','Board median','Impact drop #1–3','Top options'])el(head,'th',k)
     for(const {label,national,board} of result.depth){
      const tr=el(table,'tr')
      for(const x of [label,national.count,board.count,money(board.median),fmt(board.drop),board.top.map(name).join(', ')])el(tr,'td',x)
     }
    }
   }catch(e){if(e.message!=='Cancelled')output.textContent=e.message}
  })
 }
 action('Test offers',async(s,id,data)=>{
  const t=read(target),inc=read(step)
  if(!inc)throw Error('Select a positive offer step')
  const p=data.find(x=>x.id===id)
  const split=p.lock?(p.split||(p.spots.length===1?[[p.spots[0],p.lock]]:null)):undefined
  const v=config.model.quote(id,split)?.value
  const result=await s.range(id,[-2,-1,1,2].map(n=>Math.max(0,t+n*inc)),t,v)
  const high=result.partial?'Incomplete':money(result.highestTested)
  return {plans:result.steps,note:(p.lock?'Role':'Standalone')+' value '+money(v)+' · Target '+money(t)+' · Highest tested at WAB ≥ 0: '+high+'. Conditional on this pool and prices.'}
 })
 action('Compare A/B',s=>{
  if(!edits.some(x=>x.size))throw Error('Add a player to a package first')
  return s.batch(edits.map(packageData)).then(plans=>({plans}))
 })
 action('Retention plans',async s=>({plans:await s.retention(3),note:'Up to three distinct groups under the same constraints.'}))
 action('Stress test',async s=>({plans:await s.stress(),note:'Each case can rebuild. Required and locked players stay.'}))
 action('With / without',async(s,id)=>{
  const x=await s.marginal(id)
  return {plans:[x.keep,x.replace],note:'With minus without · WAB '+fmt(x.wab)+' · Spending '+(Number.isFinite(x.extraSpend)?(x.extraSpend<0?'−':'+')+money(Math.abs(x.extraSpend)):'—')+' · Replacements '+(x.replacements?.map(name).join(', ')||'—')}
 })
 if(config.national)action('Market depth',s=>({depth:s.supply(config.national,config.groups||RosterDepthGroups(config.national),config.minImpact??0),note:'Counts use the same impact floor. Board depth includes uncertain players. No entry probabilities.'}))
 button(actions,'Clear results',reset)
 return ()=>{reset();wrap.remove()}
}
function RosterDepthGroups(rows){
 const groups={'Lead creator':p=>p.skills?.create>=65&&p.skills?.Playmaking>=70,'Rim protection':p=>p.skills?.rim>=70,'Shooting':p=>p.skills?.Shooting>=65}
 for(const pos of ['Guard','Wing','Forward','Big'])groups[pos]=p=>(p.pos||p.skills?.position)===pos
 for(const role of new Set(rows.map(p=>p.archetype).filter(Boolean)))groups['Role · '+role]=p=>p.archetype===role
 return groups
}
