const a=require('node:assert/strict'),R=require('./recruiting'),P=require('./performance')
function fixture(){
 const ids=['r0','r1','r2','r3','r4','r5']
 const active=Array.from({length:10},(_,i)=>({id:'r'+i,m:20,split:[[i%5+1,20]],cost:([150,50,95,125,200,45][i]??102.5)*10000,impact:i/5,protected:i>=6,agreed:i===6,exit:i===0?50000:0}))
 active.push({id:'bench',m:0,split:[],cost:250000})
 const board=Array.from({length:624},(_,i)=>({id:'t'+i,board:true,eligible:true,availability:'likely',spots:[i%5+1],max:30,cost:500000+(i*13%17)*50000,impact:(i*29%101)/20}))
 const extra=Object.fromEntries([...active,...board].map(p=>[p.id,p.m?50000:p.m===0?0:150000]))
 const heads=[1,2,3,4,5].map(j=>board.filter(p=>p.spots.includes(j)).sort((a,b)=>b.impact-a.impact||a.id.localeCompare(b.id))[0].id)
 const markets=R.markets({preferred:heads,extra,misses:heads,restricted:board.filter(p=>p.impact>4).map(p=>p.id)})
 const project=rows=>({wab:rows.reduce((n,p)=>n+p.impact*p.m/40,0)-7,odds:.33,rank:82})
 return {active,board,ids,markets,cap:11000000,project,snapshot:'test',isCurrent:()=>true}
}
async function run(){
 const c=fixture(),plans=R.retention(c.ids),s=R.open(c),start=performance.now()
 a.equal(plans.length,64);a.equal(R.retention(c.ids,['r0']).length,32)
 a.equal(s.finance(plans[0])[0].budget,6600000);a.equal(s.counts().calls,0)
 let first
 a.equal(await s.run(plans,{limit:12,progress:r=>{if(r.metrics)first??=performance.now()-start}}),false)
 const initial=performance.now()-start
 a.equal(s.counts().calls,12)
 a.equal(await s.run(plans,{limit:1000}),true)
 const elapsed=performance.now()-start,views=plans.map(s.view)
 a.equal(views.length,64)
 for(const v of views)for(const r of v.cases){
  if(!r.metrics){a.ok(['unfilled','short'].includes(r.status));continue}
  a.equal(r.rows.reduce((n,p)=>n+p.cost,0)+r.exit+r.left,c.cap)
  a.equal(new Set(r.rows.map(p=>p.id)).size,11)
  a.equal(r.rows[6].cost,1025000)
  a.equal(r.rows.at(-1).cost,250000)
  a.deepEqual(r.metrics,c.project(r.rows.filter(x=>x.m)))
  a.ok(v.plan.keep.every(id=>r.rows.some(p=>p.id===id)))
 }
 const pairs=R.matched(views,'r0');a.equal(pairs.pairs.length,80)
 a.ok(R.frontier(views).length)
 const group=Object.fromEntries([...c.active,...c.board].map(p=>[p.id,c.ids.includes(p.id)?'returning':'incoming']))
 const examples=Array.from({length:7},(_,n)=>{
  const v=views.find(v=>v.plan.keep.length===n),r=v.cases[0]
  const stress=incoming=>{
   if(!r.metrics)return null
   const options={group,scale:{returning:1,incoming}}
   const x=P.evaluate(r,options);a.deepEqual(x,P.evaluate(r,options));a.equal(x.swings.reduce((x,y)=>x+y),0)
   return x.rms
  }
  return {core:v.plan.keep,complete:v.complete,total:v.total,zero:v.zero,median:v.median,worst:v.worst,equal:stress(1),wider:stress(1.5)}
 })
 const base=R.open({...c,markets:c.markets.slice(0,1)})
 const t=performance.now();await base.run(plans,{limit:100});const single=performance.now()-t
 a.deepEqual(plans.map(p=>base.view(p).cases[0]),views.map(v=>v.cases[0]))
 const b={wab:7.5,odds:.991,rank:4};a.deepEqual(R.compare(views[0],b).upside,b)
 const options={...c,markets:[{id:'normal'},{id:'lost',deny:['t1']}]}
 let live=true
 const u=R.open({...options,isCurrent:()=>live}),p={out:['r1'],offer:{id:'r0',cost:2000000}}
 a.equal(u.depth(p,0)[0].funded,0)
 const q={out:['r4'],offer:p.offer}
 await a.rejects(u.run([q],{progress:()=>u.cancel()}),{name:'AbortError'})
 a.equal(u.view(q).complete,1)
 await u.run([q]);a.equal(u.counts().calls,1)
 a.equal(u.view(q).cases[0].rows[0].cost,2000000)
 a.ok(u.view(q).cases[0].left>=0)
 a.equal(R.alternatives(u,[q,q],0)[0].targets.length,1)
 a.throws(()=>u.seed([],b,'bad'));a.throws(()=>u.finance({out:['r6']}))
 live=false;a.throws(()=>u.view(q))
 const w=R.open({...options,board:[{...c.board[1],spots:[1,2]}]})
 const plan={out:['r0','r1']};await w.run([plan]);a.equal(w.view(plan).complete,0)
 console.log(JSON.stringify({single,one:base.counts(),first,initial,elapsed,all:s.counts(),examples},null,2))
}
run().catch(e=>{console.error(e);process.exitCode=1})
