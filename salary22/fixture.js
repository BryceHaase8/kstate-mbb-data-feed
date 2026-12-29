function fixture(n=624){
 const active=Array.from({length:10},(_,i)=>{
  const j=i%5+1,m=i===0?30:i===1?10:20
  return {id:'a'+i,impact:i*.1,cost:i===0?1500000:950000,exit:50000,spots:[j,j%5+1],split:[[j,m]],m}
 })
 active.push({id:'b1',cost:200000,split:[],m:0},{id:'b2',cost:250000,split:[],m:0})
 const board=Array.from({length:n},(_,i)=>({id:'new'+i,eligible:true,board:true,availability:'likely',spots:[i%5+1],
  cost:200000+(i%17)*50000,impact:(i%37)/10}))
 const project=ps=>{
  const w=ps.reduce((s,p)=>s+p.m*p.impact,0)/100-2
  return {wab:w,odds:.35+w*.05,rank:Math.round(80-w*10),adjO:110+w,adjD:100,construction:[{label:'Test',minutes:30}],skills:{Test:51}}
 }
 return {cap:11000000,active,board,project,sidebar:project(active.filter(p=>p.m)),outside:500000,snapshot:'fixture-2028-rev2',isCurrent:()=>true}
}
if(typeof module!=='undefined')module.exports=fixture
