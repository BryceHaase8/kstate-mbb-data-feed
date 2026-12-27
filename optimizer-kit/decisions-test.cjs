// Synthetic plumbing fixture only. No substitute production forecast.
const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict')
async function test(){
 const h=await require('./strategy/highs.js')()
 const scope=vm.createContext({optimize:require('./strategy/decision-engine')})
 for(const f of ['rotation','construction'])vm.runInContext(fs.readFileSync('strategy/'+f+'.js','utf8'),scope)
 class Worker{
  terminate(){}
  postMessage({rows,opts}){
   const t=scope.construct(h,rows,opts)
   this.onmessage({data:t?{t}:{error:'infeasible'}})
  }
 }
 const api=vm.runInNewContext(fs.readFileSync('strategy/decisions.js','utf8')+';RosterDecisions',{Worker,structuredClone})
 const rows=Array.from({length:10},(_,i)=>({id:i+':1',spots:[i%5+1],impact:1,lock:20,cost:100,returner:true}))
 let calls=0
 const config={rows,cap:1100,outside:50,project:()=>{calls++;return {wab:0}}}
 const s=api.session(config)
 const t=await s.range('0:1',[100,150,151],100,100)
 assert.equal(t.highestTested,150);assert.equal(t.steps[2].error,'infeasible')
 assert.equal(t.steps[1].left,0)
 await s.plan({offers:{'0:1':100},states:{'0:1':'must'}});assert.equal(calls,2)
 await assert.rejects(s.plan({miss:['1:1']}))
 rows[0]={...rows[0],lock:0,max:20,exit:25}
 rows.push({id:'11:1',cost:50,impact:2,max:20,spots:[1],uncertain:true,high:90})
 const q=api.session(config)
 const [a,b]=await q.retention()
 assert.equal(a.total,1025);assert.equal(b.total,1050)
 assert.equal((await q.marginal('0:1')).extraSpend,25)
 const stress=await q.stress()
 assert.deepEqual(Array.from(stress,x=>x.total),[1025,1050,1065,1050])
 assert.equal(q.supply(rows,{all:()=>true})[0].board.count,1)
 console.log('Decision fixtures passed')
}
test().catch(e=>{console.error(e);process.exitCode=1})
