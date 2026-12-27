const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs')
const context=vm.createContext({optimize:require('./strategy/engine')})
for(const f of ['rotation','construction'])vm.runInContext(fs.readFileSync(__dirname+'/strategy/'+f+'.js','utf8'),context)
const rows=Array.from({length:10},(_,i)=>({id:i+':1',spots:[1+i%5],lock:20,split:[[1+i%5,20]],impact:1,cost:100,skills:{position:['Guard','Guard','Wing','Forward','Big'][i%5],create:65,Playmaking:70,Decisions:60,Shooting:65,press:70,per:65,rim:70,Possession:50,Efficiency:50}}))
const opts={count:10,budget:1100,goals:{lead:40,decisions:40,three:40,four:40,pressure:40,perimeter:40,rim:40,possession:40,efficiency:40}}
require('./strategy/highs.js')().then(h=>{
 const run=()=>context.construct(h,rows,opts)
 const t=run()
 assert.equal(t.em,5)
 assert.equal(t.spend,1000)
 assert.deepEqual({...t.coverage},opts.goals)
 assert.equal(run().em,t.em)
 rows[0].cost+=100
 assert.equal(run().em,t.em)
 opts.budget-=1
 assert.equal(run(),null)
 opts.budget+=1
 rows[0].skills.Efficiency=null
 assert(run().warning)
 rows[0].id='1:2'
 assert.throws(run,/Duplicate/)
 console.log('Fixture passed')
})
