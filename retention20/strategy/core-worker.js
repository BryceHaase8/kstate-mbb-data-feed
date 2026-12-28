importScripts('highs.js','core-solver.js','rotation.js','construction.js')
const solver=Module()
// For fixed cores, at most k optional acquisitions can play. A player
// dominated by k distinct usable players cannot be in an optimum.
function trim(rows,opts){
 if(opts.noTrim||opts.carry||Object.values(opts.floors??{}).some(Boolean)||Object.values(opts.goals??{}).some(Boolean))return rows
 const buyers=rows.filter(p=>!p.required&&!p.returner)
 if(buyers.some(p=>p.exit||p.role||p.lock))return rows
 const k=opts.count-rows.filter(p=>p.required&&!p.returner).length-(opts.returnCount??rows.filter(p=>p.returner).length)
 if(k<=0)return rows.filter(p=>p.required||p.returner)
 const slack=opts.returnCount==null&&rows.filter(p=>p.required).reduce((a,p)=>a+p.cost,0)+buyers.map(p=>p.cost).sort((a,b)=>b-a).slice(0,k).reduce((a,b)=>a+b,0)<=opts.budget
 const kept=[],excluded=new Set()
 for(const p of buyers.sort((a,b)=>b.impact-a.impact)){
  let n=0
  for(const q of kept){
   if((slack||q.cost<=p.cost)&&(q.max??32)>=(p.max??32)&&+q.impact.toFixed(7)>+p.impact.toFixed(7)&&p.spots.every(j=>q.spots.includes(j)))n++
   if(n>=k)break
  }
  if(n>=k)excluded.add(p)
  else kept.push(p)
 }
 return rows.filter(p=>!excluded.has(p))
}
onmessage=async({data:{rows,opts}})=>{
 try{
  const t=construct(await solver,trim(rows,opts),opts)
  postMessage(t?{t}:{error:'infeasible'})
 }catch(e){postMessage({error:e.message})}
}
