'use strict';
const assert=require('node:assert/strict');
const V=require('./decision_v02.cjs'),D=require('./decision_data.cjs'),prior=require('./decision_v01.cjs');
function inverse(v,points){
 const j=Math.max(1,points.findIndex(([g])=>g>=v));
 const [lo,x]=points[j-1],[hi,y]=points[j];
 return x+(v-lo)*(y-x)/(hi-lo);
}
assert.equal(inverse(25,[[0,-.2],[50,.2],[100,.3]]),0);
assert.equal(V.combine({},'score'),55);
assert.equal(V.combine({drive:{n:4,score:80},pick:{n:4,score:80}},'score'),80);
assert.equal(V.combine({drive:{n:2,score:80},post:{n:6,score:40}},'score'),50);
assert.equal(V.personal({history:[{season:2027,k:90,a:100}]},{mu:.3,slope:1}),0);
function diagnostic(a,m,all=false){
 const early=new Map(V.score(a,m,D.first).map(p=>[p.key,p]));
 const loss={previous:0,pooled:0,proxy:0,riskTrial:0};
 let n=0,total=0;
 const counts=new Map(),tests=[];
 for(const k of all?D.roles:[null]){
  const rows=k?a.map(p=>({...p,reports:Object.fromEntries([D.first,D.last].map(d=>[d,{[k]:p.reports[d]?.[k]}]))})):a;
  prior.validate(rows,m.base,(p,role,w,y)=>{
   tests.push({p,k:role,w,y});
   counts.set(p.key,(counts.get(p.key)||0)+1);
  });
 }
 for(const {p,k,w:weight,y} of tests){
  const w=all?1/counts.get(p.key):weight;
  const r=early.get(p.key);
  // Invert the primary family's scale to compare on its original units.
  const points=m.base.points[k].map(([x,g])=>[g,x]);
  for(const field in loss)loss[field]+=w*(y-inverse(r[field],points))**2;
  total+=w;n++;
 }
 return {n,athletes:counts.size,rmse:Object.fromEntries(Object.entries(loss).map(([k,v])=>[k,Math.sqrt(v/total)]))};
}
if(process.argv[2]){
 const a=V.load(...process.argv.slice(2)),{model,players,summary}=V.run(a);
 assert.equal(players.length,5587);
 assert.deepEqual(V.score(a.slice().reverse(),JSON.parse(JSON.stringify(model))).reverse(),players);
 const reduced=a.filter(p=>Number(p.key.split(':')[0])%128<96).map(p=>({...p,reports:{[D.first]:p.reports[D.first]},logs:p.logs.filter(g=>g[0]<=D.first)}));
 assert.deepEqual(V.fit(reduced),model);
 for(const p of players){
  assert.equal(p.grade,null);
  if(!p.n)assert.equal(p.proxy,55);
  if(!p.actions.pick)assert.equal(p.pooled,p.proxy);
  if(p.families===1)assert.equal(p.pooled,p.previous);
 }
 const modified=a.map(p=>({...p,reports:{[D.last]:Object.fromEntries(Object.entries(p.reports[D.last]||{}).map(([k,r])=>[k,{...r,turnover:0,ppc:{}}]))}}));
 assert.deepEqual(V.score(modified,model).map(p=>p.proxy),players.map(p=>p.proxy));
 console.log(summary,diagnostic(a,model),diagnostic(a,model,true));
}
console.log('Decision v0.2 checks passed');
