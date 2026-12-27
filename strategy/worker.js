importScripts('highs.js','engine.js','rotation.js','construction.js')
const ready=Module()
onmessage=async({data:{rows,opts,stress}})=>{
try{
 const h=await ready,run=(players,o=opts)=>optimize(h,players,o)
 const t=construct(h,rows,opts)
 if(!t)return postMessage({error:'No complete rotation under these requirements.'})
 postMessage({t})
 if(!stress||opts.goals)return
 const tests=[]
 for(const p of t.picks.filter(x=>!x.lock)){
 const q=run(rows.filter(x=>x.id!==p.id))
 tests.push([p.name,q?.em,q?.picks.filter(x=>!t.picks.some(y=>x.id===y.id)).map(x=>x.name).join(', ')])
 postMessage({tests})
 }
 const trials=[]
 let seed=71
 const rand=()=>((seed=seed*16807%2147483647)/2147483647)
 for(let i=0;i<20;i++){
 const q=run(rows.filter(p=>p.lock||rand()>.25).map(p=>p.lock||p.manual?p:{...p,cost:Math.round(p.cost*(1+rand()*.2))}))
 trials.push(q?.em??null)
 postMessage({trials})
 }
}catch(e){postMessage({error:e.message})}
}
