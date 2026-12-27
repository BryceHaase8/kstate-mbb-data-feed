// Exact handoff coverage. Optional search preferences never relax locks or cash.
const categories=['lead','decisions','three','four','pressure','perimeter','rim','possession','efficiency']
function coverageOf(t){
 const a=t.picks.slice().sort((a,b)=>a.id.localeCompare(b.id))
 const players=a.map(p=>({...p.skills,id:p.id}))
 const blocks=RotationFit.build(players,a.map(p=>p.m))
 const minutes=RotationFit.compare(players,blocks,0,{...players[0],id:'reference:0'}).before
 minutes.push(blocks.reduce((s,b)=>s+(b.ids.reduce((u,i)=>u+players[i].Efficiency,0)>=250?b.minutes:0),0))
 return Object.fromEntries(categories.map((k,i)=>[k,minutes[i]]))
}
function construct(h,rows,opts){
 const {goals={},...base}=opts
 const keys=Object.keys(goals).filter(k=>goals[k]!==0)
 if(keys.some(k=>!categories.includes(k)||!Number.isInteger(goals[k])||goals[k]<1||goals[k]>40))throw Error('Use coverage goals of 0–40 minutes')
 const best=optimize(h,rows,base)
 if(!best||!keys.length)return best
 const complete=p=>p.skills?.position&&['create','Playmaking','Decisions','Shooting','press','per','rim','Possession','Efficiency'].every(k=>Number.isFinite(p.skills[k])&&p.skills[k]>=0&&p.skills[k]<=100)
 if(!rows.every(complete)||best.picks.length>16)return {...best,warning:'Coverage unavailable. Showing impact only.'}
 const score=t=>{
  t.coverage=coverageOf(t)
  t.shortfall=keys.reduce((s,k)=>s+Math.max(0,goals[k]-t.coverage[k]),0)
  return t
 }
 let choice=score(best)
 const weak=keys.filter(k=>best.coverage[k]<goals[k])
 // Candidate search only. Recheck actual five-player blocks before accepting.
 const weights=rows.map(({skills:s})=>{
  const q={lead:s.create>=65&&s.Playmaking>=70,decisions:s.Decisions>=60,three:s.Shooting>=65,four:s.Shooting>=65,pressure:s.press>=70,perimeter:s.per>=65,rim:s.rim>=70,possession:s.Possession/100,efficiency:s.Efficiency/100}
  return weak.reduce((a,k)=>a+Number(q[k]),0)/(weak.length||1)
 })
 let warning
 for(const factor of [1,3]){
  if(!choice.shortfall||rows.length===best.picks.length&&rows.every(p=>p.lock))break
  try{
   const t=score(optimize(h,rows,{...base,seconds:1,bonus:weights.map(x=>x*factor)}))
   if(t.shortfall<choice.shortfall||t.shortfall===choice.shortfall&&t.em>choice.em)choice=t
  }catch(e){
   if(!/Search stopped: .*Time/i.test(e.message))throw e
   warning='Preference search timed out. Showing best checked rotation.'
   break
  }
 }
 return {...choice,warning,unconstrained:{em:best.em,coverage:best.coverage,shortfall:best.shortfall,picks:best.picks}}
}
