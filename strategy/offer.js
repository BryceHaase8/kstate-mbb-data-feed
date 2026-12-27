// Mount alongside the roster. Call returned cleanup on scenario changes.
function attachOffer(root,{fixed,pool,model,opts,forecast,initial=0,workerURL='worker.js'}){
 if(!fixed.length||fixed.some(p=>!Number.isInteger(p.lock)||p.lock<1||p.lock>40)){
 root.textContent='Select rotation players with assigned minutes to compare offers.'
 return ()=>root.replaceChildren()
 }
 let active
 root.innerHTML='<h2>What changes at this price?</h2><p>Keep the same returners and minutes. Rebuild the remaining rotation at each price.</p><div class=row><label>Player<select></select></label><label>Compare against<select><option>Planned spend</option><option>Projected market</option><option>K-State role value</option></select></label><label>Offer ($)<input type=number required min=0 step=1></label><button class=active>Compare</button></div><p data-summary></p><div aria-live=polite></div>'
 const [pick,basis]=root.querySelectorAll('select'),input=root.querySelector('input'),out=root.lastElementChild
 const money=x=>Number.isFinite(x)?'$'+x.toLocaleString('en-US'):'—'
 fixed.forEach((p,i)=>pick.add(new Option(p.name,i)))
 pick.selectedIndex=initial
 function clear(){active?.terminate();out.replaceChildren()}
 function update(){
 clear()
 const p=fixed[+pick.value],q=model?.quote(p.id,p.split??(p.spots.length===1?[[p.spots[0],p.lock]]:p.spots.every(j=>j<=2)?[[1,p.lock]]:null))
 const value=q?.value
 root.querySelector('[data-summary]').textContent=p.lock+' min · Planned '+money(p.cost)+' · Projected market '+money(q?.market)+' · K-State role value '+money(value)+(q?.share!=null?' ('+(100*q.share).toFixed(1)+'% of cap)':'')+(q?.limited?' · Limited minutes':'')
 return [p.cost,q?.market,value][basis.selectedIndex]
 }
 pick.onchange=()=>{input.value='';update()}
 basis.onchange=update
 input.oninput=clear
 update()
 root.querySelector('button').onclick=()=>{
 const baseline=update(),offer=input.valueAsNumber
 if(!input.reportValidity())return
 if(![baseline,offer].every(v=>Number.isSafeInteger(v)&&v>=0)){out.textContent='Price unavailable';return}
 out.textContent='Comparing rotations…'
 const run=cost=>new Promise((resolve,reject)=>{
 const w=active=new Worker(workerURL)
 w.onerror=()=>reject(Error('Rotation search unavailable'))
 w.onmessage=({data})=>{w.terminate();data.error?reject(Error(money(cost)+' · '+data.error)):resolve(data.t)}
 w.postMessage({rows:fixed.map((p,i)=>i===+pick.value?{...p,cost}:p).concat(pool),opts})
 })
 ;(async()=>{
 const a=await run(baseline),b=offer===baseline?a:await run(offer)
 const x=forecast(a.em,a.picks),y=forecast(b.em,b.picks)
 if(![x,y].every(z=>Number.isFinite(z?.wab)&&Number.isFinite(z.odds)&&z.odds>=0&&z.odds<=1))throw Error('Team projection unavailable')
 out.textContent='Change from baseline · '+(y.wab-x.wab).toFixed(2)+' WAB · '+((y.odds-x.odds)*100).toFixed(1)+' percentage points'
 for(const [cost,t,z] of [[baseline,a,x],[offer,b,y]]){
 const line=document.createElement('p')
 line.textContent=money(cost)+' → '+z.wab.toFixed(2)+' WAB · '+(100*z.odds).toFixed(1)+'% NCAA · '+money(opts.budget-t.spend)+' unspent after reserve · '+t.picks.filter(p=>!p.lock).map(p=>p.name+' ('+p.m+')').join(', ')
 out.append(line)
 if(t.warning)line.append(" · "+t.warning)
 if(t.coverage)line.append(" · Coverage (min) "+Object.entries(t.coverage).map(([k,v])=>k+" "+v).join(", "))
 }
 })().catch(e=>out.textContent=e.message)
 }
 return ()=>{clear();root.replaceChildren()}
}

// Evaluate both complete rotations with the host's existing pure scenario calculator.
function offerForecast(project){
 return (_,picks)=>{
 const t=project(picks)
 if(!Number.isFinite(t?.ncaaOdds)||!Number.isFinite(t.projectedWab)||t.incompleteProjection)return null
 return {wab:t.projectedWab,odds:t.ncaaOdds/100}
 }
}
