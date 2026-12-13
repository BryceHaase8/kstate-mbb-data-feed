'use strict';
// Each observation keeps its own denominator. Never pool overlapping reports.
module.exports=function signals({box,splits},reports,s,families,compatible){
 const making={},pressure={},finishing={},threat={},mid={},shooting={};
 function put(out,name,value,n){
  if(Number.isFinite(value)&&n>0)out[name]={value,n};
 }
 for(const g in families)if([2,3].some(v=>s.context[v][g]?.length))
  put(making,g,s.alone[g].value-s.previousEstimate,s.attempts);
 function split(out,name,v,metric){
  const b=box[v],t=splits[name+'/'+v];
  if(!compatible(b,t))return;
  if(metric==='share')put(out,name,t.a/b.a,b.a);
  else put(out,name,t.k/t.a,t.a);
 }
 for(const name of ['Off the Dribble','Off of Movement','Unassisted','0+ Feet','Off Screen','P&R Ball Handler'])
  split(threat,name,3,'share');
 for(const name of ['Spot Up','Hand Off','Off Screen','P&R Ball Handler','Transition','Unassisted'])
  split(shooting,name,3,'conversion');
 for(const name of ['Cut','Offensive Rebounds','P&R Roll Man']){
  split(pressure,name,2,'share');
  split(finishing,name,2,'conversion');
 }
 for(const name of ['Off the Dribble','Off of Movement'])split(mid,name,2,'conversion');
 function rate(out,name,label,field,ppc=false){
  const r=reports[name],freq=r?.[field+' Freq'];
  if(!Number.isFinite(freq)||freq<0||freq>100)return;
  // Rounded frequency is only a reliability proxy for PPC, never an event count.
  if(ppc)put(out,label,r[field+' PPC'],r.n*freq/100);
  else put(out,label,freq/100,r.n);
 }
 for(const name of ['All Drives','Left Drives','Right Drives','Drive Starts Catch','Drive Starts Iso','Drive Starts Two Man','All PnR','Screen and Roll','Post 12 or Less']){
  const field=name==='Screen and Roll'?'Screener FGA At Rim':
   name==='Post 12 or Less'?'Ball Handler FGA Layup/Dunk':'Ball Handler FGA At Rim';
  rate(pressure,name,name,field);
  rate(finishing,name,name,field,true);
 }
 rate(pressure,'All Drives','Drive foul','Foul');
 rate(mid,'All Drives','Floater','Ball Handler FGA Floater',true);
 rate(mid,'Post 12 or Less','Hook','Ball Handler FGA Hook',true);
 return {making,pressure,finishing,threat,mid,shooting};
};
