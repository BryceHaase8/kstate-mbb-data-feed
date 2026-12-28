// Shadow only. Reuse paired, unsorted site draws. All outputs are probabilities.
const model=require('./fit.json')
const logistic=x=>1/(1+Math.exp(-x))
module.exports=function shadow(samples,opponents,seed=732){
 if(opponents.length!==15||!opponents.every(Number.isFinite)||!samples.length)throw Error('Require 15 opposing margins and paired draws')
 const mean=samples.reduce((v,x)=>v+x.margin,0)/samples.length
 const sd=Math.sqrt(samples.reduce((v,x)=>v+(x.margin-mean)**2,0)/samples.length)
 const rand=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return (seed+.5)/4294967296}
 const normal=()=>Math.sqrt(-2*Math.log(rand()))*Math.cos(2*Math.PI*rand())
 let titles=0,positive=0,wins=0,wabSum=0
 const totals=model.shifts.map(()=>0)
 for(const {margin,wab,wins:w} of samples){
  if(![margin,wab,w].every(Number.isFinite)||!Number.isInteger(w)||w<0||w>40)throw Error('Invalid paired season')
  const z=[margin*model.game,...opponents.map(m=>m*model.game+model.game*sd*normal())]
  const win=(i,j)=>rand()<logistic(z[i]-z[j])?i:j
  const records=z.map(rand)
  for(let i=1;i<16;i++)for(let j=0;j<i;j++)records[win(i,j)]++
  const order=z.map((_,i)=>i).sort((i,j)=>records[j]-records[i])
  const team=n=>order[n-1]
  const q=[1,2,3,4].map(k=>win(team(k),win(team(9-k),win(team(k+8),team(17-k)))))
  const champion=win(win(q[0],q[3]),win(q[1],q[2]))===0
  titles+=+champion;positive+=+(wab>=0);wins+=w;wabSum+=wab
  model.shifts.forEach((shift,i)=>totals[i]+=champion?1:logistic(model.intercept+model.slope*wab+shift))
 }
 const n=samples.length
 return {wins:wins/n,wab:wabSum/n,positive:positive/n,automatic:titles/n,scenarios:totals.map(x=>x/n)}
}
