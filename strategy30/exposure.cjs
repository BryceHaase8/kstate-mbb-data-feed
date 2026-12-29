const a=require('node:assert/strict'),R=require('./recruiting'),P=require('./performance')
const fixture=Function('R','function fixture'+require('fs').readFileSync('test.cjs','utf8').split('function fixture')[1].split('async function run')[0]+';return fixture')(R)
;(async()=>{
 const c=fixture(),s=R.open(c),plans=R.retention(c.ids)
 const group=Object.fromEntries([...c.active,...c.board].map(p=>[p.id,c.ids.includes(p.id)?'returning':'incoming']))
 await s.run([plans[0],plans.at(-1)])
 const out=[]
 for(const p of [plans[0],plans.at(-1)]){
  const r=s.view(p).cases[0],before=structuredClone(r)
  for(const common of [0,0.25])for(const incoming of [1,1.5]){
   const options={group,scale:{incoming,returning:1},pairs:512,common}
   const v=P.evaluate(r,options)
   a.equal(v.swings.reduce((a,b)=>a+b),0)
   a.ok(Math.max(...v.swings)>0&&Math.min(...v.swings)<0)
   a.deepEqual(before,r)
   out.push({retained:p.keep.length,common,incoming,returning:1,incomingMinutes:v.incomingMinutes,rms:v.rms})
  }
 }
 a.ok(out[1].rms>out[5].rms)
 a.throws(()=>P.evaluate({status:'pending'},{}))
 console.log(JSON.stringify(out,null,2))
})()
