'use strict';
const V=require('./perimeter_v01.cjs');
const {sum,end}=require('./screening_v01.cjs');
// Fixed-scale diagnostic. Never replace an official score with an omitted-feature score.
function diagnostics(a,m,date=end){
 const scored=V.score(a,m,date);
 const alternatives=Object.keys(m.beta).filter(k=>m.beta[k]>0).map(k=>
  [k,V.score(a,{...m,beta:{...m.beta,[k]:0}},date)]);
 return scored.map((p,i)=>{
  const without=Object.fromEntries(alternatives.map(([k,alt])=>[k,alt[i].grade]));
  const sensitive=Object.keys(without).filter(k=>Math.abs(without[k]-p.grade)>=10);
  return {...p,without,sensitive,validation:'descriptive_only'};
 });
}
function split(rows){
 const teams=new Map();
 for(const r of rows){
  const t=teams.get(r.p.team)??[0,0,0,0,0,0];
  const j=r.grade<45?0:r.grade>=65?2:4;
  t[j]+=r.w;t[j+1]+=r.w*r.target;teams.set(r.p.team,t);
 }
 const a=[...teams.values()],pair=a.filter(t=>t[0]&&t[2]);
 // Weight within-team contrasts by harmonic exposure to both bands.
 const w=t=>t[0]*t[2]/(t[0]+t[2]);
 const within=sum(pair,t=>w(t)*(t[3]/t[2]-t[1]/t[0]))/sum(pair,w);
 let seed=1515;
 const boot=Array.from({length:3000},()=>{
  const counts=[0,0,0,0];
  for(let i=0;i<a.length;i++){
   seed=seed*16807%2147483647;
   const t=a[Math.floor(a.length*seed/2147483647)];
   for(let j=0;j<4;j++)counts[j]+=t[j];
  }
  return counts[3]/counts[2]-counts[1]/counts[0];
 }).sort((a,b)=>a-b);
 return {chances:sum(rows,r=>r.w),rates:[0,4,2].map(j=>sum(a,t=>t[j+1])/sum(a,t=>t[j])),
  highMinusLow95:[boot[74],boot[2924]],pairedTeams:pair.length,within};
}
function check(a,m,date){
 const before=V.score(a,m,end),after=diagnostics(a,m,date),out={};
 for(const k of V.roles){
  const rows=a.map((p,i)=>({grade:before[i].grade,c:{drive:before[i].context[k]},
   p:{team:p.team,reports:{[date]:{drive:p.reports[date]?.[k]}}}}));
  out[k]=split(V.future(rows,date));
 }
 const regular=after.filter(p=>p.n>=20),high=regular.filter(p=>p.grade>=75);
 const stats=rows=>[rows.length,rows.filter(p=>p.sensitive.length).length,rows.filter(p=>p.sensitive.includes('screen')).length];
 return {out,regular:stats(regular),high:stats(high)};
}
module.exports={diagnostics,check};
