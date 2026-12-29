const R=require('./retention31'),f=require('./fixture')()
;(async()=>{
 const s=R.open(f);await s.run({ids:['[]'],limit:100})
 const r=s.detail('[]',0)
 const out={label:'Synthetic listed-condition audit only',exit:r.exit,total:r.total,left:r.left,metrics:r.metrics,rows:r.rows.map(({id,m,split,cost,impact})=>({id,m,split,cost,impact,contribution:m?impact*m/40:0}))}
 console.log(JSON.stringify(out,null,2))
})()
