// Mount inside Economics. Call cleanup whenever source inputs change.
function mountOfferRange(root,config,{id,value,target,amounts}){
 const session=RosterDecisions.session(config)
 const money=n=>Number.isFinite(n)?n.toLocaleString('en-US',{style:'currency',currency:'USD',maximumFractionDigits:0}):'—'
 const names=new Map(config.rows.map(p=>[p.id,p.name||p.id]))
 let disposed=false
 root.replaceChildren()
 const el=(parent,tag,text='')=>{const node=document.createElement(tag);node.textContent=text;parent.append(node);return node}
 const go=el(root,'button','Test offer range')
 go.type='button'
 const out=el(root,'div')
 out.style.overflowX='auto'
 out.setAttribute('aria-live','polite')
 go.onclick=async()=>{
  go.disabled=true
  out.textContent='Rebuilding rotations…'
  try{
   const result=await session.range(id,amounts,target,value)
   if(disposed)return
   out.replaceChildren()
   const high=result.partial?'Incomplete':result.highestTested===null?'None tested qualify':money(result.highestTested)
   el(out,'p','K-State Value '+money(value)+' · Target '+money(target)+' · Highest tested offer at 0 WAB or better: '+high)
   el(out,'small','Conditional on this pool, minutes and prices. A higher untested offer may also work.')
   const table=el(out,'table')
   const head=el(table,'tr')
   for(const label of ['Offer','Rank','AdjEM','Wins','WAB','NCAA','Left','Rotation changes'])el(head,'th',label)
   for(const r of result.steps){
    const tr=el(table,'tr')
    el(tr,'th',money(r.salary))
    if(r.error){el(tr,'td',r.error).colSpan=7;continue}
    const m=r.metrics
    const fmt=(n,d=1)=>Number.isFinite(n)?n.toFixed(d):'—'
    for(const v of [m.rank??'—',fmt(m.adjem),fmt(m.wins),fmt(m.wab,2),Number.isFinite(m.ncaaOdds)?fmt(m.ncaaOdds)+'%':'—',money(r.left)])el(tr,'td',v)
    const td=el(tr,'td'),d=el(td,'details')
    const c=r.changes
    el(d,'summary',!c?'Starting rotation':c.added.length?'In: '+c.added.map(k=>names.get(k)).join(', ')+' / Out: '+c.lost.map(k=>names.get(k)).join(', '):'Same players')
    for(const p of r.picks)el(d,'div',names.get(p.id)+' · '+p.m+' min · '+money(p.cost))
    if(r.warning)el(d,'p',r.warning)
    config.renderDetails?.(d,r)
   }
  }catch(e){if(!disposed)out.textContent=e.message}
  finally{go.disabled=false}
 }
 return ()=>{disposed=true;session.close();root.replaceChildren()}
}

// The host supplies staff choices and the same plan input used in Offer Comparison.
function mountPlanTests(root,config,{packages=[],id,national,groups,minImpact=0}={}){
 const s=RosterDecisions.session(config)
 let disposed=false
 const add=(parent,tag,text='')=>{const e=document.createElement(tag);e.textContent=text;parent.append(e);return e}
 const name=id=>config.rows.find(p=>p.id===id)?.name||id
 const dollars=n=>Number.isFinite(n)?'$'+Math.round(n).toLocaleString('en-US'):'—'
 root.replaceChildren()
 const menu=add(root,'details')
 add(menu,'summary','Compare roster plans')
 const options=add(menu,'div'),out=add(menu,'div')
 out.setAttribute('aria-live','polite')
 function action(label,fn){
  const button=add(options,'button',label)
  button.type='button'
  button.onclick=async()=>{
   options.querySelectorAll('button').forEach(b=>b.disabled=true)
   out.textContent='Comparing…'
   try{
    const plans=await fn()
    if(disposed)return
    out.replaceChildren()
    for(const r of plans){
     const box=add(out,'details')
     const title=r.name.split(' ').map(name).join(' ')
     add(box,'summary',title+' · '+(r.error||r.text||('WAB '+r.metrics.wab.toFixed(2)+' · '+dollars(r.total)+' spent · '+dollars(r.left)+' left')))
     if(!r.picks)continue
     add(box,'p','Retained: '+(r.retained.map(name).join(', ')||'None')+' · Departed: '+(r.departed.map(name).join(', ')||'None'))
     for(const p of r.picks)add(box,'div',name(p.id)+' · '+p.m+' min · '+dollars(p.cost))
     if(r.warning)add(box,'small',r.warning)
     config.renderDetails?.(box,r)
     if(config.saveCopy){
      const save=add(box,'button','Save as new scenario')
      save.type='button'
      save.onclick=async()=>{
       const title=prompt('New scenario name')
       if(!title)return
       try{await s.save(r,title);save.disabled=true;save.textContent='Saved'}catch(e){add(box,'p',e.message)}
      }
     }
    }
   }catch(e){if(!disposed)out.textContent=e.message}
   finally{options.querySelectorAll('button').forEach(b=>b.disabled=false)}
  }
 }
 if(packages.length)action('Compare offers',()=>s.batch(packages))
 action('Retention alternatives',()=>s.retention(6))
 action('Misses and higher prices',()=>s.stress())
 if(national&&groups)action('Market depth',()=>s.supply(national,groups,minImpact).map(x=>({name:x.label,text:x.board.count+' board / '+x.national.count+' national · Board median '+dollars(x.board.median)+' · First to third impact drop '+(x.board.drop?.toFixed(2)??'—')})))
 if(id)action('With or without player',async()=>{const r=await s.marginal(id);return [r.keep,r.replace]})
 return ()=>{disposed=true;s.close();root.replaceChildren()}
}
