importScripts('highs.js','decision-engine.js','rotation.js','construction.js')
const solver=Module()
onmessage=async({data:{rows,opts}})=>{
 try{
  const t=construct(await solver,rows,opts)
  postMessage(t?{t}:{error:'infeasible'})
 }catch(e){postMessage({error:e.message})}
}
