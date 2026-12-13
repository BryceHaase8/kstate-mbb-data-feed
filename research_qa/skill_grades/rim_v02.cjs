'use strict';
const assert=require('node:assert/strict');
const F=require('./finishing_v01.cjs'),P=require('./rim_pressure_v01.cjs');
const {observer}=require('./rim_context.cjs'),{grade}=require('./shooting_grades_v02.cjs');
const sum=a=>a.reduce((s,x)=>s+x,0);
const dot=(a,b)=>sum(a.map((v,i)=>v*b[i]));
const link=(z,f)=>f?1/(1+Math.exp(-z)):Math.exp(z);
const exposure=(x,f)=>f?x.a:x.min/40;
function features(p,x,m){
 const h=p.history;
 if(m.f){
  const history=(h.k-h.a*m.avg)/(h.a+m.half);
  // Fit separate conversion and dunk-mix terms. Unclassified shots supply no mix signal.
  const extra=m.mix?((x.dunks||0)-m.share*(x.known||0)):0;
  const centered=(x.k-m.mu*x.a)/(x.a+m.w);
  return [1,history,centered,...(m.mix?[extra/(x.a+m.w)]:[])];
 }
 const rate=(s,k,c,w)=>(40*s[k]-c*s.min)/(s.min+w);
 const rim=(40*x.rim+m.mu*m.w)/(x.min+m.w);
 return [1,Math.log(rim/m.mu),rate(h,'fga',m.two,200),rate(h,'fta',m.ft,200),
   rate(x,'fta',m.ft,m.w),x.rim===0?x.min/(x.min+m.w):0];
}
const predict=(p,x,m)=>link(dot(features(p,x,m),m.b),m.f);
function fit(rows,m){
 const {f}=m;
 const data=rows.filter(p=>exposure(p.target,f)>0).map(p=>[features(p,p.source,m),p.target]);
 const b=data[0][0].map(()=>0);
 for(let i=0;i<40;i++){
  const A=b.map(()=>Array(b.length+1).fill(0));
  for(const [a,y] of data){
   const q=link(dot(a,b),f),n=exposure(y,f),v=n*q*(f?1-q:1);
   for(let j=0;j<b.length;j++){
    for(let k=0;k<b.length;k++)A[j][k]+=v*a[j]*a[k];
    A[j][b.length]+=a[j]*((f?y.k:y.rim)-n*q);
   }
  }
  const step=P.solve(A);
  step.forEach((v,j)=>b[j]+=v);
  if(Math.max(...step.map(Math.abs))<1e-8)return {...m,b};
 }
 throw Error('Convergence failed');
}
const score=(y,q,f)=>f?y.k*(1-q)**2+(y.a-y.k)*q*q:P.loss(y,q);
function train(rows,base,f,mix=false){
 const data=rows.map(p=>({...p,source:f?p.first:p.start,target:f?p.second:p.middle}));
 const inner=data.filter(p=>+p.id%128<72),valid=data.filter(p=>+p.id%128>=72&&exposure(p.target,f));
 const candidates=(f?[4,10,20,40,80]:[10,25,50,100,200]).map(w=>{
  const spec={...base,f,mix,w};
  const m=fit(inner,spec);
  return {spec,loss:sum(valid.map(p=>score(p.target,predict(p,p.source,m),f)))};
 });
 const best=candidates.sort((a,b)=>a.loss-b.loss)[0];
 return fit(data,best.spec);
}
function compare(rows,models,f){
 const n=sum(rows.map(p=>exposure(p.late,f))),out={players:rows.length,exposure:n};
 const losses={};
 for(const [key,fn] of Object.entries(models)){
  const q=rows.map(p=>fn(p,p.early));
  const residual=rows.map((p,i)=>q[i]*exposure(p.late,f)-(f?p.late.k:p.late.rim));
  const errors=rows.map((p,i)=>score(p.late,q[i],f));
  losses[key]=errors;
  out[key]={loss:sum(errors)/(f?n:rows.length),bias:sum(residual)/n,mae:sum(residual.map(Math.abs))/n};
 }
 const l=rows.length;
 for(const k of Object.keys(models).filter(k=>k!=='candidate')){
  const d=losses.candidate.map((v,i)=>v-losses[k][i]);
  const delta=sum(d)/(f?n:l);
  const se=Math.sqrt(l/(l-1)*sum(d.map((v,i)=>(v-delta*(f?rows[i].late.a:1))**2)))/(f?n:l);
  out[k].difference95=[delta-1.96*se,delta+1.96*se];
 }
 return out;
}
// Preserve reference athletes and knot definitions while updating forecast units.
function reference(rows,f,m){
 const values=rows.filter(p=>f?p.early.a>=10:p.early.min>=50)
  .map(p=>predict(p,p.early,m)).sort((a,b)=>a-b);
 const points=[[0,0],...[[.05,20],[.25,40],[.5,55],[.75,70],[.9,85],[.97,95],[.995,99]]
  .map(([q,g])=>[values[Math.floor(q*(values.length-1))],g])];
 points.push([Math.min(f?1:Infinity,2*points.at(-1)[0]-points.at(-2)[0]),100]);
 for(let i=1;i<points.length;i++)assert.ok(points[i][0]>points[i-1][0]);
 return {points,n:values.length};
}
function run(root,syn,capture={}){
 const o=observer(root,capture.onRim),input=P.load(root,syn,{...o,matched:capture.matched}),context=o.finish(),old=P.run(input);
 const result={stats:context.stats,profiles:old.players.length};
 const players=old.players.map((p,i)=>{
  const h=context.people[i];
  assert.deepEqual([p.id,p.teamId],[h.id,h.teamId]);
  return {id:p.id,teamId:p.teamId,team:p.team,name:p.name,onBall:p.onBall,offBall:p.offBall,
    rimTypes:h.mix,assistedMakeShare:p.finishing.assistIdShareOfMakes,
    matchedMinutes:p.minutes,matchedRim:p.attempts,rim:p.finishing.rim,
    pressureEvidence:p.evidence,finishingEvidence:p.finishing.evidence,
    previous:{pressure:p.pressure,finishing:p.finishing.grade}};
 });
 for(const f of [true,false]){
  const key=f?'finishing':'pressure',rows=f?context.people:input.people;
  const subset=rows.filter(p=>+p.id%128<96),test=rows.filter(p=>+p.id%128>=96&&exposure(p.late,f));
  const eligible=f?subset.filter(p=>p.early.a):subset;
  const base=f?F.fit(eligible,true):P.select(subset,true,true);
  const scale=f?F.scaleFrom(eligible,base):P.anchors(subset,base);
  const spec=f?{...base,share:sum(eligible.map(p=>p.early.dunks))/sum(eligible.map(p=>p.early.known))}:{...base,mu:base.rim};
  const m=train(subset,spec,f,f);
  const models={previous:f?((p,x)=>F.estimate(x,p.history,base).probability):((p,x)=>P.forecast(p,x,base)),
    candidate:(p,x)=>predict(p,x,m)};
  if(f){
   const plain=train(subset,spec,true,false);
   models.noMix=(p,x)=>predict(p,x,plain);
  }
  const changes=[],updated=reference(eligible,f,m);
  capture.fitted?.(key,rows,m,updated);
  assert.equal(updated.n,scale.n);
  rows.forEach((p,i)=>{
   const x=p.all,r=players[i],v=models.candidate(p,x);
   assert.equal(grade(models.previous(p,x),scale),r.previous[key]);
   const g=grade(v,updated);
   assert.ok(Number.isFinite(v)&&Number.isInteger(g)&&g>=0&&g<=100);
   r[key]={grade:g,oldScaleGrade:grade(v,scale),forecast:v,limitedEvidence:f?x.a<10:x.min<50};
   if(f){
    // Same conversion evidence with reference dunk mix. Sensitivity only.
    r[key].referenceMixGrade=grade(predict(p,{...x,known:0,dunks:0},m),updated);
   }
   changes.push(g-r.previous[key]);
  });
  const grades=players.map(p=>p[key].grade).sort((a,b)=>a-b);
  const rank=players.slice().sort((a,b)=>a[key].forecast-b[key].forecast);
  for(let i=0,j;i<rank.length;i=j){
   j=i+1;while(j<rank.length&&rank[j][key].forecast===rank[i][key].forecast)j++;
   for(let k=i;k<j;k++)rank[k][key].nationalPercentile=Math.round(50*(i+j)/rank.length);
  }
  result[key]={reference:updated.n,oldScaleHigh:players.filter(p=>p[key].oldScaleGrade>=90).length,validation:compare(test,models,f),sparse:compare(test.filter(p=>f?!p.early.a:p.early.min&&!p.early.rim),models,f),
   distribution:[0,.1,.25,.5,.75,.9,1].map(q=>grades[Math.floor(q*(grades.length-1))]),
   up:changes.filter(x=>x>0).length,down:changes.filter(x=>x<0).length,avgAbs:sum(changes.map(Math.abs))/changes.length,
   high:grades.filter(g=>g>=90).length,highSparse:players.filter(p=>p[key].grade>=90&&(f?(p.rim?.a??0)<10:p.matchedMinutes<50)).length,
   highNoExposure:players.filter(p=>p[key].grade>=90&&(f?!p.rim?.a:!p.matchedMinutes)).length};
 }
 const delta=players.map(p=>p.finishing.grade-p.finishing.referenceMixGrade);
 result.mix={up:delta.filter(x=>x>0).length,down:delta.filter(x=>x<0).length};
 result.maxRate=Math.max(...players.map(p=>p.pressure.forecast));
 return {players,summary:result};
}
module.exports={run,features,fit,predict};
if(require.main===module)console.log(JSON.stringify(run(...process.argv.slice(2)).summary,null,2));
