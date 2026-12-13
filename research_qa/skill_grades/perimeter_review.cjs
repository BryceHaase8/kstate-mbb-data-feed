'use strict';
const V=require('./perimeter_v01.cjs');
const {held,start,anchor,end,sum}=require('./screening_v01.cjs');
const {corr}=require('./screening_review.cjs');
function interval(rows,base,model){
 const teams=new Map();
 for(const r of rows){
  const t=teams.get(r.p.team)??[0,0,0];
  t[0]+=r.w;t[1]+=r.w*(model(r)-r.target)**2;t[2]+=r.w*(base(r)-r.target)**2;
  teams.set(r.p.team,t);
 }
 const a=[...teams.values()];let seed=1515;
 const draws=Array.from({length:2000},()=>{
  let w=0,y=0,z=0;
  for(let i=0;i<a.length;i++){
   seed=seed*16807%2147483647;
   const t=a[Math.floor(a.length*seed/2147483647)];w+=t[0];y+=t[1];z+=t[2];
  }
  return Math.sqrt(y/w)-Math.sqrt(z/w);
 }).sort((a,b)=>a-b);
 return [draws[49],draws[1949]];
}
function review(a){
 const m=V.fit(a),p=V.score(a,m),checks={};
 const early=V.train(a),dev=V.future(V.features(V.sample(a.filter(r=>!held(r)),start),early.mu,m.k),anchor);
 const slope=sum(dev,r=>r.w*r.x.ppc*(early.mu.drive.y-r.target))/sum(dev,r=>r.w*r.x.ppc**2);
 for(const [date,subset] of [[start,true],[anchor,true],[anchor,false]]){
  const mu=date===start?early.mu:m.mu;
  const rows=V.future(V.features(V.sample(a,date),mu,m.k).filter(r=>!subset||held(r.p)),end);
  const base=r=>mu.drive.y-r.x.team,model=r=>base(r)-V.value(r,m);
  checks[date+(subset?' held':' all')]={players:rows.length,chances:sum(rows,r=>r.w),
   national:V.loss(rows,()=>mu.drive.y),ppc:V.loss(rows,r=>mu.drive.y-slope*r.x.ppc),
   team:V.loss(rows,base),drive:V.loss(rows,r=>base(r)-r.x.drive),
   model:V.loss(rows,model),interval:interval(rows,base,model)};
 }
 const describe=b=>{
  const g=b.map(r=>r.grade).sort((a,b)=>a-b);
  return [g.length,...[0,.1,.5,.9,1].map(q=>g[Math.floor(q*(g.length-1))])];
 };
 const regular=p.filter(r=>r.n>=20),both=regular.filter(r=>r.context.guard&&r.context.wing);
 const groups={};
 for(const k of ['observed','limited','support_only','population'])groups[k]=describe(p.filter(r=>r.evidence===k));
 for(const k of ['guard','wing'])groups[k]=describe(both.filter(r=>r.context[k].n>r.context[k==='guard'?'wing':'guard'].n));
 return {checks,groups,all:describe(p),drives:sum(p,r=>r.n),active:Object.keys(m.beta).filter(k=>m.beta[k]>0),
  teamCorrelation:corr(regular,r=>r.grade,r=>r.teamBaseline),volumeCorrelation:corr(regular,r=>r.grade,r=>r.n)};
}
module.exports={review,interval};
if(require.main===module)console.dir(review(V.load(...process.argv.slice(2))),{depth:5});
