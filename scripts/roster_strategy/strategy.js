function rosterStrategy(feed,cap,level='base',reserve=feed.reserve){
 if(feed.schema!==1||feed.season!==2028||!Object.hasOwn(feed.levels,level)||!Number.isSafeInteger(cap)||cap<=0||!Number.isSafeInteger(reserve)||reserve<0)throw Error('Invalid roster settings')
 const plan=feed.levels[level],remaining=cap-reserve-plan.cost
 function quote(id,split,planned){
  const p=feed.players[id]
  if(!p)return null
  const current=p.prices[0],market=p.prices[plan.index]
  const result={current,market,impact:p.impact,value:null,share:null,gap:null,vsPlan:null}
  if(split===undefined)split=[[p.slot,p.mpg]]
  if(!Array.isArray(split)||!split.length)return result
  let raw=0,minutes=0
  for(const part of split){
   if(!Array.isArray(part))return result
   const [j,m]=part
   if(!Number.isInteger(j)||j<1||j>5||!Number.isFinite(m)||m<0)return result
   const [cost,baseline]=plan.slots[j-1]
   raw+=m*(cost+(p.impact-baseline)*remaining/(40*plan.gap))
   minutes+=m
  }
  if(minutes>40||remaining<=0||!(raw>=0&&Number.isFinite(raw)))return result
  const value=Math.round(raw)
  return {...result,minutes,value,share:raw/cap,gap:value-market,vsPlan:Number.isSafeInteger(planned)?value-planned:null}
 }
 return {quote,minimum:plan.cost+reserve,available:remaining>0}
}
if(typeof module!=='undefined')module.exports=rosterStrategy
