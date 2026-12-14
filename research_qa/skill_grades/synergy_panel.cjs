'use strict';
const assert=require('node:assert/strict');
const {key,families}=require('./shot_context_data.cjs');
const A=require('./shot_making_v01.cjs'),B=require('./shot_making_v02.cjs');
const G=require('./shooting_grades_v02.cjs'),R=require('./rim_v02.cjs');
const fold=p=>Math.floor((+p.id%128)/32);
const count=shots=>({a:shots.length,k:shots.reduce((n,s)=>n+s.made,0)});
const zones=['Short Paint','Midrange'];
const pairs=p=>zones.map(z=>count(p.filter(s=>s.zone===z)));
function totals(log){
 const t={minutes:0,fga:0,three_pm:0,three_pa:0,ftm:0,fta:0};
 for(const [,min,,a,k3,a3,kf,af] of log){
  t.minutes+=min;t.fga+=a;t.three_pm+=k3;t.three_pa+=a3;t.ftm+=kf;t.fta+=af;
 }
 return t;
}
function freezePanel(x){
 const {people,views}=x.data,base=A.fitNational(people);
 A.score(people,base);
 return {base,context:B.fit(people,views.at(-1),base).models,models:x.models};
}
function panel(x,frozen=null){
 const {people,views}=x.data,base=frozen?.base??A.fitNational(people);
 A.score(people,base);
 const {mid,pressure,finishing}=frozen?.models??x.models;
 assert.equal(mid.fit.m.context,0);
 const {scale}=require('./shooting_grades_v01.cjs').gradeRun(x.rows,x.roster,require('./espn_shooting_research.cjs'));
 const scales={making:base.points,pressure:pressure.scale,finishing:finishing.scale,mid:mid.fit.scale,
  shooting:G.tailScale(scale.shoot,1),threat:G.tailScale(scale.threat)};
 const rows=[];
 for(const v of frozen?views.slice(-1):views){
  const cut=v.test?v.through:'9999',past=([d])=>d<=cut,future=([d])=>d===v.test;
  const ps=people.map(p=>({...p,shots:p.shots.filter(s=>s.date<=cut)}));
  const sm=B.score(ps,v,base,frozen?.context??B.fit(ps,v,base).models);
  const season=x.rows.filter(r=>+r.season<2027),pbp=[],syn=[];
  const mids=ps.map(p=>{
   const k=key(p),id={season:2027,athlete_id:p.id,team_id:p.teamId};
   const log=(x.log[k]||[]).filter(past),t=totals(log);
   if(log.length)season.push({...id,...t});
   const three=p.shots.filter(s=>s.value===3),z={};
   for(const name of ['Corner 3','Above Break 3','Deep 3']){
    const {a,k}=count(three.filter(s=>s.zone===name));z[name]={attempts:a,makes:k};
   }
   pbp.push({...id,shots:{three_pa:three.length,three_pm:count(three).k,zones:z}});
   for(const report of require('./shooting_grades_v04.cjs').REPORTS){
    const b=x.reports[v.pin][k]?.[report.split('/').pop().slice(0,-4)]?.three;
    if(b)syn.push({...id,report,shooting:{three:b}});
   }
   const h=mid.h[k];
   return {...p,...h,all:[...pairs(p.shots),{a:h.history.a+t.fta,k:h.history.k+t.ftm}],
    cells:[{},{},{}],types:{},hasShots:!!p.shots.length};
  });
  const ms=require('./midrange_v02.cjs').score(mids,mid.fit);
  const th=new Map(require('./shooting_grades_v05.cjs').run(v.test?season:x.rows,x.roster,pbp,syn).players.map(r=>[key(r),r]));
  ps.forEach((p,i)=>{
   const k=key(p),s=sm[i],m=ms[i],t=th.get(k),f=fold(p);
   const test=people[i].shots.filter(a=>a.date===v.test),l=totals((x.log[k]||[]).filter(future));
   const matched=x.matched[k]||[],rim=x.rim[k]||[];
   const pressureStats=fn=>{
    const o={min:0,rim:0,fta:0,fga:0};
    for(const [,r] of matched.filter(fn))for(const j in o)o[j]+=r[j];
    return o;
   };
   const finishStats=fn=>{
    const o={a:0,k:0,known:0,dunks:0};
    for(const [,type,made] of rim.filter(fn)){
     o.a++;o.k+=+made;o.known+=+!['unknown','Shot'].includes(type);o.dunks+=+(type==='DunkShot');
    }
    return o;
   };
   const P=pressureStats(past),Q=pressureStats(future),F=finishStats(past),H=finishStats(future);
   const signals=require('./synergy_signals.cjs')(v.evidence[k],x.reports[v.pin][k]||{},s,families,B.compatible);
   function add(skill,b,n,w,total,grade,old=b){
    if(v.test&&!w)return;
    const g=rating(skill,b,scales);
    if(grade!=null)assert.equal(g,grade);
    assert.ok(Number.isFinite(b)&&(!w||Number.isFinite(total)));
    rows.push({skill,k,f,date:v.test||null,b,g,n,w,y:w?total/w:null,old,signals:n>0?signals[skill]:{}});
   }
   const a=A.aggregate(test,base.models[f].method);
   add('making',s.previousEstimate,s.attempts,a.a,100*a.excess,s.previous,s.estimatedPer100);
   add('pressure',R.predict({history:pressure.h[k]},P,pressure.m),P.min,Q.min/40,Q.rim);
   add('finishing',R.predict({history:finishing.h[k]},F,finishing.m),F.a,H.a,H.k);
   add('threat',t.makesPer40,t.current3PA,l.minutes/40,l.three_pm,t.threatGrade);
   pairs(test).forEach(({a,k},j)=>{
    if(v.test&&a)add('mid',m.zones[j].forecast,m.attempts,a,k);
   });
   if(!v.test)add('mid',m.probability,m.attempts,0,0,m.grade);
   add('shooting',t.shootingProbability,t.current3PA,l.three_pa,l.three_pm,t.shootGrade);
  });
 }
 return {rows,scales};
}
function rating(skill,b,scales){return skill==='making'?A.rating(b/100,scales.making):G.grade(b,scales[skill]);}
module.exports={panel,rating,freezePanel};
