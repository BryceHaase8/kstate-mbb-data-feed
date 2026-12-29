const Strategy30=(()=>{
 const R=typeof module==='undefined'?Recruiting30:require('./recruiting')
 function direct(scope,outs,baseline,offer){
  const plans=outs.filter(id=>id!==offer?.id).map(id=>({out:[id],offer}))
  return R.alternatives(scope,plans,baseline).map(r=>({...r,openings:plans.map(p=>p.out[0]),
   finding:!r.targets.length?'no verified funding path':r.targets.length===1?'one verified target':'multiple verified targets'}))
 }
 function funding(scope,quote,outs,baseline){
  if(!quote.needsChange)return {finding:'affordable unchanged',available:quote.available}
  return direct(scope,outs,baseline,{id:quote.id,cost:quote.offer})
 }
 function packagePlan(out,preferred,boardOrder,ceilings={}){
  if(!out.length||out.length>4||preferred.length!==out.length||new Set(preferred).size!==out.length)throw Error('Check openings')
  return {out,ceilings,orders:Object.fromEntries(out.map((i,k)=>[i,[...new Set([preferred[k],...boardOrder])]]))}
 }
 function report(scope,plans,upsideByCore={}){
  const rows=plans.map(p=>R.compare(scope.view(p),upsideByCore[JSON.stringify([...p.keep].sort())]))
  const counts=[...new Set(rows.map(v=>v.plan.keep.length))].sort((a,b)=>a-b)
  return {rows,counts:counts.map(count=>{
   const group=rows.filter(v=>v.plan.keep.length===count)
   const robust=group.filter(v=>v.total===v.complete)
   return {count,pending:group.some(v=>v.pending),tested:group.length,fullyCovered:robust.length,
    leaders:R.frontier(robust),tradeoffs:R.frontier(group)}
  }),matched:id=>R.matched(rows,id)}
 }
 return {direct,funding,packagePlan,report}
})()
if(typeof module!=='undefined')module.exports=Strategy30
