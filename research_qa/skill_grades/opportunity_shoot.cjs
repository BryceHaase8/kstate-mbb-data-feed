// Incremental prior correction in probability units. No private fitted values saved.
'use strict';
const base=require('./espn_shooting_research.cjs');
function fit(rows,roster){
 const {by}=base.prepare(rows,roster),{shoot}=base.train(by);
 const pairs=base.pairs(by).filter(r=>r.t.a>0);
 const pool=pairs.filter(r=>r.t.season===2024).map(r=>r.prev);
 const total=k=>pool.reduce((a,r)=>a+r[k],0);
 const rate=total('a')/total('m'),share=total('a')/total('fga');
 function evidence(ls,year){
  const e=base.evidence(ls,year,shoot.decay);
  const scarcity=(a,expected)=>Math.min(0,Math.log((a+10)/(expected+10)));
  const x=(scarcity(e.a,rate*e.m)+scarcity(e.a,share*e.fga))/2;
  return {x:x*shoot.k/(shoot.k+e.a),p:base.predict(e,shoot),e};
 }
 const panel=pairs.map(r=>({...evidence(r.ls,r.year),t:r.t,transfer:r.transfer}));
 const train=panel.filter(r=>r.t.season<=2025);
 const slope=Math.max(0,train.reduce((a,{x,p,t})=>a+x*(t.k-t.a*p),0)/train.reduce((a,r)=>a+r.t.a*r.x**2,0));
 const delta=r=>Math.max(-.08,0.5*slope*r.x)*r.e.m/(r.e.m+100);
 function adjustment(key){
  const [id,team]=key.split(':');
  const ls=(by.get(id)||[]).filter(r=>r.season<2027||r.team===team);
  return delta(evidence(ls,2027));
 }
 function test(){
  const tests=panel.filter(r=>r.t.season===2026);
  for(const [label,group] of Object.entries({all:tests,low:tests.filter(r=>r.e.m>=400&&40*r.e.a<r.e.m),transfer:tests.filter(r=>r.transfer),small:tests.filter(r=>r.e.m<250)})){
   const sum=f=>group.reduce((a,r)=>a+f(r),0),n=sum(r=>r.t.a);
   const loss=d=>sum(r=>r.t.a*(r.t.k/r.t.a-r.p-d*delta(r))**2)/n;
   console.log(label,group.length,n,...[sum(r=>r.t.k)/n,sum(r=>r.t.a*r.p)/n,sum(r=>r.t.a*(r.p+delta(r)))/n,100*(1-loss(1)/loss(0))].map(v=>v.toFixed(4)));
  }
 }
 return {adjustment,test};
}
module.exports={fit};
if(require.main===module){
 const fs=require('fs'),{parseCSV}=require('./extract.cjs');
 fit(parseCSV(fs.readFileSync(process.argv[2],'utf8')),JSON.parse(fs.readFileSync(process.argv[3]))).test();
}
