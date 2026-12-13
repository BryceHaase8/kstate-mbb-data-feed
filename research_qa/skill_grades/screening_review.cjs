'use strict';
const V=require('./screening_v01.cjs');
const {sample,delta,loss,predict,held,start,anchor,end,sum}=V;
const mean=(a,f)=>sum(a,f)/a.length;
function corr(a,x,y){
 const u=mean(a,x),v=mean(a,y);
 return sum(a,r=>(x(r)-u)*(y(r)-v))/Math.sqrt(sum(a,r=>(x(r)-u)**2)*sum(a,r=>(y(r)-v)**2));
}
function teamInterval(rows,m){
 const teams=new Map();
 for(const r of rows){
  const t=teams.get(r.p.team)??[0,0,0];
  t[0]+=r.w;t[1]+=r.w*(predict(r,m)-r.target)**2;t[2]+=r.w*(m.mu-r.target)**2;
  teams.set(r.p.team,t);
 }
 const a=[...teams.values()];let seed=1313;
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
function review(a,off,panel){
 const m=V.fit(a),p=V.score(a,m);
 const train=a.filter(r=>!held(r)),test=a.filter(held);
 const early=sample(train,start),dev=delta(early,anchor);
 const init={...m,mu:sum(early,r=>r.y)/sum(early,r=>r.n)};
 const scores={};
 for(const [date,model] of [[start,init],[anchor,m]]){
  const rows=delta(sample(test,date),end);
  const trial={};
  // Fit one additional signal at a time on development residuals.
  for(const k of ['roll','pop','terminal','touch','pass','turnover','rim','three','passPPC']){
   const feature=(r,b)=>{
    if(['roll','pop','terminal'].includes(k)){
     const t=r.reports[k];
     return t?t.n*(t.ppc-b.mu)/(t.n+b.k):0;
    }
    const t=k==='passPPC'?r.reports.roll:r.reports.all;
    if(t?.[k]==null)return 0;
    const n=t.n*(({rim:t.rimFreq,three:t.threeFreq,passPPC:t.pass})[k]??100)/100;
    return n*t[k]/(n+b.k);
   };
   const avg=sum(dev,r=>r.w*feature(r,init))/sum(dev,r=>r.w);
   const x=(r,b)=>feature(r,b)-avg;
   const slope=sum(dev,r=>r.w*x(r,init)*(r.target-predict(r,init)))/sum(dev,r=>r.w*x(r,init)**2);
   trial[k]=loss(rows,r=>predict(r,model)+slope*x(r,model));
  }
  scores[date]={interval:teamInterval(rows,model),players:rows.length,picks:sum(rows,r=>r.w),raw:loss(rows,r=>r.y/r.n),
   prior:loss(rows,()=>model.mu),model:loss(rows,r=>predict(r,model)),trial};
 }
 const describe=rows=>{
  const g=rows.map(r=>r.grade).sort((a,b)=>a-b);
  return [g.length,...[0,.1,.5,.9,1].map(q=>g[Math.floor(q*(g.length-1))])];
 };
 const pool=p.filter(r=>r.n>=30),groups={},overlap={};
 for(const k of ['roll','pop'])groups[k]=describe(pool.filter(r=>r.context[k]?.n>r.n/2));
 if(off&&panel){
  const map=new Map(off.map(r=>[r.key,r]));
  for(const k of ['off','finishing','threat','pressure']){
   const get=r=>k==='off'?map.get(r.key):panel[r.key][k];
   const rows=pool.filter(r=>k==='off'?!get(r).limited:get(r)?.exposure>0);
   if(rows.length)overlap[k]=[rows.length,corr(rows,r=>r.grade,r=>get(r).grade)];
  }
 }
 return {scores,groups,overlap,full:describe(p),regular:describe(pool),limited:describe(p.filter(r=>r.n&&r.n<30)),
  missing:p.filter(r=>!r.n).length,tiny:describe(p.filter(r=>r.n&&r.n<=5))};
}
module.exports={review,teamInterval,corr};
if(require.main===module){
 const [root,syn]=process.argv.slice(2),O=require('./off_ball_v02.cjs'),a=O.load(root,syn);
 const panel=require('./synergy_panel.cjs').panel(require('./synergy_pass_data.cjs').load(root,syn));
 console.dir(review(V.load(root,syn),O.score(a,O.fit(a)),require('./synergy_pass.cjs').run(panel).players),{depth:5});
}
