const a=require('node:assert/strict'),{open,stats}=require('./marginal'),fixture=require('./fixture')
async function test(){
 const c=fixture(0),[p,q]=c.active
 p.split=[[1,30]];p.m=30;q.m=30;q.split=[[2,30]];q.spots=[2,1]
 for(const i of [2,3]){c.active[i].m=10;c.active[i].split[0][1]=10}
 c.active[4].lock=20
 c.board=[400,750,600,770,800,880,881,950].map((n,i)=>({...fixture(1).board[0],id:'x'+i,cost:n*1000,impact:[-1,1,.5,.3,1.2,0,2,4][i]}))
 c.board.push({...c.board[0],id:'wing',spots:[2]})
 const saves=[]
 const s=open({...c,flex:true,extra:[[{out:'a0',id:'x0'},{out:'a1',id:'wing'}]],saveCopy:d=>saves.push(d)})
 const v=()=>s.view('a0')
 await a.rejects(s.run(['a0'],{progress:()=>s.cancel()}),{name:'AbortError'})
 a.equal(v().overview.status,'cancelled')
 const partial=await s.salary('a0',v().choices.wab,[100000])
 a.equal(partial.status,'incomplete');a.equal(partial.premium,null)
 await s.run(['a0'])
 a.deepEqual(v().base.rows,c.active)
 const z=v(),o=z.overview
 a.equal(o.counts.verified,6);a.equal(o.counts.betterCheaper,4)
 a.equal(o.counts.unaffordable,2);a.equal(o.bestSavings,80000);a.equal(o.maxSavings,480000)
 a.deepEqual(z.frontier.map(id=>s.detail(id).plan.player),['x4','x1','x2','x0'])
 a.deepEqual(stats([4,1,3,2,null]),{n:4,min:1,q1:1.75,median:2.5,q3:3.25,max:4,mean:2.5})
 for(const b of c.board.filter(x=>x.spots.includes(1))){
  const plan=z.plans.find(r=>r.player===b.id),d=s.detail(plan.id)
  a.deepEqual(d.rows.slice(1),c.active.slice(1));a.deepEqual(d.rows[0].split,p.split)
  a.equal(plan.total,c.cap-p.cost+p.exit+b.cost);a.equal(d.committed,520000)
  if(plan.total<=c.cap)a.deepEqual(plan.metrics,c.project(d.rows.filter(x=>x.m)))
  else {a.equal(plan.metrics,null);a.throws(()=>s.save(plan.id,'bad'))}
 }
 a.equal(s.view('a4').overview.status,'protected')
 await s.run(['a0'],{mode:'flexible'});await s.run(['a0'],{mode:'package'})
 a.equal(s.view('a0','flexible').overview.counts.verified,1)
 a.equal(s.view('a0','package').plans[0].exit,40000)
 a.deepEqual(v(),z)
 s.save(o.best,'one');s.save(o.best,'two');a.notEqual(saves[0].id,saves[1].id)
 saves[0].rows.pop();a.equal(s.detail(o.best).rows.length,11)
 a.equal((await s.salary('a0',o.best,[500000])).status,'neither met')
 const positive=ps=>({wab:c.project(ps).wab+3})
 const t=open({...c,project:positive,sidebar:positive(c.active)})
 await t.run(['a0'])
 const r=await t.salary('a0',o.best,[800000,950000])
 a.equal(r.zero,900000);a.equal(r.match,null);a.equal(r.both,null)
 const u=await t.salary('a0',o.maxSavingsId,[800000,950000])
 a.equal(u.both,900000);a.equal(u.premium,0)
 let fresh=true
 const bad=open({...c,isCurrent:()=>fresh,board:[...c.board,...[{cost:null},{board:false},{eligible:false},{lock:1}].map((x,i)=>({...c.board[0],id:'y'+i,...x}))],project:ps=>ps[0].id==='x0'?null:c.project(ps)})
 await bad.run(['a0']);const w=bad.view('a0')
 a.equal(w.overview.counts.missing,1);a.equal(w.overview.counts.unresolved,1);a.equal(w.distributions.wab.n,5)
 fresh=false;a.throws(()=>bad.view('a0'))
 await a.rejects(open({...c,sidebar:{wab:0}}).run(),/mismatch/)
 const zc=fixture(10);zc.active[0].protected=true;const prot=open(zc);a.equal(prot.view("a0").overview.status,"protected")
 const jump=open({...c,project:(ps,f)=>({...c.project(ps),total:f.total}),sidebar:{...c.sidebar,total:c.cap}});await jump.run(["a0"]);await a.rejects(jump.salary("a0",o.best,[100000]),/Salary-sensitive/)
 const mixed=open({...c,board:[...c.board,{...c.board[0],id:"x0:2"}]});await mixed.run(["a0"]);a.equal(mixed.view("a0").plans.length,8)
 const tr=await t.salary("a0",o.best,[800000,950000],{limit:1,allowed:["a1"]});a.equal(tr.steps.at(-1).plan.rows.find(p=>p.id==="wing").m,30)
 const more=open({...c,flex:false});await more.run(["a0"],{max:2});a.equal(more.view("a0").overview.counts.pending,4);a.equal(more.view("a0","flexible").overview.status,"disabled")
 console.log(JSON.stringify({overview:o,distributions:z.distributions},null,2))
}
test().catch(e=>{console.error(e);process.exitCode=1})
