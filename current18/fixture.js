function fixture(n=624){
 const active=Array.from({length:10},(_,i)=>({id:'a'+i,cost:900000,exit:20000,split:[[1+i%5,20]],m:20,spots:[1+i%5,1+(i+1)%5],impact:0}))
 active.push({id:'bench',m:0,impact:0,split:[],cost:250000})
 const board=Array.from({length:n},(_,i)=>({id:'b'+i,cost:500000+i%13*50000,availability:'likely',board:true,eligible:true,spots:[1+i%5],impact:(i%17-8)/5}))
 const project=ps=>{const wab=-2.91+ps.reduce((s,p)=>s+p.impact,0)
  return {wab,adjO:110+wab,adjD:100-wab,rank:90,odds:.25,adjEM:10+2*wab,construction:[{label:'Rim',minutes:20+wab}]}}
 return {active,board,cap:9500000,outside:250000,project,sidebar:project(active),snapshot:'fixture',isCurrent:()=>true}
}
if(typeof module!=='undefined')module.exports=fixture
