function optimize(h,pool,options){
 const {budget,floors={},carry=0,count=9}=options
 if(!Number.isSafeInteger(budget)||budget<0||pool.length<count)return null
 if(new Set(pool.map(p=>p.id.split(':')[0])).size!==pool.length)throw Error('Duplicate athlete')
 const parts=[],binary=[],ints=[],lines=[],terms=[],all=[]
 const sum=x=>x.join(' + ')
 pool.forEach((p,i)=>{
 const y='y'+i,M='m'+i
 if(!Number.isInteger(p.lock??0)||!Number.isInteger(p.max??32)||(p.lock??0)<0||(p.lock??0)>40||(p.max??32)>40||(p.max??32)<1||new Set(p.spots).size!==p.spots.length||p.spots.some(j=>!Number.isInteger(j)||j<1||j>5))throw Error("Invalid minutes or position")
 if(!Number.isSafeInteger(p.cost)||p.cost<0||!p.spots.length||!Number.isFinite(p.impact))throw Error('Incomplete player')
 binary.push(y);ints.push(M)
 parts.push((p.impact+(options.bonus?.[i]??0)).toFixed(7)+' '+M)
 terms.push((p.cost-(p.exit??0))+' '+y)
 const xs=p.spots.map(j=>{const x='x'+i+'p'+j;ints.push(x);all.push({x,j});return x})
 lines.push(sum(xs)+' - '+M+' = 0',M+' - '+(p.lock||p.roleMinutes||p.max||32)+' '+y+' <= 0',M+' - '+(p.lock||p.roleMinutes||8)+' '+y+' >= 0')
 if(p.lock&&p.split){
  if(p.split.some(([j,m])=>!p.spots.includes(j)||!Number.isInteger(m)||m<0)||p.split.reduce((s,x)=>s+x[1],0)!==p.lock)throw Error("Invalid locked split")
  for(const j of p.spots)lines.push("x"+i+"p"+j+" = "+p.split.reduce((s,x)=>s+(x[0]===j?x[1]:0),0))
 }
 if(!p.lock&&p.role){
  for(const j of p.spots){
   const minutes=p.role.filter(a=>a[0]===j).reduce((s,a)=>s+a[1],0)
   lines.push("x"+i+"p"+j+" - "+minutes+" "+y+" = 0")
  }
 }
 if(p.lock||p.required)lines.push(y+' = 1')
 })
 if(options.returnCount!=null){
  const indices=pool.flatMap((p,i)=>p.returner?['y'+i]:[])
  if(indices.length<options.returnCount)return null
  if(indices.length)lines.push(sum(indices)+' = '+options.returnCount)
 }
 // A different retention plan must change at least one returner decision.
 for(const set of options.exclude??[]){
  let terms=[],selected=0
  pool.forEach((p,i)=>{
   if(!p.returner)return
   if(set.includes(p.id)){terms.push('- y'+i);selected++}
   else terms.push('y'+i)
  })
  if(!terms.length)return null
  lines.push(sum(terms).replaceAll('+ -','-')+' >= '+(1-selected))
 }
 for(let j=1;j<=5;j++){
 const a=all.filter(z=>z.j===j).map(z=>z.x)
 if(!a.length)return null
 lines.push(sum(a)+' = 40')
 }
 lines.push(sum(binary)+' = '+count,sum(terms).replaceAll("+ -","- ")+" <= "+(budget-pool.reduce((s,p)=>s+(p.exit??0),0)))
 for(const [k,n] of Object.entries({...floors,years:carry})){
 if(!n)continue
 const a=pool.flatMap((p,i)=>(k==='years'?p.years>=2:p.skills[k]>=(k==='Shooting'?65:60))?['m'+i]:[])
 if(!a.length)return null
 lines.push(sum(a)+' >= '+n)
 }
 const lp='Maximize\n obj: '+sum(parts).replaceAll('+ -','- ')+'\nSubject To\n '+lines.join('\n ')+'\nBinary\n '+binary.join(' ')+'\nGenerals\n '+ints.join(' ')+'\nEnd'
 const r=h.solve(lp,{output_flag:false,time_limit:options.seconds??3,mip_rel_gap:0})
 if(r.Status==='Infeasible')return null
 if(r.Status!=='Optimal')throw Error('Search stopped: '+r.Status)
 const v=x=>Math.round(r.Columns[x].Primal)
 const picks=pool.flatMap((p,i)=>v('y'+i)?[{...p,m:v('m'+i),split:p.spots.map(j=>[j,v('x'+i+'p'+j)]).filter(x=>x[1])}]:[])
 const spend=picks.reduce((s,p)=>s+p.cost,0)+pool.reduce((s,p)=>s+(picks.some(x=>x.id===p.id)?0:p.exit??0),0)
 if(spend>budget||picks.length!==count||picks.some(p=>p.m!==p.split.reduce((s,x)=>s+x[1],0)||p.lock&&p.lock!==p.m)||[1,2,3,4,5].some(j=>picks.flatMap(p=>p.split).filter(x=>x[0]===j).reduce((s,x)=>s+x[1],0)!==40))throw Error('Invalid rotation')
 return {picks,spend,em:picks.reduce((s,p)=>s+p.impact*p.m/40,0),carry:picks.reduce((s,p)=>s+(p.years>1?p.m:0),0)}
}
if(typeof module!=='undefined')module.exports=optimize
