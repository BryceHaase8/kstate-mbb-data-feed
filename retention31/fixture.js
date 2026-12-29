function fixture31(){
 const fixed=Array.from({length:4},(_,i)=>({id:'a'+i,m:20,split:[[i+1,20]],impact:1,cost:1025000,protected:true}))
 fixed.push({id:'bench',cost:250000,m:0,split:[]})
 const slots=[1,2,3,4,5,5].map((j,i)=>({id:'s'+i,m:20,split:[[j,20]]}))
 const returners=[150,50,95,125,200,45,70,85,110].map((v,i)=>({id:'r'+i,cost:10000*v,target:20,home:'s'+i,impact:(i*7%9)/2,eligible:true,spots:[1,2,3,4,5],max:30}))
 const board=Array.from({length:624},(_,i)=>({id:'b'+i,eligible:true,board:true,availability:'likely',spots:[i%5+1],max:30,cost:500000+i*13%17*50000,impact:i*29%101/20}))
 return {fixed,slots,returners,board,cap:11000000,snapshot:'demo',isCurrent:()=>true,project:ps=>({wab:ps.reduce((s,p)=>s+p.m*p.impact/40,0)-10,odds:.45,rank:75})}
}
if(typeof module!=='undefined')module.exports=fixture31
