'use strict';
const I=require('./interior_v01.cjs'),V=require('./perimeter_v01.cjs');
const {end,sum,held}=require('./screening_v01.cjs');
const {interval}=require('./perimeter_review.cjs'),{corr}=require('./screening_review.cjs');
function review(a,cut=end,date=I.latest.through){
 const m=I.fit(a),rows=I.features(I.sample(a,cut),m),p=I.score(a,m,date);
 const checks={};
 for(const k of ['post','big']){
  const t=I.future(rows,date,k);
  const base=r=>r.parts[k].baseline,model=r=>k==='post'?I.forecast(r.parts.post,m):r.parts.big.expected;
  const test=t.filter(r=>held(r.p));
  const sorted=t.slice().sort((a,b)=>a.parts[k].z-b.parts[k].z);
  const tail=high=>{
   const q=Math.floor(sorted.length/5),g=high?sorted.slice(-q):sorted.slice(0,q);
   const points=r=>{
    const old=r.parts[k],b=r.p.reports[date].drive;
    return Math.round(b.n*b.ppc)-Math.round(old.n*old.ppc);
   };
   const valid=g.filter(r=>r.parts[k].ppc!=null&&r.p.reports[date].drive.ppc!=null&&points(r)>=0&&points(r)<=4*r.w);
   return [sum(g,r=>r.w),sum(g,r=>r.target*r.w)/sum(g,r=>r.w),sum(valid,points)/sum(valid,r=>r.w)];
  };
  checks[k]={players:t.length,chances:sum(t,r=>r.w),national:V.loss(t,()=>m.actions[k].mu),team:V.loss(t,base),
   model:V.loss(t,model),vsTeam:interval(t,base,model),held:[test.length,V.loss(test,base),V.loss(test,model)],
   bottom:tail(false),top:tail(true)};
  if(k==='post'){
   const trial=r=>base(r)-sum(Object.keys(m.beta),j=>m.beta[j]*r.x[j]);
   const regular=t.filter(r=>r.parts.post.n>=10);
   checks[k].regular=[regular.length,sum(regular,r=>r.w),V.loss(regular,base),V.loss(regular,model)];
   checks[k].uncalibrated=V.loss(t,r=>r.parts.post.expected);
   checks[k].heldTrial=V.loss(test,trial);
   checks[k].trial=V.loss(t,trial);
   checks[k].active=Object.keys(m.beta).filter(j=>m.beta[j]>0);
   checks[k].bigOnly=V.loss(t,r=>base(r)-r.x.big*Math.sqrt(m.actions.post.individual));
  }
 }
 const regular=p.filter(r=>r.n>=10),both=regular.filter(r=>r.parts.big?.n>=10);
 const describe=rows=>{
  const g=rows.map(r=>r.grade).sort((a,b)=>a-b);
  return [g.length,...[0,.1,.5,.9,1].map(q=>g[Math.floor(q*(g.length-1))])];
 };
 return {checks,all:describe(p),regular:describe(regular),limited:describe(p.filter(r=>r.n&&r.n<10)),
  missing:p.filter(r=>!r.n).length,bigOnly:p.filter(r=>!r.n&&r.parts.big).length,
  volume:corr(regular,r=>r.n,r=>r.grade),bigOverlap:[both.length,corr(both,r=>r.bigMatchupGrade,r=>r.grade)]};
}
module.exports={review};
if(require.main===module){
 const [root,syn,pin,through]=process.argv.slice(2);
 if(pin||through){
  if(!/^[0-9a-f]{40}$/.test(pin)||!/^\d{4}-\d\d-\d\d$/.test(through)||through<=I.latest.through)throw Error('Invalid later snapshot');
  const versions=[...require('./perimeter_data.cjs').snapshots,I.latest,{pin,through}];
  console.dir(review(I.load(root,syn,versions),I.latest.through,through),{depth:5});
 }else console.dir(review(I.load(root,syn)),{depth:5});
}
