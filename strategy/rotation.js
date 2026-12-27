// Research module. No network, persistence or changes to existing projections.
const RotationFit=(()=>{
 const sum=a=>a.reduce((x,y)=>x+y,0)
 const labels=['Lead creator','Decision makers','3+ shooters','4+ shooters','Rim pressure','Perimeter defense','Rim protection','Possession Battle']
 function validate(players){
  if(new Set(players.map(p=>String(p.id).split(':')[0])).size!==players.length)throw Error('Duplicate player')
  for(const p of players)if(!p.id||!p.position||['create','Playmaking','Decisions','Shooting','press','per','rim','Possession'].some(k=>!Number.isFinite(p[k])||p[k]<0||p[k]>100))throw Error('Missing or invalid grades')
 }
 function checks(f){
  const n=(k,t)=>f.filter(p=>p[k]>=t).length
  return [f.some(p=>p.create>=65&&p.Playmaking>=70),n('Decisions',60)>=3,n('Shooting',65)>=3,n('Shooting',65)>=4,n('press',70)>0,n('per',65)>=2,n('rim',70)>0,...['Possession'].map(k=>sum(f.map(p=>p[k]))>=250)]
 }
 function build(players,minutes){
  validate(players)
  if(players.length>16||minutes.length!==players.length||minutes.some(m=>!Number.isInteger(m)||m<0||m>40)||sum(minutes)!==200)throw Error('Assign 200 whole minutes, 0–40 per player, maximum 16 players.')
  const left=minutes.slice(),blocks=[],options=[]
  function enumerate(ids,i){
   if(ids.length===5){
    let f=ids.map(j=>players[j]),b=f.filter(p=>p.position==='Big').length
    let cost=4*Math.abs(b-1)+5*Number(!f.some(p=>p.position==='Guard'))+3*Number(!f.some(p=>p.Playmaking>=70))+2*Number(!f.some(p=>p.position==='Wing'||p.position==='Forward'))
    options.push({ids,cost});return
   }
   for(;i<left.length;i++)if(left[i])enumerate([...ids,i],i+1)
  }
  enumerate([],0)
  for(let t=40;t>0;){
   let best=null,value=Infinity
   for(const {ids,cost} of options){
    // Reserve enough clock time for every player left on the bench.
    let length=Math.min(...left.map((m,j)=>ids.includes(j)?m:t-m))
    if(length<1)continue
    let loss=cost-.15*Math.min(length,6)-sum(ids.map(i=>left[i]))/(5*t)
    if(loss<value){value=loss;best={ids,minutes:Math.min(6,length)}}
   }
   if(!best)throw Error('Infeasible rotation')
   blocks.push(best);for(const i of best.ids)left[i]-=best.minutes
   t-=best.minutes
  }
  return blocks
 }
 function compare(players,blocks,slot,candidate){
  validate([...players,candidate])
  if(!players[slot]||sum(blocks.map(x=>x.minutes))!==40)throw Error('Invalid replacement or duration')
  let before=labels.map(()=>0),after=before.slice(),minutes=0
  for(const {ids,minutes:m} of blocks){
   if(!Number.isInteger(m)||m<=0||ids.length!==5||new Set(ids).size!==5||ids.some(i=>!Number.isInteger(i)||!players[i]))throw Error('Invalid lineup')
   if(ids.includes(slot))minutes+=m
   for(const arr of [before,after])checks(ids.map(i=>arr===after&&i===slot?candidate:players[i])).forEach((yes,k)=>{if(yes)arr[k]+=m})
  }
  return {labels:labels.slice(),before,after,delta:after.map((v,i)=>v-before[i]),minutes}
 }
 return {build,compare}
})()
if(typeof module!=='undefined')module.exports=RotationFit
