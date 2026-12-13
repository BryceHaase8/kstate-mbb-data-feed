// DI-only research candidate; never publish private inputs, fitted parameters or player outputs.
'use strict';
const CREATION=['Stationary','Off of Movement','Off the Dribble'].map(x=>'Player Offense/Shot Creation/'+x+'.csv');
const CONTEST=['0+ Feet','4+ Feet','6+ Feet','10+ Feet'].map(x=>'Player Offense/3PT Contest/'+x+'.csv');
const REPORTS=[...CREATION,...CONTEST];
const valid=(a,k)=>Number.isSafeInteger(a)&&Number.isSafeInteger(k)&&a>=0&&k>=0&&k<=a;
const clamp=(x,l,h)=>Math.max(l,Math.min(h,x));
const key=p=>p.id+':'+p.teamId;
const zero=()=>({a:0,k:0});
const add=(x,y)=>({a:x.a+y.a,k:x.k+y.k});
const sub=(x,y)=>({a:x.a-y.a,k:x.k-y.k});
const ok=x=>x&&valid(x.a,x.k);
const equal=(x,y)=>x.a===y.a&&x.k===y.k;
const sum=xs=>xs.reduce(add,zero());
function subset(p,row){
 const t=row?.shooting?.three,full={a:p.current3PA,k:p.current3PM};
 if(!ok(full)||!t)return null;
 const s={a:t.attempts,k:t.makes};
 return ok(s)&&ok(sub(full,s))?s:null;
}
// Arithmetic reconciliation is a necessary but not sufficient semantic test.
// Only complete, non-ambiguous families influence the experimental grade.
// Missing is never imputed as zero.
function partition(p,byReport,family){
 const full={a:p.current3PA,k:p.current3PM};
 if(!ok(full)||!full.a)return {status:'no_current_attempts'};
 const reports=family==='creation'?CREATION:CONTEST;
 const s=reports.map(r=>subset(p,byReport.get(r)));
 if(s.some(x=>!x))return {status:'missing_or_conflict'};
 const disjoint=equal(sum(s),full)?s:null;
 let nested=null;
 if(family==='contest'&&equal(s[0],full)){
  const bins=s.map((x,i)=>i===s.length-1?x:sub(x,s[i+1]));
  if(bins.every(ok))nested=bins;
 }
 if(disjoint&&nested&&!disjoint.every((x,i)=>equal(x,nested[i])))return {status:'ambiguous'};
 const bins=disjoint||nested;
 return bins?{status:disjoint?'disjoint_candidate':'nested_candidate',bins}:{status:'unreconciled'};
}
// Separate report semantics for contest candidates: never mix threshold and exclusive interpretations.
function cohort(family,c){return family+':'+c.status;}
function benchmark(players,partitions){
 const groups=new Map();
 for(const p of players)for(const family of ['creation','contest']){
  const c=partitions.get(key(p))[family];if(!c.bins)continue;
  const g=cohort(family,c);if(!groups.has(g))groups.set(g,{all:c.bins.map(zero),byAthlete:new Map(),players:0});
  const b=groups.get(g);b.all=b.all.map((x,i)=>add(x,c.bins[i]));b.players++;
  const old=b.byAthlete.get(p.id)||c.bins.map(zero);
  b.byAthlete.set(p.id,old.map((x,i)=>add(x,c.bins[i])));
 }
 return groups;
}
function adjustment(p,c,family,groups,minimum=100){
 if(!c.bins)return null;
 const b=groups.get(cohort(family,c)),own=b.byAthlete.get(p.id);
 const peer=b.all.map((x,i)=>sub(x,own[i]));
 if(peer.some(x=>!ok(x)||x.a<minimum))return null;
 const full=sum(peer),ref=full.k/full.a,n=p.current3PA;
 const rates=peer.map(x=>x.k/x.a);
 const expected=c.bins.reduce((v,x,i)=>v+x.a*rates[i],0);
 return {delta:n*ref-expected,reference:ref,rates,expected,attempts:n};
}
// Estimate difficulty from within-player context vs complement, not the
// difference between two differently selected populations. Only observed,
// compatible mixed profiles train the reference; absent reports are unknown.
const emptyMarginal=()=>({a:0,b:0,w:0,d:0,n:0});
const plusMarginal=(x,y,s=1)=>Object.fromEntries(Object.keys(x).map(k=>[k,x[k]+s*y[k]]));
function marginalBenchmarks(players,index){
 const out=new Map();
 for(const p of players)for(const [r,row] of index.get(key(p))||[]){
  const x=subset(p,row),n=p.current3PA,b=n-(x?.a??0);
  if(!x?.a||b<=0)continue;
  const w=x.a*b/n;
  const d=w*(x.k/x.a-(p.current3PM-x.k)/b);
  const v={a:x.a,b,w,d,n:1};
  if(!out.has(r))out.set(r,{all:emptyMarginal(),byAthlete:new Map()});
  const g=out.get(r);
  g.all=plusMarginal(g.all,v);
  g.byAthlete.set(p.id,plusMarginal(g.byAthlete.get(p.id)||emptyMarginal(),v));
 }
 return out;
}
function marginalAdjustment(p,byReport,family,groups,minimum=100){
 const parts=[];
 for(const r of family==='creation'?CREATION:CONTEST){
  const x=subset(p,byReport.get(r)),g=groups.get(r);
  if(!x?.a||!g)continue;
  const peer=plusMarginal(g.all,g.byAthlete.get(p.id)||emptyMarginal(),-1);
  if(peer.a<minimum||peer.b<minimum||peer.w<=0||peer.n<2)continue;
  const referenceShare=peer.a/(peer.a+peer.b),gap=peer.d/peer.w;
  // Expected makes at reference mix minus expected makes at observed mix.
  // Both mixes use the same within-player contrast. Do not force a zero
  // national mean or assign bonuses; missing contexts get no correction.
  const delta=(p.current3PA*referenceShare-x.a)*gap;
  parts.push({report:r,attempts:x.a,makes:x.k,referenceShare,peerGap:gap,delta});
 }
 if(!parts.length)return null;
 // Each marginal is an alternative estimate over the full ESPN denominator.
 // Equal weighting avoids applying attempt exposure twice or summing overlap.
 return {delta:parts.reduce((n,x)=>n+x.delta,0)/parts.length,mode:'marginal',parts};
}
function signed(xs){
 return {n:xs.length,up:xs.filter(x=>x>1e-10).length,down:xs.filter(x=>x< -1e-10).length,
 unchanged:xs.filter(x=>Math.abs(x)<=1e-10).length,mean:xs.length?xs.reduce((a,b)=>a+b,0)/xs.length:null};
}
function run(rows,roster,pbp,synergy,base,v01,v02){
 // v0.2 remains the comparison; never give it a second set of Synergy attempts.
 const baseline=v01.gradeRun(rows,roster,base),{by}=base.prepare(rows,roster),model=baseline.model.shoot;
 const old=v02.run(rows,roster,pbp,synergy.filter(s=>CREATION.includes(s.report)),base,{...v01,gradeRun:()=>baseline});
 const scale={shoot:v02.tailScale(baseline.scale.shoot,1),threat:v02.tailScale(baseline.scale.threat)};
 const index=new Map();
 for(const s of synergy){
  if(s.season!==2027||!REPORTS.includes(s.report))throw Error('unexpected report/season');
  const k=s.athlete_id+':'+s.team_id;
  if(!index.has(k))index.set(k,new Map());
  if(index.get(k).has(s.report))throw Error('duplicate report');
  index.get(k).set(s.report,s);
 }
 const partitions=new Map(old.players.map(p=>[key(p),Object.fromEntries(['creation','contest'].map(f=>[f,partition(p,index.get(key(p))||new Map(),f)]))]));
 const groups=benchmark(old.players,partitions),marginals=marginalBenchmarks(old.players,index);
 const diagnostics={creation:[],contest:[],ensemble:[]};
 const summary={roster:old.players.length,partitions:{creation:{},contest:{}},cohorts:{},shoot:{n:0,changed:0,meanAbsChange:0,maxAbsChange:0},threat:{n:0,changed:0,meanAbsChange:0,maxAbsChange:0},applied:{creation:0,contest:0,anySynergy:0,creationMarginal:0,contestMarginal:0}};
 for(const [g,b] of groups)summary.cohorts[g]={players:b.players,attempts:b.all.map(x=>x.a),conversion:b.all.map(x=>x.a?x.k/x.a:null)};
 const players=old.players.map(p=>{
  const c=partitions.get(key(p)),a={};
  for(const f of ['creation','contest']){
   summary.partitions[f][c[f].status]=(summary.partitions[f][c[f].status]||0)+1;
   a[f]=adjustment(p,c[f],f,groups)||marginalAdjustment(p,index.get(key(p))||new Map(),f,marginals);
  }
  const candidates=[a.creation?.delta,a.contest?.delta].filter(Number.isFinite);
  const ls=(by.get(p.id)||[]).filter(x=>x.season<2027||x.team===p.teamId),cur=ls.find(x=>x.season===2027);
  const use=candidates.length>0&&cur?.m>0&&cur.a===p.current3PA&&cur.k===p.current3PM;
  let ability=p.shootV02??(p.threatV02!==null&&p.rate>0?p.threatV02/p.rate:p.ability);
  let delta=null;
  if(use){
   // Equal-family ensemble of alternative full-sample corrections, not their sum.
   // The prior/denominator stays unchanged. Provisional until context holdout.
   if(p.contextApplied&&Number.isFinite(p.contextDeltaMakes))candidates.push(p.contextDeltaMakes);
   delta=candidates.reduce((s,x)=>s+x,0)/candidates.length;
   diagnostics.ensemble.push(delta);for(const f of ['creation','contest'])if(a[f])diagnostics[f].push(a[f].delta);
   const e=base.evidence(ls,2027,model.decay);
   ability=base.predict({...e,k:e.k-cur.k+clamp(cur.k+delta,0,cur.a)},model);
   summary.applied.anySynergy++;
   for(const f of ['creation','contest'])if(a[f]){summary.applied[f]++;if(a[f].mode==='marginal')summary.applied[f+'Marginal']++;}
  }
  const shoot=p.shootV02===null?null:use?ability:p.shootV02;
  const threat=p.threatV02===null?null:use?ability*p.rate:p.threatV02;
  const shootGrade=v02.grade(shoot,scale.shoot),threatGrade=v02.grade(threat,scale.threat);
  if((shoot===null)!==(p.shootV02===null)||(threat===null)!==(p.threatV02===null)||!Number.isFinite(ability)||ability<0||ability>1)throw Error('coverage/bounds');
  // Explicit observed role evidence, not independent added attempts or measured gravity.
  // Shrink each conversion toward the existing stabilized overall ability with the
  // existing shooting prior strength; no separate fitted context prior is claimed.
  const contexts=Object.fromEntries(['creation','contest'].map(f=>[f,c[f].bins&&p.currentMinutes>0?c[f].bins.map((b,i)=>{
   const credible=(b.k+model.k*ability)/(b.a+model.k);
   return {attempts:b.a,makes:b.k,attemptsPer40:40*b.a/p.currentMinutes,credibleMakesPer40:40*b.a/p.currentMinutes*credible,peerConversion:a[f]?.rates?.[i]??null};
  }):null]));
  for(const [f,g,prev] of [['shoot',shootGrade,p.shootGradeV02],['threat',threatGrade,p.threatGradeV02]]){
   if(g===null)continue;const q=summary[f],d=Math.abs(g-prev);q.n++;q.changed+=Number(d>0);q.meanAbsChange+=d;q.maxAbsChange=Math.max(q.maxAbsChange,d);
  }
  return {...p,shootV04:shoot,threatV04:threat,shootGradeV04:shootGrade,threatGradeV04:threatGrade,synergyApplied:!!use,ensembleDeltaMakes:delta,contextPartitions:{creation:c.creation.status,contest:c.contest.status},contextRoleEvidence:contexts,contextMarginalEvidence:Object.fromEntries(['creation','contest'].map(f=>[f,a[f]?.parts??null]))};
 });
 for(const f of ['shoot','threat'])if(summary[f].n)summary[f].meanAbsChange/=summary[f].n;
 for(const f of ['shoot','threat']){
  const field=f+'V04',pool=players.map(p=>p[field]).filter(Number.isFinite).sort((a,b)=>a-b);
  for(const p of players){const x=p[field];if(x===null){p[f+'PercentileV04']=null;continue;}const bound=upper=>{let l=0,h=pool.length;while(l<h){const m=(l+h)>>1;if(pool[m]<x||(upper&&pool[m]===x))l=m+1;else h=m;}return l;};p[f+'PercentileV04']=Math.round(100*(bound(false)+bound(true))/2/pool.length);}
 }
 summary.signedCorrections=Object.fromEntries(Object.entries(diagnostics).map(([k,v])=>[k,signed(v)]));
 summary.reportCoverage=Object.fromEntries(REPORTS.map(r=>{
  const g=marginals.get(r),eligible=old.players.filter(p=>p.current3PA>0);
  const compatible=eligible.filter(p=>subset(p,index.get(key(p))?.get(r))?.a>0);
  return [r,{eligible:eligible.length,compatible:compatible.length,mixed:g?.all.n??0,full:compatible.filter(p=>subset(p,index.get(key(p)).get(r)).a===p.current3PA).length}];
 }));
 for(const f of ['shoot','threat'])summary[f].signed=signed(players.filter(p=>p[f+'GradeV04']!==null).map(p=>p[f+'GradeV04']-p[f+'GradeV02']));
 return {summary,players,scope:'experimental within-player marginal reference; arithmetic compatibility not semantic validation; no independent context holdout or direct gravity'};
}
function selfTest(){
 const assert=(x,m)=>{if(!x)throw Error(m);};
 const p={id:'1',teamId:'1',current3PA:10,current3PM:4};
 const report=(a,k)=>({shooting:{three:{attempts:a,makes:k}}});
 const map=(rs,vals)=>new Map(rs.map((r,i)=>[r,report(...vals[i])]));
 const c=partition(p,map(CREATION,[[5,3],[3,1],[2,0]]),'creation');
 assert(c.status==='disjoint_candidate','creation partition');
 assert(partition(p,map(CREATION,[[5,3],[5,2],[2,0]]),'creation').status==='unreconciled','overlap');
 assert(partition(p,new Map(),'creation').status==='missing_or_conflict','missing not zero');
 assert(subset(p,report(5,5))===null,'outcome conflict');
 const n=partition(p,map(CONTEST,[[10,4],[8,4],[5,3],[2,2]]),'contest');
 assert(n.status==='nested_candidate'&&equal(n.bins[0],{a:2,k:0})&&equal(sum(n.bins),{a:10,k:4}),'nested difference');
 assert(partition(p,map(CONTEST,[[2,0],[3,1],[3,1],[2,2]]),'contest').status==='disjoint_candidate','exclusive contest');
 assert(partition(p,map(CONTEST,[[10,4],[8,2],[5,3],[2,2]]),'contest').status==='unreconciled','invalid nested outcomes');
 const q={...p,id:'2',current3PA:1000,current3PM:400},d={status:'disjoint_candidate',bins:[{a:500,k:250},{a:300,k:100},{a:200,k:50}]};
 const parts=new Map([[key(p),{creation:c,contest:{}}],[key(q),{creation:d,contest:{}}]]);
 const g=benchmark([p,q],parts),a=adjustment(p,c,'creation',g);
 assert(a&&Math.abs(a.delta)<1e-12,'peer identical mix');
 const hard={...c,bins:[{a:2,k:1},{a:3,k:2},{a:5,k:1}]};
 assert(adjustment(p,hard,'creation',g).delta>0,'difficult mix positive');
 assert(adjustment(q,d,'creation',g)===null,'peer minimum/self exclusion');
 // Exercise the entire candidate path with synthetic v0.2 outputs and base evidence.
 const make=(p,rate)=>({...p,ability:p.current3PM/p.current3PA,rate,currentMinutes:100,shootV02:p.current3PM/p.current3PA,threatV02:p.current3PM/p.current3PA*rate,shootGradeV02:40,threatGradeV02:40,contextApplied:false});
 const hardP=make(p,4),peerP=make(q,4),absent={...hardP,id:'3',shootV02:null,shootGradeV02:null,threatV02:null,threatGradeV02:null};
 const inputs=[hardP,peerP,absent],syn=[];
 for(const [player,bins] of [[hardP,hard.bins],[peerP,d.bins]])for(let i=0;i<CREATION.length;i++)syn.push({season:2027,athlete_id:player.id,team_id:player.teamId,report:CREATION[i],...report(bins[i].a,bins[i].k)});
 const seasonRows=new Map(inputs.map(x=>[x.id,[{season:2027,team:x.teamId,m:100,a:x.current3PA,k:x.current3PM}]]));
 const stubBase={prepare:()=>({by:seasonRows}),evidence:ls=>ls[0],predict:(e,m)=>(e.k+m.k*.4)/(e.a+m.k)};
 const stubV01={gradeRun:()=>({model:{shoot:{k:10,decay:1}},scale:{shoot:{points:[[0,0],[.9,100]]},threat:{points:[[0,0],[10,100]]}}})};
 const stubV02={run:()=>({players:inputs}),tailScale:x=>x,grade:(x,s)=>x===null?null:Math.round(x/s.points[1][0]*100)};
 const out=run([],{},[],syn,stubBase,stubV01,stubV02);
 assert(out.players[0].shootV04>hardP.shootV02&&out.players[0].threatV04>hardP.threatV02,'integrated influence');
 assert(out.players[1].shootV04===peerP.shootV02&&!out.players[1].synergyApplied,'insufficient peers fallback');
 assert(out.players[2].shootV04===null&&out.players[2].threatV04===null,'null preservation');
 assert(out.players[0].contextRoleEvidence.creation.reduce((n,x)=>n+x.attempts,0)===10,'no inflated exposure');
 const q2={...q,id:'4'}, q3={...q,id:'5'};
 const partialIndex=new Map([[key(p),map(CREATION,[[2,0],[3,2],[5,2]])],[key(q),map(CREATION,[[200,50],[300,100],[500,250]])],[key(q2),map(CREATION,[[200,50],[300,100],[500,250]])],[key(q3),map(CREATION,[[200,50],[300,100],[500,250]])]]);
 const mg=marginalBenchmarks([p,q,q2,q3],partialIndex);
 const one=(a,k)=>new Map([[CREATION[0],report(a,k)]]);
 const ma=marginalAdjustment(p,one(2,0),'creation',mg);
 assert(ma&&Math.abs(ma.delta)<1e-12,'reference mix zero');
 assert(marginalAdjustment(p,one(5,1),'creation',mg).delta>0,'harder mix positive');
 assert(marginalAdjustment(p,one(1,0),'creation',mg).delta<0,'easier mix negative');
 const mb=marginalAdjustment(p,partialIndex.get(key(p)),'creation',mg);
 assert(mb&&mb.delta>=Math.min(...mb.parts.map(x=>x.delta))&&mb.delta<=Math.max(...mb.parts.map(x=>x.delta)),'overlap convex average');
 const only=marginalBenchmarks([p,q],partialIndex);
 assert(marginalAdjustment(q,partialIndex.get(key(q)),'creation',only)===null,'marginal self exclusion');
 assert(marginalAdjustment(p,new Map(),'contest',mg)===null,'marginal missing fallback');
 assert(marginalAdjustment(p,one(10,4),'creation',mg).delta>0,'full player context uses mixed peer reference');
 // Selection confounding: one strong and one weak peer with different mix,
 // but equal conversion within each peer; true context contrast is zero.
 const high={...q,id:'6',current3PM:800},low={...q,id:'7',current3PM:200};
 const conf=marginalBenchmarks([high,low],new Map([[key(high),one(800,640)],[key(low),one(200,40)]]));
 assert(Math.abs(marginalAdjustment(p,one(5,1),'creation',conf).delta)<1e-12,'selection bias removed');
 return '22 synthetic assertions passed';
}
module.exports={run,selfTest,partition,adjustment,benchmark,marginalBenchmarks,marginalAdjustment,REPORTS};
if(require.main===module){
 const [root,synergyRoot,espnPin,synergyPin,...flags]=process.argv.slice(2);
 if(root==='--self-test'){console.log(selfTest());}else{
 if(!root||!synergyRoot||!espnPin||!synergyPin)throw Error('Usage: node shooting_grades_v04.cjs ESPN_ROOT SYNERGY_ROOT ESPN_PIN SYNERGY_PIN [--private-players]');
 const base=require('./espn_shooting_research.cjs'),v01=require('./shooting_grades_v01.cjs'),v02=require('./shooting_grades_v02.cjs'),e=require('./extract.cjs'),p=require('./pbp_extract.cjs'),s=require('./synergy_extract.cjs'),a=require('./synergy_audit.cjs'),c=require('./team_aliases.cjs'),{readGit}=require('./national_run.cjs');
 const ep=f=>readGit(root,espnPin,f).text,sy=f=>readGit(synergyRoot,synergyPin,f).text;
 const roster=JSON.parse(ep('data/roster_2027_advanced.json')),rows=e.parseCSV(ep('data/current_player_season_stats.csv')),m=JSON.parse(ep('public/portal_shots_2027/manifest.json'));
 p.validateManifest(m,2027);const pbp=[],syn=[],idx=c.aliasIndex(roster,2027,a.indexRoster,c.aliases,a.norm);
 for(let i=0;i<m.modulo;i++){const shot=JSON.parse(ep('public/portal_shots_2027/shots_'+String(i).padStart(3,'0')+'.json')),empty={schemaVersion:1,season:2027,shard:i,modulo:m.modulo,players:{}};pbp.push(...p.extractPBP(shot,empty,empty,{shots:m,onoff:m,positions:m},roster,i).rows);}
 for(const r of REPORTS)syn.push(...s.extractReport(sy(r),r,idx,2027,a).rows);
 const out=run(rows,roster,pbp,syn,base,v01,v02);
 console.log(JSON.stringify(flags.includes('--private-players')?out:{summary:out.summary,scope:out.scope}));
 }}
