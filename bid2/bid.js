const KStateBid=(()=>{
 const url='https://raw.githubusercontent.com/BryceHaase8/kstate-mbb-data-feed/roster-bid-v2/bid2/bid.json'
 const fallback={"schema": 1, "season": 2028, "revision": 2, "mode": "primary", "intercept": -1.0233086335169466, "slope": 1.2810923670347456, "shifts": [0.0, 1.2192384446035185, 1.7659436609939398], "game": 0.09311727736788569}
 const valid=c=>c?.schema===1&&c.season===2028&&c.mode==='primary'&&Number.isSafeInteger(c.revision)&&c.revision>=2&&
  [c.intercept,c.slope,c.game].every(Number.isFinite)&&Math.abs(c.intercept)<20&&c.slope>0&&c.slope<10&&c.game>0&&c.game<1&&
  Array.isArray(c.shifts)&&c.shifts.length===3&&c.shifts[0]===0&&c.shifts.every((v,i)=>Number.isFinite(v)&&v>=0&&v<=8&&(!i||v>=c.shifts[i-1]))
 function open(store,fetcher=globalThis.fetch){
  const key='ks-primary-bid-2028-v2'
  let model=fallback
  try{const c=JSON.parse(store.getItem(key));if(valid(c)&&c.revision>model.revision)model=c}catch{}
  async function refresh(){
   try{
    const response=await fetcher(url,{cache:'no-store',credentials:'omit',signal:AbortSignal.timeout(8000)})
    if(!response.ok)return false
    const c=await response.json()
    if(!valid(c)||c.revision<=model.revision)return false
    model=c
    try{store.setItem(key,JSON.stringify(c))}catch{}
    return true
   }catch{return false}
  }
  const logistic=x=>1/(1+Math.exp(-x))
  function primary(samples,opponents,seed=732){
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

  function evaluate({samples,opponents,mean,expectedWins,simulations,season=2028}={}){
   if(season!==2028||!Number.isFinite(mean)||!Number.isFinite(expectedWins)||
      !Array.isArray(samples)||samples.length!==simulations||simulations<1000||
      !Array.isArray(opponents)||opponents.length!==15)return null
   const ids=opponents.map(p=>String(p?.id??''))
   if(ids.some(id=>!id||id==='2306')||new Set(ids).size!==15)return null
   if(!opponents.every(p=>Number.isFinite(p.margin)&&Math.abs(p.margin)<100)||
      !samples.every(x=>x&&Number.isFinite(x.margin)&&Math.abs(x.margin)<150&&Number.isFinite(x.wab)&&
       Number.isInteger(x.wins)&&x.wins>=0&&x.wins<=40&&x.wins-x.wab>=0&&x.wins-x.wab<=40))return null
   const r=primary(samples,opponents.map(p=>p.margin))
   if(Math.abs(r.wab-mean)>1e-7||Math.abs(r.wins-expectedWins)>1e-7)return null
   const [historical,total,allExtra]=r.scenarios.map(p=>100*p)
   const automatic=100*r.automatic
   return {model:'paired-season-2028',revision:model.revision,automatic,atLarge:total-automatic,
    total,historical,allExtra,ncaaOdds:total,odds:r.scenarios[1],nonnegativeWab:r.positive}
  }
  return {evaluate,refresh,get revision(){return model.revision}}
 }
 return {open}
})()
if(typeof module!=='undefined')module.exports=KStateBid
