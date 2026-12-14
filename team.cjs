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
const simulate=new Function('inputs','games','src',`
 const clamp=(x,a,b)=>Math.min(b,Math.max(a,x));
 ${part('const MONTE_CARLO_SEASON_MODEL','const FRESHMAN_PROJECTION_MODEL')}
 ${part('function sampledRosterImpactComponents','function simulateSeasonForRating')}
 ${app.match(/function seededRandom[^]*?\n}/)[0]}
 const rng=seededRandom(17327),bubble=Object.values(src.teams).find(x=>x.rank===51);
 const lines=games.map(([u,site])=>{
   const h=site==='home'?1.014:site==='away'?.986:1,l=2-h,v=src.teams[u];
   return (v.adjO*l*l/(v.adjD*h*h))**10.25;
 });
 const threshold=lines.reduce((s,x)=>s+1/(1+x*(bubble.adjD/bubble.adjO)**10.25),0);
 let hits=0,total=0;
 for(let i=0;i<10000;i++){
  const p=sampledRosterImpactComponents(inputs,rng),e=teamEnvironmentAdjEmSwing(rng);
  const ratio=((src.avg-5*p.defense-.42*e)/(src.avg+5*p.offense+.58*e))**10.25;
  let wins=0;
  for(const x of lines)wins+=Number(rng()<1/(1+x*ratio));
  total+=wins;hits+=Number(wins>=threshold);
 }
 return {wabFreq:hits/10000,simWins:total/10000};
`);
const shards=fs.readdirSync('past').filter(f=>f.startsWith('games_')).map(f=>read('past/'+f));
const result=[];
for(const [y,sun] of [[2023,12],[2024,17],[2025,16],[2026,15]]){
 const src=db[(y-1)+'full'],early=db[y+'early'],names=Object.keys(db[y+'full'].teams);
 const actual=build(shards,Object.fromEntries(names.map(n=>[n,n])),y+'-03-'+sun,y);
 const field=new Set(read('tournaments/'+y).map(n=>n.replace('Saint Francis Red Wolves','Saint Francis Red Flash')));
 assert(field.size===68&&[...field].every(t=>actual.teams[t]));
 const ids=new Map(),byTeam={};
 for(const [key,p] of Object.entries(src.people)){
   const [id,t]=key.split(/:(.*)/s);
   ids.set(id,ids.has(id)?null:{...p,t});
 }
 for(const key of Object.keys(early.people)){
   const [id,t]=key.split(/:(.*)/s);
   if(!src.teams[t])continue;
   const p=ids.get(id);
   if(p)(byTeam[t]??=[]).push({entry:{entryId:id},raw:p,player:build.translate(p,src.teams[p.t],src.teams[t],src.avg)});
 }
 const games={},seen=new Set();
 for(const s of shards)for(const rows of Object.values(s.players))for(const [year,g,date,t,u,site,a,c] of rows){
   if(year!==y||date>y+'-03-01'||!src.teams[u]||seen.has(g+t))continue;
   seen.add(g+t);(games[t]??=[]).push([u,site,Number(a>c)]);
 }
 for(const [t,items] of Object.entries(byTeam)){
   if(!actual.teams[t]||items.length<5||!games[t]?.length)continue;
   const row={year:y,team:t,bid:+field.has(t),known:items.length,n:games[t].length,wins:games[t].reduce((s,g)=>s+g[2],0)};
   const a=actual.teams[t],old=src.teams[t];
   Object.assign(row,{O:a.adjO,D:a.adjD,R:a.rank,E:a.adjEM});
   function add(label,o,d){
     const r=1+Object.entries(src.teams).filter(([n,v])=>n!==t&&v.adjEM>o-d).length;
     const w=games[t].reduce((s,[u,site])=>{
       const v=src.teams[u],h=site==='home'?1.014:site==='away'?.986:1,l=2-h;
       return s+1/(1+(v.adjO*d*l*l/(v.adjD*o*h*h))**10.25);
     },0);
     Object.assign(row,{[label+'O']:o,[label+'D']:d,[label+'E']:o-d,[label+'R']:r,[label+'wins']:w});
   }
   add('prior',old.adjO,old.adjD);
   for(const label of ['raw','player']){
     const mins=alloc(items.map(x=>({...x,player:x[label]})));
     if([...mins.values()].reduce((a,b)=>a+b,0)!==200)break;
     const sum=k=>items.reduce((s,x)=>s+x[label][k]*mins.get(x.entry.entryId),0)/40;
     const o=src.avg+sum('o'),d=src.avg-sum('d');
     add(label,o,d);
     if(label==='player'){
       const carriedD=src.avg-items.reduce((s,x)=>s+x.raw.d*mins.get(x.entry.entryId),0)/40;
       add('hybrid',o,carriedD);
     }
     if(label==='player'&&y===2026){
       const inputs=items.map(x=>({...x.player,minutes:mins.get(x.entry.entryId)}));
       Object.assign(row,simulate(inputs,games[t],src));
     }
     if(label==='player')add('blend',(o+old.adjO)/2,(d+old.adjD)/2);
   }
   if(row.playerR)result.push(row);
 }
 console.log(y,names.length,result.filter(r=>r.year===y).length);
}
fs.writeFileSync('team-replay.json',JSON.stringify(result));
