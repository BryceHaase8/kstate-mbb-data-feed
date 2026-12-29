const Analyze31=(()=>{
 const R=typeof module==='undefined'?Retention31:require('./retention31')
 function create(config,{benchmark,stopBenchmark=()=>{},progress=()=>{},width=2,batch=12}){
  const s=R.open(config),snapshot=config.snapshot,current=config.isCurrent
  let generation=0,running=false,bench=null,done=false
  function check(g){
   if(g!==generation||!current(snapshot))throw new DOMException('Cancelled','AbortError')
  }
  function stop(){generation++;s.cancel();stopBenchmark()}
  async function start(){
   if(running)throw Error('Already running')
   running=true
   const g=generation
   try{
    check(g)
    async function stage(label,options){
     let complete=false
     while(!complete){
      check(g)
      complete=await s.run({...options,width,limit:batch,progress:counts=>{check(g);progress({label,counts})}})
      check(g)
      progress({label,counts:s.counts(),leaders:s.leaders(width)})
      await new Promise(r=>setTimeout(r,0))
     }
    }
    const theory=done?Promise.resolve():Promise.resolve().then(()=>{check(g);return benchmark()}).then(result=>{
     check(g);bench=structuredClone(result);done=true;progress({label:'benchmark',bench:structuredClone(bench)})
    }).catch(error=>{if(g===generation&&current(snapshot))progress({label:'benchmark unavailable',message:error.message})})
    await stage('selection',{phase:'select'})
    await stage('independent check',{phase:'check'})
    await stage('priorities',{ids:s.panel(),phase:'select'})
    await theory;check(g)
    return {leaders:s.leaders(width),benchmark:structuredClone(bench),counts:s.counts()}
   }catch(e){if(g===generation)stop();throw e}finally{running=false}
  }
  return {start,stop,session:s}
 }
 return {create}
})()
if(typeof module!=='undefined')module.exports=Analyze31
