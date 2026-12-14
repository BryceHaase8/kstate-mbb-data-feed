// Run after history.cjs and field.py. Pass the path to the tested V8 app.js.
const fs=require('fs'),assert=require('node:assert/strict'),build=require('./daily.js');
const read=f=>JSON.parse(fs.readFileSync(f)),db=read('replay.json');
const app=fs.readFileSync(process.argv[2],'utf8');
assert.equal(require('node:crypto').createHash('sha256').update(app).digest('hex'),'eca717502d91b19b8afb9d201d4c2b69fcabde5d64622b993189753a3f388bae','Requires original transfer staging build 210c9ed');
// Reuse the actual rank allocator without guessing staff depth positions.
const part=(a,b)=>{const i=app.indexOf(a),j=app.indexOf(b,i+1);assert(i>=0&&j>i);return app.slice(i,j)};
const alloc=new Function('items',`
 const positiveNumber=x=>Math.max(0,Number(x)||0),clamp=(x,a,b)=>Math.min(b,Math.max(a,x));
 const DailyRotation={player:x=>x},rosterEntryPosition=()=>null,rosterNeedContext=()=>null;
 const softlyBalanceMinuteRowsByPosition=()=>{};
 ${part('const BELMONT_MINUTE_MODEL','const TOURNAMENT_ODDS_MODEL')}
 ${part('function allocateRosterMinutes','function softlyBalanceMinuteRowsByPosition')}
 ${part('function positionalRankMinuteTarget','function resetBaseRoster')}
 return allocateRosterMinutes(items);
`);
const load=dir=>fs.readdirSync(dir).filter(f=>f.startsWith('games_')).map(f=>read(dir+'/'+f));
const past=load('past'),live=load('public/portal_game_logs_2027'),result=[];
for(const [y,sun] of [[2022,13],[2023,12],[2024,17],[2025,16],[2026,15],[2027,0]]){
 if(y>Number(process.argv[3]||2027))continue;
 const lookup=require("./patterns.cjs").profiles(y-1,past);
 const prev=y===2022?[...new Set(past.flatMap(s=>Object.values(s.players).flatMap(rows=>rows.filter(r=>r[0]===2021).map(r=>r[3]))))]:Object.keys(db[(y-1)+'full'].teams);
 const src=build(past,Object.fromEntries(prev.map(n=>[n,n])),(y-1)+'-06-30',y-1),shards=sun?past:live;
 const names=sun?Object.keys(db[y+'full'].teams):Object.values(read('rosterlive').teams);
 const games={};
 const actual=build(shards,Object.fromEntries(names.map(n=>[n,n])),sun?y+'-03-'+sun:'2026-12-13',y,(t,u,d,home)=>{
   if(src.teams[u])(games[t]??=[]).push({u,d,home});
 });
 const early=sun?db[y+'early']:actual;
 const ids=new Map(),byTeam={};
 for(const [key,p] of Object.entries(src.people)){
   const [id,t]=key.split(/:(.*)/s);
   ids.set(id,ids.has(id)?null:{...p,t});
 }
 for(const key of Object.keys(early.people)){
   const [id,t]=key.split(/:(.*)/s),p=ids.get(id);
   if(!src.teams[t]||!p)continue;
   (byTeam[t]??=[]).push({entry:{entryId:id},raw:p,player:build.translate(p,src.teams[p.t],src.teams[t],src.avg)});
 }
 for(const [t,items] of Object.entries(byTeam)){
  if(!actual.teams[t]||items.length<5||!games[t]?.length)continue;
  const m=alloc(items);
  if([...m.values()].reduce((a,b)=>a+b,0)!==200)continue;
  const sum=fn=>items.reduce((s,x)=>s+fn(x.raw,src.teams[x.raw.t],x.player)*m.get(x.entry.entryId)/40,0);
  const move=fn=>sum((p,s)=>p.t===t?0:fn(p,s));
  const a=actual.teams[t],b=src.teams[t],n=games[t].length;
  const target=games[t].reduce((s,x)=>s+x.d-(src.teams[x.u].adjO-src.avg),0)/n;
  result.push({...require("./patterns.cjs").patterns(items,m,lookup),year:y,team:t,avg:src.avg,n,known:items.length,target,D:a.adjD,E:a.adjEM,
   candidate:src.avg-sum((p,s,q)=>q.teamD??q.d),share:move(()=>1)/5,old:src.avg-sum((p,s,q)=>q.d),raw:src.avg-sum(p=>p.d),
   offense:src.avg+sum((p,s,q)=>q.o),prior:b.adjD,
   stay:sum(p=>p.t===t?p.d:0),staySolo:sum(p=>p.t===t?p.soloD:0),
   so:move((p,s)=>(s.adjO-src.avg)/5),sd:move((p,s)=>(src.avg-s.adjD)/5),
   destO:move(()=>(b.adjO-src.avg)/5),destD:move(()=>(src.avg-b.adjD)/5),
   stl:move(p=>p.stl),blk:move(p=>p.blk),dr:move(p=>p.dr),pf:move(p=>p.pf),solo:move(p=>p.soloD),prod:move(p=>p.soloO),exposure:move(p=>p.min/(p.min+150)-.55),
   actualRate:games[t].reduce((s,x)=>s+x.d-x.home,0)/n});
 }
}
fs.writeFileSync('defense.json',JSON.stringify(result));
