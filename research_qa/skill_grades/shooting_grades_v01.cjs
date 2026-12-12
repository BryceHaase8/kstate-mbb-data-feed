// Experimental grade v0.1; no publishing. Outputs may contain private evaluation data; redirect locally, not to public GitHub.
'use strict';
function gradeRun(rows,roster,base){
 const {by,qa}=base.prepare(rows,roster),model=base.train(by);
 const clamp=(x,l,h)=>Math.max(l,Math.min(h,x));
 const quant=(arr,p)=>{const i=(arr.length-1)*p,j=Math.floor(i);return arr[j]+(arr[Math.min(j+1,arr.length-1)]-arr[j])*(i-j)};
 function estimate(ls,year,team){
  const filtered=ls.filter(x=>x.season<year||(x.season===year&&x.team===team));
  const cur=filtered.find(x=>x.season===year),past=filtered.filter(x=>x.season<year);
  const e=base.evidence(filtered,year,model.shoot.decay),h=base.evidence(past,year-1,model.threat.decay);
  const returning=h.m>0,priorV=returning?base.volume(h,model.threat):model.threat.rate;
  const m=cur?.m||0,a=cur?.a||0,priorMinutes=returning?100:50;
  const rate=m>0?(40*a+priorMinutes*priorV)/(m+priorMinutes):returning?priorV:null;
  const p=e.a+e.fa>0?base.predict(e,model.shoot):model.shoot.mu;
  const shoot=e.a>=10?p:null,threat=rate!==null&&(m>=50||h.m>=100)?p*rate:null;
  return {shoot,threat,ability:p,rate,effective3PA:e.a,effectiveFTA:e.fa,priorMinutes:h.m,currentMinutes:m,current3PA:a,current3PM:cur?.k??null,shootConfidence:shoot===null?"insufficient":e.a>=150?"higher":e.a>=50?"moderate":"low",threatConfidence:threat===null?"insufficient":m===0?"history_only":m>=300?"higher":m>=150?"moderate":"low",historyOnly:m===0&&returning};
 }
 const reference=[];
 for(const ls of by.values()){const c=ls.find(x=>x.season===2025);if(c&&c.m>=100)reference.push(estimate(ls,2025,c.team));}
 const probs=[.05,.25,.5,.75,.90,.97,.995],scores=[20,40,55,70,85,95,100];
 function anchors(key){const x=reference.map(r=>r[key]).filter(Number.isFinite).sort((a,b)=>a-b);if(x.length<100)throw Error("reference too small");return {n:x.length,points:[[0,0],...probs.map((p,i)=>[quant(x,p),scores[i]])]};}
 const scale={shoot:anchors("shoot"),threat:anchors("threat")};
 function grade(x,a){if(x===null)return null;const pts=a.points;for(let i=1;i<pts.length;i++){if(x<=pts[i][0]){const [lo,g]=pts[i-1],[hi,h]=pts[i];return Math.round(clamp(hi===lo?h:g+(h-g)*(x-lo)/(hi-lo),0,100));}}return 100;}
 const players=roster.players.map(p=>{const id=String(p[0]),team=String(p[2]),v=estimate(by.get(id)||[],2027,team);return {id,name:p[1],team:roster.teams[team],teamId:team,position:p[3],...v,shootGrade:grade(v.shoot,scale.shoot),threatGrade:grade(v.threat,scale.threat)};});
 for(const key of ["shoot","threat"]){const pool=players.map(p=>p[key]).filter(Number.isFinite).sort((a,b)=>a-b);for(const p of players){const x=p[key];if(x===null){p[key+"Percentile"]=null;continue;}let lo=0,hi=pool.length;while(lo<hi){const m=(lo+hi)>>1;if(pool[m]<x)lo=m+1;else hi=m;}const lower=lo;hi=pool.length;while(lo<hi){const m=(lo+hi)>>1;if(pool[m]<=x)lo=m+1;else hi=m;}p[key+"Percentile"]=Math.round(100*(lower+(lo-lower)/2)/pool.length);}}
 const hold=base.pairs(by).filter(r=>r.t.season===2026),errors={n:0,raw:0,model:0,volumeN:0,volumeRaw:0,volumeModel:0};
 for(const r of hold){const v=estimate(r.ls,2025,r.prev.team);if(v.threat!==null){const target=40*r.t.k/r.t.m;errors.n++;errors.raw+=Math.abs(40*r.prev.k/r.prev.m-target);errors.model+=Math.abs(v.threat-target);errors.volumeN++;errors.volumeRaw+=Math.abs(40*r.prev.a/r.prev.m-40*r.t.a/r.t.m);errors.volumeModel+=Math.abs(v.rate-40*r.t.a/r.t.m);}}
 const holdout={n:errors.n,rawMAE:errors.raw/errors.n,modelMAE:errors.model/errors.n,volumeRawMAE:errors.volumeRaw/errors.volumeN,volumeModelMAE:errors.volumeModel/errors.volumeN};
 const coverage={roster:players.length,shoot:players.filter(x=>x.shootGrade!==null).length,threat:players.filter(x=>x.threatGrade!==null).length,both:players.filter(x=>x.shootGrade!==null&&x.threatGrade!==null).length,shootHigher:players.filter(x=>x.shootConfidence==="higher").length,threatHigher:players.filter(x=>x.threatConfidence==="higher").length,historyOnly:players.filter(x=>x.historyOnly).length};
 if(new Set(players.map(p=>p.id+":"+p.teamId)).size!==players.length)throw Error("duplicate roster");
 if(players.some(p=>[p.shootGrade,p.threatGrade].some(g=>g!==null&&(!Number.isInteger(g)||g<0||g>100))))throw Error("invalid grade");
 if(players.some(p=>p.shootGrade!==null&&p.effective3PA<10))throw Error("insufficient sample graded");
 if(players.some(p=>p.threatGrade!==null&&p.currentMinutes<50&&p.priorMinutes<100))throw Error("insufficient minutes graded");
 if(players.some(p=>!Number.isFinite(p.ability)||p.ability<0||p.ability>1))throw Error("invalid ability");
 if(grade(null,scale.shoot)!==null||grade(-1,scale.threat)!==0||grade(100,scale.threat)!==100)throw Error("scale bounds");
 return {qa,scale,coverage,holdout,model,players};
}
module.exports={gradeRun};
if(require.main===module){const fs=require('node:fs'),base=require('./espn_shooting_research.cjs'),{parseCSV}=require('./extract.cjs');const [stats,roster]=process.argv.slice(2);if(!stats||!roster)throw Error('Usage: node shooting_grades_v01.cjs STATS.csv ROSTER.json');console.log(JSON.stringify(gradeRun(parseCSV(fs.readFileSync(stats,'utf8')),JSON.parse(fs.readFileSync(roster,'utf8')),base)));}
