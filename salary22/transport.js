// Optional dedicated worker transport. Host supplies the exact, unchanged evaluator.
const SalaryTransport=(()=>{
 function attach(initialize){
  let evaluate,version
  self.onmessage=async({data:{seq,snapshot,inputs,rows,funds}})=>{
   try{
    if(seq===0){
     if(evaluate)throw Error('One immutable snapshot per worker')
     version=snapshot;evaluate=await initialize(inputs)
     if(typeof evaluate!=='function')throw Error('Missing worker evaluator')
     self.postMessage({seq,snapshot});return
    }
    if(version!==snapshot||!evaluate)throw Error('Incompatible worker')
    self.postMessage({seq,snapshot,result:await evaluate(rows,funds)})
   }catch(e){self.postMessage({seq,snapshot,error:String(e.message)})}
  }
 }
 function connect(worker,inputs,snapshot,isCurrent){
  const pending=new Map()
  let seq=0,closed=false
  function close(reason=new DOMException('Cancelled','AbortError')){
   closed=true;worker.terminate()
   for(const x of pending.values())x.reject(reason)
   pending.clear()
  }
  worker.onerror=worker.onmessageerror=()=>close(Error('Projection worker failed'))
  worker.onmessage=({data})=>{
   if(closed)return
   if(data.snapshot!==snapshot||!isCurrent(snapshot))return close()
   const h=pending.get(data.seq)
   if(!h)return
   pending.delete(data.seq)
   if(data.error)h.reject(Error(data.error))
   else h.resolve(data.result)
  }
  function request(body){
   if(closed||!isCurrent(snapshot))return Promise.reject(new DOMException('Stale','AbortError'))
   const id=seq++
   return new Promise((resolve,reject)=>{
    pending.set(id,{resolve,reject})
    try{worker.postMessage({...body,snapshot,seq:id})}
    catch(err){pending.delete(id);reject(err)}
   })
  }
  const ready=request({inputs});ready.catch(()=>{})
  return {ready,project:async(rows,funds)=>{await ready;return request({rows,funds})},close:()=>close()}
 }
 return {attach,connect}
})()
