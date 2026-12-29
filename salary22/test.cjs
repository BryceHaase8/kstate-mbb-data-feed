const a=require('node:assert/strict'),fixture=require('./fixture'),{open}=require('./salary')
async function test(){
 const c=fixture(45),saved=[],original=structuredClone(c.active)
 let current=true,projections=0
 const s=open({...c,saveCopy:d=>saved.push(d),isCurrent:()=>current,project:(ps,f)=>{projections++;return c.project(ps,f)}})
 const id='a0',ask=2000000
 a.equal(s.quote(id,1500000).total,11000000)
 a.deepEqual(s.detail(id,1500000).rows,c.active)
 a.equal(s.detail("b1",100000).committed,s.detail("b1",200000).committed-100000)
 a.equal(s.quote(id,1200000).freed,300000)
 a.equal(s.quote(id,1200000).available,300000)
 a.equal(s.quote(id,ask).required,500000)
 a.equal(s.quote(id,ask).maximum,1500000)
 a.deepEqual(s.detail(id,ask).metrics,c.sidebar)
 a.equal(s.table(id,ask,[1200000]).length,3)
 a.equal(s.view(id,ask).status,'not requested')
 await a.rejects(s.search(id,1200000),/explicitly/)
 a.equal(projections,0)
 a.throws(()=>s.save(id,ask,null,'bad'))
 const h=await s.search(id,5000000)
 a.equal(h.coverage.funded,0);a.equal(projections,0)
 await a.rejects(s.search(id,ask,{progress:()=>s.cancel()}),{name:'AbortError'})
 const first=s.view(id,ask)
 a.equal(first.coverage.verified,1);a.equal(first.status,'partial')
 await s.search(id,ask,{max:10000})
 const v=s.view(id,ask,{all:true})
 const direct=[]
 for(const o of c.active.slice(1,10))for(const b of c.board){
  if(!o.split.every(([j])=>b.spots.includes(j)))continue
  const savings=o.cost-b.cost-o.exit
  if(savings<500000)continue
  direct.push(o.id+'/'+b.id)
 }
 a.deepEqual(v.results.map(x=>x.out+'/'+x.in).sort(),direct.sort())
 for(const r of v.results){
  const d=s.detail(id,ask,r.id)
  a.equal(d.committed,1000000);a.equal(d.left,r.savings-500000);a(d.left>=0)
  a.equal(d.rows[0].cost,ask);a.equal(d.rows[0].m,30)
  a.deepEqual(d.rows.filter(x=>![id,r.in].includes(x.id)),c.active.filter(x=>![id,r.out].includes(x.id)))
  a.deepEqual(d.rows.find(x=>x.id===r.in).split,c.active.find(x=>x.id===r.out).split)
  a.deepEqual(d.metrics,c.project(d.rows.filter(x=>x.m)))
  a.equal(r.odds,d.metrics.odds)
 }
 a.equal(v.results[0].id,v.best)
 a.equal(v.results.find(x=>x.id===v.greatest).savings,Math.max(...v.results.map(r=>r.savings)))
 const old=projections
 s.table(id,2100000)
 await s.search(id,2100000)
 a.equal(projections,old)
 a.deepEqual(c.active,original)
 s.save(id,ask,v.best,'copy one');s.save(id,ask,v.best,'copy two')
 a.notEqual(saved[0].id,saved[1].id)
 saved[0].rows.length=0;a.equal(s.detail(id,ask,v.best).rows.length,12)
 a.throws(()=>s.save(id,5000000,v.best,'unfunded'))
 await s.search(id,1200000,{upgrade:true,max:1000})
 a(s.view(id,1200000,{all:true}).results.some(x=>x.additionalSpend>0))
 a.deepEqual(s.detail(id,1200000).metrics,c.sidebar)
 current=false;a.throws(()=>s.view(id,ask));a.throws(()=>s.save(id,ask,v.best,'stale'))
 const protectedConfig=fixture(45)
 ;['lock','protected','roleLocked','salaryLocked','verifiedCommitment'].forEach((k,i)=>protectedConfig.active[i+1][k]=true)
 protectedConfig.active[6].financial='agreed'
 protectedConfig.board[0].eligible=false;protectedConfig.board[1].available=false
 const r=open({...protectedConfig,reserve:100000})
 a.equal(r.quote(id,ask).maximum,1400000)
 a.throws(()=>r.quote('a1',2000000))
 for(const mode of ['direct','flexible']){
  await r.search(id,ask,{mode,max:999})
  for(const x of r.view(id,ask,{mode,all:true}).results){
   a(['a7','a8','a9'].includes(x.out));a(!['new0','new1'].includes(x.in))
   a(x.left>=100000);a(x.shift?.id!==id)
  }
 }
 const limited=open({...c,allowed:["a2"]});a((await limited.search(id,ask)).results.every(x=>x.out==="a2"));a(limited.table(id,1500000).length>=3)
 const w=open(c),m=w.marginal()
 await m.run(c.active.slice(1,10).map(x=>x.id))
 const warm=await w.search(id,ask)
 a.equal(w.counts().projections,0);a.equal(warm.coverage.verified,direct.length)
 const revised=fixture(45)
 revised.board[0].cost=1750000;revised.active[1].exit=2000000
 const fresh=open({...revised,snapshot:'different-price-access-feed'})
 const freshView=await fresh.search(id,ask)
 a(fresh.counts().projections>0);a(freshView.results.every(x=>x.out!=='a1'&&x.in!=='new0'))
 const sensitive=open({...c,project:(ps,f)=>({...c.project(ps),wab:f.total===c.cap?c.sidebar.wab:10})})
 await a.rejects(sensitive.search(id,ask),/invariance/)
 await a.rejects(open({...c,sidebar:{wab:0}}).search(id,ask),/mismatch/)
 const missing=open({...c,project:ps=>ps.some(p=>p.id.startsWith('new'))?null:c.project(ps)})
 const empty=await missing.search(id,ask,{max:1000})
 a.equal(empty.status,'missing');a.equal(empty.results.length,0)
 console.log('Passed exhaustive direct fixture:',direct.length,'funded transactions; quote, cache, save, cancellation, locks, stale-data and missing-projection checks passed')
}
test().catch(e=>{console.error(e);process.exitCode=1})
