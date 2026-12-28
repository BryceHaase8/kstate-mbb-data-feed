function fixture(n=624){
 const active=Array.from({length:12},(_,i)=>{
  const j=i%5+1
  return {id:'a'+i,split:i<10?[[j,20]]:[],spots:[j,j%5+1],m:i<10?20:0,cost:i<10?1000000:250000,
   manual:true,returner:i%2===0,financial:i<4?'negotiating':'agreed',recruiting:i<3?'priority':i===3?'committed':'unknown',
   exit:50000,impact:0}
 })
 active[6].lock=20
 const board=Array.from({length:n},(_,i)=>({id:'b'+i,board:true,eligible:true,spots:[i%5+1],
   cost:400000+i%19*40000,impact:(i%13-5)/5,availability:'likely'}))
 function project(rows){
  if(rows.reduce((s,p)=>s+p.m,0)!==200)throw Error('Incomplete')
  const wab=-1+rows.reduce((s,p)=>s+p.impact,0)
  return {wab,odds:.3+wab/25,adjO:110+wab,adjD:100-wab,rank:88,construction:[{label:'Test',minutes:20+wab,grade:60}]}
 }
 return {active,board,cap:11000000,outside:500000,project,sidebar:project(active),snapshot:'test',isCurrent:()=>true,modelVersion:'synthetic',accessVersion:'mock'}
}
if(typeof module!=='undefined')module.exports=fixture
