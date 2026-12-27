function kstateValues(rows,{target,coef,games},price,cap=12e6,reserve=525000){
if(!Number.isFinite(cap)||!Number.isFinite(reserve)||reserve<0||cap<=reserve||!games.length)return null
const wins=x=>games.reduce((s,[o,h])=>s+1/(1+Math.exp(-((x-o)*coef[0]+h*coef[1]))),0)
const mpg=p=>p.min/p.gp,sum=(a,f)=>a.reduce((s,p)=>s+f(p),0)
const rotation=Object.values(Object.groupBy(rows.filter(p=>p.tier==='power'),p=>p.school)).flatMap(g=>g.sort((a,b)=>mpg(b)-mpg(a)).slice(5,9)).filter(p=>p.min>=150)
const slots=['Guard','Guard','Wing','Forward','Big']
 const q=.5
 const stats=slots.map(pos=>{
 const a=rotation.filter(p=>p.pos===pos).sort((a,b)=>a.v/mpg(a)-b.v/mpg(b))
 const b=a.slice(0,Math.ceil(q*a.length))
 if(b.some(p=>!(price(p)>0)))return {pos,n:0}
 return {pos,n:b.length,c:sum(b,p=>price(p))/sum(b,mpg),i:sum(b,p=>mpg(p)*p.impact)/sum(b,mpg)}
 })
 if(stats.some(b=>!Number.isFinite(b.c)||b.c<=0||!Number.isFinite(b.i)))return null
 const cost=40*sum(stats,x=>x.c),em=sum(stats,x=>x.i),gap=target-em,surplus=cap-reserve-cost
 if(!(gap>0&&surplus>0&&Number.isFinite(surplus))||stats.some(s=>!s.n))return null
 const unit=surplus/gap
 function calc(p,split){
 let credit=0,base=0
 for(const [j,m] of split){
 const b=stats[j-1]
 if(!b||!(m>=0&&m<=40)||!Number.isFinite(p.impact))throw Error('bad input')
 credit+=(p.impact-b.i)*m/40;base+=m*b.c
 }
 const raw=base+unit*credit
 return {raw,share:raw>=0?raw/cap:null,added:wins(target)-wins(target-credit)}
 }
 function quote(p,split){
 const standalone=split===undefined
 if(standalone){
 if(!(p.gp>0&&p.min>0))return null
 split=[[slots.indexOf(p.pos)+1,Math.min(40,mpg(p))]]
 }
 if(!Array.isArray(split)||!split.length||split.some(x=>!Array.isArray(x)||!Number.isInteger(x[0])||!slots[x[0]-1]||!Number.isFinite(x[1])||x[1]<0)||sum(split,x=>x[1])>40||!Number.isFinite(p.impact))return null
 const {raw,share,added}=calc(p,split), market=p.v>0?price(p):null
 const value=share===null?null:Math.round(raw)
 return {standalone,minutes:sum(split,x=>x[1]),limited:!(p.min>=150),value,share,added,market,gap:value!==null&&market>0?value-market:null}
 }
 return {quote,unit,cost,stats}
}
if(typeof module!=='undefined')module.exports=kstateValues
