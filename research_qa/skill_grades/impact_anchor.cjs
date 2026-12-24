// Site blend arithmetic, with the frozen parameters read from the pinned research archive.
'use strict';
const fs=require('node:fs'),path=require('node:path');
const root=process.argv[2];
const read=file=>JSON.parse(fs.readFileSync(path.join(root,file)));
const {features:FEATURES,means:MEAN,scales:SCALE,coefficients:COEF,intercept}=read('coeff.json');
const MIN=-20, MAX=22, K=390;
if(MEAN.length!==FEATURES.length||SCALE.length!==FEATURES.length||COEF.length!==FEATURES.length*(FEATURES.length+3)/2)
 throw new Error('Impact V3 box coefficient dimensions are invalid');
const num=v=>v===null||v===undefined||v===''?0:(Number.isFinite(Number(v))?Number(v):0);
const clamp=(v,a,b)=>Math.min(b,Math.max(a,v));
const mix=(a,b,w)=>a*(1-w)+b*w;
const season=(player,year)=>Array.isArray(player?.liveFactual?.seasons)?player.liveFactual.seasons.find(r=>Number(r.season)===year):null;
function vector(r){
 if(!r||num(r.gp)<=0||num(r.minutes)<=0)return null;
 const gp=num(r.gp),mins=num(r.minutes),mpg=mins/gp,scale=30/Math.max(mpg,2);
 const avg=k=>num(r[k])/gp;
 const per30=k=>clamp(avg(k)*scale,-100,100);
 const frac=(value,made,attempts)=>r[value]!=null?clamp(num(r[value]),0,1):(num(r[attempts])?clamp(num(r[made])/num(r[attempts]),0,1):0);
 const two=frac('two_pt_pct','two_pm','two_pa');const three=frac('three_pt_pct','three_pm','three_pa');const ft=frac('ft_pct','ftm','fta');
 const fga=num(r.fga),fgm=num(r.fgm),threePm=num(r.three_pm),fta=num(r.fta),ftm=num(r.ftm),pts=num(r.pts);
 const efg=r.efg_pct!=null?clamp(num(r.efg_pct),0,1.5):(fga?clamp((fgm+.5*threePm)/fga,0,1.5):0);
 const ts=r.ts_pct!=null?clamp(num(r.ts_pct),0,1.2):(fga+.44*fta?clamp(pts/(2*(fga+.44*fta)),0,1.2):0);
 return [clamp(mpg,0,42),Math.sqrt(clamp(gp,0,45)),clamp(per30('pts'),0,55),clamp(per30('reb'),0,26),clamp(per30('ast'),0,20),
  clamp(per30('stl'),0,9),clamp(per30('blk'),0,10),clamp(per30('tov'),0,15),clamp(per30('two_pa'),0,35),clamp(per30('three_pa'),0,30),clamp(per30('fta'),0,30),two,three,ft,efg,ts,
  clamp(per30('three_pm'),0,12),clamp(per30('ftm'),0,20),clamp(per30('two_pm'),0,25),clamp(num(r.apg??(num(r.ast)/gp))/Math.max(.00001,num(r.topg??(num(r.tov)/gp))),0,8)];
}
function scoreVector(x){
 if(!Array.isArray(x)||x.length!==20||x.some(v=>!Number.isFinite(v)))return null;
 const z=x.map((v,i)=>(v-MEAN[i])/SCALE[i]);let score=intercept;
 for(let i=0;i<20;i++)score+=z[i]*COEF[i];
 let n=20;for(let i=0;i<20;i++)for(let j=i;j<20;j++)score+=COEF[n++]*z[i]*z[j];
 return Number.isFinite(score)?clamp(score,MIN,MAX):null;
}
function boxScore(r){return scoreVector(vector(r));}
function decide(player,historical=null){
 const current=season(player,2027),gp=num(current?.gp),minutes=num(current?.minutes);
 let prior=Number.isFinite(historical?.score)?historical.score:null;
 let priorYear=prior!==null?2026:null,priorSource=prior!==null?'V3_2026':null;
 // The ESPN-only prior preserves useful last-season evidence if the staged
 // V3 research file is temporarily unreachable. The V3 feed wins on recovery.
 if(prior===null){const last=season(player,2026);const scored=boxScore(last);
   if(scored!==null){prior=Number((scored*clamp(num(last.minutes)/400,.05,1)).toFixed(3));
    priorYear=2026;priorSource='ESPN_BOX_2026_FALLBACK';}
 }
 const seasons=(player?.liveFactual?.seasons||[]).filter(r=>Number(r.season)<2026&&num(r.minutes)>0).sort((a,b)=>b.season-a.season);
 if(prior===null){for(const row of seasons){const b=boxScore(row);if(b===null)continue;
   const age=2026-Number(row.season);const reliability=clamp(num(row.minutes)/500,0.10,1);prior=Number((b*Math.pow(.88,age)*reliability).toFixed(3));priorYear=Number(row.season);priorSource='OLDER_ESPN_BOX';break;
 }}
 if(gp<=0||minutes<=0)return prior===null?null:{impact:prior,prior,priorYear,priorSource,weight:0,season:priorYear,provisional:!historical?.qualified,updated:false};
 const baseVector=vector(current);if(!baseVector)return prior===null?null:{impact:prior,prior,priorYear,priorSource,weight:0,season:priorYear,provisional:true,updated:false};
 const reference=vector(season(player,2026))||MEAN;
 // Smoothing protects one-game percentages and low-minute per-30 rates.
 const smooth=baseVector.map((x,i)=>{
   const refs=reference[i], volume=i===12?num(current.three_pa):i===13?num(current.fta):
    i===11?num(current.two_pa):i===14||i===15?num(current.fga)+num(current.fta)*.44:
    i===19?num(current.tov):minutes;
   const strength=i>=11&&i<=15?35:i===19?4:70;
   const reliability=clamp(volume/(volume+strength),0,1);
   if(i===1)return Math.sqrt(Math.max(12,gp));
   return mix(refs,x,reliability);
 });
 const currentOnly=scoreVector(smooth);if(currentOnly===null)return prior===null?null:{impact:prior,prior,priorYear,priorSource,weight:0,season:priorYear,provisional:true,updated:false};
 const priorExposure=num(season(player,2026)?.minutes);
 // A limited previous-season exposure makes its preseason value less bankable.
 const k=prior!==null && priorYear===2026?K*(.70+.30*clamp(priorExposure/650,0,1)):prior!==null?K*.85:K;
 const w=clamp(1-Math.exp(-minutes/k),0,.96);
 const opening=prior===null?0:prior;const impact=clamp(mix(opening,currentOnly,w),MIN,MAX);
 return {impact:Number(impact.toFixed(3)),prior,priorYear,priorSource,currentOnly:Number(currentOnly.toFixed(3)),weight:Number(w.toFixed(5)),
   minutes,games:gp,season:2027,provisional:gp<20||num(current.mpg)<18||w<.5,updated:true};
}
const old=new Map(read('prior.json').players.map(([id,score,q])=>[String(id),{score,q}]));
const rows=[],scores=[];
for(const [id,t] of Object.entries(read('f00.json').players)){
 const p={liveFactual:t},c=season(p,2027),last=season(p,2026);
 if(!c?.minutes) continue;
 const h=old.get(id),m=last?Number(last.gp)*Number(last.mpg):NaN;
 const factor=h?.q?1:Number.isFinite(m)&&m>=0?clamp(m/400,.05,1):.15;
 const prior=h?Number((h.score*factor).toFixed(3)):null;
 const v=decide(p,h?{score:prior,qualified:!!h.q}:null);
 const clean=decide({liveFactual:{seasons:[c]}});
 if(!Number.isFinite(v?.impact)||!Number.isFinite(clean?.impact))throw Error('Invalid anchor');
 scores.push({id,team:c.team,min:c.minutes,val:v.impact});
 rows.push({id,pos:c.position,minutes:c.minutes,mpg:c.minutes/c.gp,old:prior,
   provisional:!!h&&!h.q,val:v.impact,clean:clean.impact});
}
for(const [file,v] of [['v300.json',scores],['history00.json',rows]])
 fs.writeFileSync(path.join(root,file),JSON.stringify(v),{mode:0o600});
