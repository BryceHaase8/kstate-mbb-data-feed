'use strict';
const P=require('./post_v01.cjs');
const {sample,delta,loss,predict,held,start,anchor,end,sum}=require('./screening_v01.cjs');
const {teamInterval,corr}=require('./screening_review.cjs');
function feature(r,k){
 const t=r.reports.tracking;
 if(['to','ft'].includes(k))return [r.reports.all[k],r.n];
 if(!t)return [null,0];
 if(['deep','doubled','dribble'].includes(k))return [P.shares(r.reports)[k],t.n];
 if(k.endsWith('PPC'))return [t[k],t.n*t[k.slice(0,-3)]/100];
 return [t[k],t.n];
}
function review(a,panel,screens){
 const m=P.fit(a),p=P.score(a,m);
 const train=a.filter(r=>!held(r)),test=a.filter(held);
 const early=sample(train,start),dev=delta(early,anchor);
 const init={...m,mu:sum(early,r=>r.y)/sum(early,r=>r.n)};
 const scores={};
 for(const [date,model] of [[start,init],[anchor,m]]){
  const rows=delta(sample(test,date),end);
  const trial={};
  for(const k of ['to','ft','deep','doubled','dribble','rim','hook','jumper','foul','turnover','rimPPC','hookPPC','jumperPPC']){
   const data=dev.map(r=>feature(r,k)).filter(([v,n])=>Number.isFinite(v)&&n>0);
   const avg=sum(data,([v,n])=>v*n)/sum(data,([,n])=>n);
   const x=r=>{
    const [v,n]=feature(r,k);
    return Number.isFinite(v)&&n>0?(v-avg)*n/(n+m.k):0;
   };
   const slope=sum(dev,r=>r.w*x(r)*(r.target-predict(r,init)))/sum(dev,r=>r.w*x(r)**2);
   trial[k]=loss(rows,r=>predict(r,model)+slope*x(r));
  }
  scores[date]={interval:teamInterval(rows,model),players:rows.length,possessions:sum(rows,r=>r.w),raw:loss(rows,r=>r.y/r.n),
   prior:loss(rows,()=>model.mu),model:loss(rows,r=>predict(r,model)),trial};
 }
 const describe=rows=>{
  const g=rows.map(r=>r.grade).sort((a,b)=>a-b);
  return [g.length,...[0,.1,.5,.9,1].map(q=>g[Math.floor(q*(g.length-1))])];
 };
 const pool=p.filter(r=>r.n>=P.minimum),groups={},overlap={};
 for(const k of ['deep','dribble','doubled']){
  const threshold=k==='doubled'?.2:.5;
  const valid=pool.filter(r=>Number.isFinite(P.shares(r.context)[k]));
  groups[k]=[true,false].map(flag=>describe(valid.filter(r=>(P.shares(r.context)[k]>=threshold)===flag)));
 }
 if(panel&&screens){
  const map=new Map(screens.map(r=>[r.key,r]));
  for(const k of ['screen','finishing','mid','pressure','making']){
   const get=r=>k==='screen'?map.get(r.key):panel[r.key][k];
   const rows=pool.filter(r=>k==='screen'?get(r).n>=30:get(r).exposure>0);
   overlap[k]=[rows.length,corr(rows,r=>r.grade,r=>get(r).grade)];
  }
 }
 const future=delta(sample(a,anchor),end);
 scores.allForward={players:future.length,possessions:sum(future,r=>r.w),raw:loss(future,r=>r.y/r.n),
  prior:loss(future,()=>m.mu),model:loss(future,r=>predict(r,m)),interval:teamInterval(future,m)};
 return {scores,groups,overlap,full:describe(p),regular:describe(pool),
  limited:describe(p.filter(r=>r.n&&r.n<P.minimum)),missing:p.filter(r=>!r.n).length,
  trackingOnly:p.filter(r=>!r.n&&r.context.tracking).length,tiny:describe(p.filter(r=>r.n&&r.n<=3))};
}
module.exports={review};
if(require.main===module){
 const [root,syn]=process.argv.slice(2),S=require('./screening_v01.cjs'),s=S.load(root,syn);
 const panel=require('./synergy_panel.cjs').panel(require('./synergy_pass_data.cjs').load(root,syn));
 console.dir(review(P.load(root,syn),require('./synergy_pass.cjs').run(panel).players,S.score(s,S.fit(s))),{depth:5});
}
