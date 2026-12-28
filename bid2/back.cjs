const fs=require('fs'),assert=require('node:assert/strict'),shadow=require('../bidAudit/shadow.cjs')
const d=require('../r15.json'),src=fs.readFileSync('production/verify/app.js','utf8').split('\n')
const fixture=require("../bidAudit/fixture.json");d.teams=Object.fromEntries(Object.entries(fixture.teams).map(([k,t])=>[k,[t.adjO-d.avg,d.avg-t.adjD]]))
const ranks=Object.entries(d.teams).filter(([k])=>k!=='2306').map(([k,[o,b]])=>({k,adjO:d.avg+o,adjD:d.avg-b,m:o+b})).sort((a,b)=>b.m-a.m)
const DailyRotation={data:{teams:Object.fromEntries(ranks.map(x=>[x.k,x]))}}
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x))
const parts=[[308,323],[406,466],[8497,8569],[8703,8884],[8906,8915]].map(([i,j])=>src.slice(i-1,j).join('\n')).join('\n')
const {sim,seed,context,noise,partsFn,swing}=eval(parts+'\n;({sim:simulateSeasonForRating,seed:seededRandom,context:monteCarloSeasonContext,noise:normalSample,partsFn:sampledRosterImpactComponents,swing:teamEnvironmentAdjEmSwing})')
const {py,role,wp,old}=eval(parts+'\n'+src.slice(8313,8324).join('\n')+'\n;({py:pythByScheduleSiteForTeam,role:pythForSiteRole,wp:fastScheduleWinProbability,old:rosterBidEstimate})')
const conf=require('../bidAudit/fit.json'),data=require('./local.json')
const logistic=z=>1/(1+Math.exp(-z))
const rating=([o,d1])=>({adjO:d.avg+o,adjD:d.avg-d1})
const sum=a=>a.reduce((x,y)=>x+y,0)
for(const [i,t] of data.entries()){
 const rng=seed(17327+i),samples=[],inputs=fixture.inputs.map(p=>({...p,o:0,d:0}))
 const ctx={opponentPyth:{}},bubble=py(rating(t.bubble))
 t.slate=t.games.map(([r,v],k)=>{
 const site=['A','N','H'][v+1];ctx.opponentPyth[k+'|'+site]=role(rating(r),['home','N','road'][v+1])
 return [k,site]})
 const threshold=sum(t.slate.map(([k,s])=>wp(bubble,k,s,ctx)))
 const team=rating(t.team)
 for(let j=0;j<4096;j++){
 const c=partsFn(inputs,rng),e=swing(rng),adjO=team.adjO+5*c.offense+e*.58,adjD=team.adjD-5*c.defense-e*.42
 const probs=py({adjO,adjD})
 let wins=0
 for(const [k,s] of t.slate)wins+=+(rng()<wp(probs,k,s,ctx))
 samples.push({wins,wab:wins-threshold,margin:adjO-adjD})
 }
 const [[a,b],[h,k],[u,v]]=t.coefs,m=sum(t.team),auto=logistic(a+b*m)
 t.old=auto+(1-auto)*logistic(h+k*m)
 t.wab=sum(samples.map(x=>x.wab))/samples.length
 t.sos=sum(t.games.map(x=>sum(x[0])))/t.games.length
 Object.assign(conf,{intercept:u,slope:v,game:t.game})
 t.next=t.b12?shadow(samples,t.opp).scenarios[0]:auto+(1-auto)*sum(samples.map(x=>logistic(u+v*x.wab)))/samples.length
}
console.log(old(9.63))
fs.writeFileSync('odds/scored.json',JSON.stringify(data))
