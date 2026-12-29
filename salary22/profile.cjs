// Private replay builder. Run locally from work/ with archived assets. Never publish generated script.
const fs=require('fs')
const src=fs.readFileSync('production/verify/app.js','utf8').split('\n')
const parts=[[308,323],[406,466],[8497,8569],[8703,8884],[8906,8915]].map(([i,j])=>src.slice(i-1,j).join('\n')).join('\n')
const data=JSON.parse(fs.readFileSync('bidAudit/fixture.json'))
fs.writeFileSync('sal22/local.js',`globalThis.profile=async data=>{
const fx=${JSON.stringify(data)}
const DailyRotation={data:{teams:fx.teams}},clamp=(x,a,b)=>Math.max(a,Math.min(b,x))
${parts}
const now=()=>performance.now(),ctx=monteCarloSeasonContext(Object.values(fx.teams).find(t=>t.rank===51))
const opp=[12,197,2116,2132,2305,239,248,252,254,2628,2641,277,38,66,9].map(id=>({id,margin:fx.teams[id].adjO-fx.teams[id].adjD}))
const engine=KStateBid.open(),times=[]
function project(ps){
 const t=now(),rng=seededRandom(17327),samples=[],inputs=ps.map((p,i)=>({minutes:p.m,sd:fx.inputs[i].sd,o:p.impact,d:0}))
 let mean=0,expectedWins=0
 for(let i=0;i<10000;i++){
  const c=sampledRosterImpactComponents(inputs,rng),e=teamEnvironmentAdjEmSwing(rng)
  const rating={adjO:110+5*c.offense+e*.58,adjD:102-5*c.defense-e*.42}
  const x=simulateSeasonForRating(rating,rng,null,ctx)
  samples.push({wins:x.wins,wab:x.wab,margin:rating.adjO-rating.adjD})
  mean+=x.wab/10000;expectedWins+=x.wins/10000
 }
 const u=now(),bid=engine.evaluate({samples,opponents:opp,mean,expectedWins,simulations:10000})
 times.push({schedule:u-t,bid:now()-u})
 return {wab:mean,odds:bid.odds,wins:expectedWins}
}
const sidebar=project(data.active.filter(x=>x.m)),s=KStateSalary.open({...data,sidebar,project})
let last=now(),gap=0,first=null,t=now()
const interval=setInterval(()=>{gap=Math.max(gap,now()-last);last=now()},10)
await s.search('a0',2000000,{max:3,progress:()=>{first??=now()-t}})
const total=now()-t
await new Promise(r=>setTimeout(r,25));clearInterval(interval)
return {first,total,gap,times,counts:s.counts()}
}`)
const script=fs.readFileSync('sal22/local.js','utf8')
const code=['transport','bid'].map(x=>fs.readFileSync('sal22/'+x+'.js','utf8')).join(';\n')+';\nSalaryTransport.attach(async()=>{'+script.slice(script.indexOf('const fx='),script.indexOf('const sidebar='))+';return project})'
fs.writeFileSync('sal22/local.js',script.replace('return {first,total,gap,times,counts:s.counts()}',`
const sync=times.slice()
const url=URL.createObjectURL(new Blob([${JSON.stringify(code)}],{type:'text/javascript'}))
let prev=now(),maxGap=0,firstOff=null
const timer=setInterval(()=>{maxGap=Math.max(maxGap,now()-prev);prev=now()},10)
const begin=now()
const link=SalaryTransport.connect(new Worker(url),{},data.snapshot,data.isCurrent)
const workerSession=KStateSalary.open({...data,sidebar,project:link.project})
const r=await workerSession.search('a0',2000000,{max:3,progress:()=>{firstOff??=now()-begin}})
const workerMs=now()-begin
if(JSON.stringify(r.results)!==JSON.stringify(s.view('a0',2000000).results))throw Error('Worker mismatch')
await new Promise(ok=>setTimeout(ok,25));clearInterval(timer);link.close();URL.revokeObjectURL(url)
const legacy=KStateNegotiation.open({...data,project,sidebar,limit:1,flex:false})
const l=now()
const old=await legacy.range('a0',Array.from({length:19},(_,i)=>1200000+i*100000),{maxScores:3})
return {first,total,gap,times:sync,counts:s.counts(),worker:{firstOff,workerMs,maxGap},oldCapped:{ms:now()-l,stats:old.stats}}
`))
