// Conditional paired stresses only. Never passed into selection or the official bid model.
const Performance30=(()=>{
 function evaluate(result,{group,scale,seed='v3',pairs=32,common=0}){
  if(result.status!=='verified'||!Number.isInteger(pairs)||pairs<1||pairs>512||!(common>=0&&common<=1))throw Error('Invalid performance case')
  const rows=result.rows.filter(p=>p.m)
  const sign=(id,j)=>{
   let x=2166136261
   for(const c of JSON.stringify([seed,id,j]))x=Math.imul(x^c.charCodeAt(0),16777619)
   x=Math.imul(x^(x>>>16),0x7feb352d);x=Math.imul(x^(x>>>15),0x846ca68b)
   return x<0?-1:1
  }
  const weights=rows.map(p=>{
   const g=group[p.id],s=scale[g]
   if(!Number.isFinite(s)||s<0||!['returning','incoming'].includes(g))throw Error('Unknown performance assumption')
   return {id:p.id,g,w:s*p.m/40}
  })
  const swings=[]
  for(let j=0;j<pairs;j++){
   const shock=weights.reduce((a,p)=>a+p.w*(Math.sqrt(common)*sign(null,j)+Math.sqrt(1-common)*sign(p.id,j)),0)
   swings.push(shock,-shock)
  }
  const rms=Math.sqrt((1-common)*weights.reduce((a,p)=>a+p.w*p.w,0)+common*weights.reduce((a,p)=>a+p.w,0)**2)
  return {unit:'rotation-weighted Impact stress, not WAB',scale,common,rms,swings,
   incomingMinutes:weights.filter(p=>p.g==='incoming').reduce((n,p)=>n+rows.find(r=>r.id===p.id).m,0)}
 }
 return {evaluate}
})()
if(typeof module!=='undefined')module.exports=Performance30
