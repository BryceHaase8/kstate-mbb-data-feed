const fs=require('fs'),assert=require('node:assert/strict'),shadow=require('./shadow.cjs')
const d=require('../r15.json'),src=fs.readFileSync('production/verify/app.js','utf8').split('\n')
const fixture=require("./fixture.json");d.teams=Object.fromEntries(Object.entries(fixture.teams).map(([k,t])=>[k,[t.adjO-d.avg,d.avg-t.adjD]]))
const ranks=Object.entries(d.teams).filter(([k])=>k!=='2306').map(([k,[o,b]])=>({k,adjO:d.avg+o,adjD:d.avg-b,m:o+b})).sort((a,b)=>b.m-a.m)
const DailyRotation={data:{teams:Object.fromEntries(ranks.map(x=>[x.k,x]))}}
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x))
const parts=[[308,323],[406,466],[8497,8569],[8703,8884],[8906,8915]].map(([i,j])=>src.slice(i-1,j).join('\n')).join('\n')
const {sim,seed,context,noise,partsFn,swing}=eval(parts+'\n;({sim:simulateSeasonForRating,seed:seededRandom,context:monteCarloSeasonContext,noise:normalSample,partsFn:sampledRosterImpactComponents,swing:teamEnvironmentAdjEmSwing})')
const ctx=context(Object.values(fixture.teams).find(t=>t.rank===51))
const opp=[12,197,2116,2132,2305,239,248,252,254,2628,2641,277,38,66,9].map(k=>DailyRotation.data.teams[k].m)
function test(rank,m,o,sd){
 const inputs=fixture.inputs.map(p=>({...p,o:0,d:0}));const rng=seed(17327),samples=[]
 for(let i=0;i<10000;i++){
  const c=partsFn(inputs,rng),e=swing(rng)
  const rating={adjO:o+5*c.offense+e*.58,adjD:o-m-5*c.defense-e*.42}
  const season=sim(rating,rng,ranks[50],ctx)
  samples.push({...season,margin:rating.adjO-rating.adjD})
 }
 const r=shadow(samples,opp)
 assert(r.scenarios.every((p,i)=>p>=r.automatic&&p<=1&&(!i||p>=r.scenarios[i-1])))
 console.log([rank,m,o,o-m,sd,r.wins,r.wab,r.positive*100,r.automatic*100,...r.scenarios.map(p=>100*p)].map(x=>x.toFixed(2)).join(','))
}
const sd=Math.sqrt(1.6**2+fixture.inputs.reduce((v,p)=>v+(p.minutes*p.sd/40)**2,0))
for(const rank of [20,40,60,80,90,100,120]){
 const m=(ranks[rank-2].m+ranks[rank-1].m)/2
 test(rank,m,d.avg+m/2,sd)
}
test(90,9.634473401188636,d.avg+6.270100938857839,sd)
