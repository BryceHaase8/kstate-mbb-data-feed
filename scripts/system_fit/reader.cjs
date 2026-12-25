function readFit(feed,grades){
 const ids=Object.keys(grades.grades)
 if(feed.version!==5||feed.season!==2027||grades.season!==2027||feed.through!==grades.through||feed.fields.join(',')!=='systemFit,efficiency'||feed.count!==ids.length||Object.keys(feed.players).length!==ids.length)throw Error('Incompatible Fit snapshot')
 const result=new Map()
 for(const id of ids){
  const values=feed.players[id]
  if(!Array.isArray(values)||values.length!==2||!Number.isInteger(values[0])||!values.every(x=>Number.isFinite(x)&&x>=0&&x<=100))throw Error('Invalid Fit row')
  result.set(id,{fit:values[0],Efficiency:values[1]})
 }
 return result
}
if(typeof module!=='undefined')module.exports=readFit
