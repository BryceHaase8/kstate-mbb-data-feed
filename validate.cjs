const fs=require('fs'),build=require('./daily.js'),teams=JSON.parse(fs.readFileSync('rosterlive')).teams;
const shards=fs.readdirSync('public/portal_game_logs_2027').filter(x=>x.startsWith('games_')).map(f=>JSON.parse(fs.readFileSync('public/portal_game_logs_2027/'+f)))
const assert=require('node:assert/strict');
const byName=new Map(Object.entries(teams).map(([id,n])=>[n,id]));
const train='2026-12-05',test='2026-12-13',b=build(shards,teams,train),seen=new Set();
let n=0,correct=0,home=0,sse=0,base=0;
for(const s of shards)for(const rows of Object.values(s.players))for(const r of rows){
  const [season,id,date,t,u,site,a,c]=r,x=b.teams[byName.get(t)],y=b.teams[byName.get(u)];
  if(!x||!y||date<=train||date>test||seen.has(id))continue;
  seen.add(id);
  const prob=(off,def)=>Math.pow(off/def,10.25);
  const h=site==='home'?1.014:site==='away'?.986:1;
  const l=2-h;
  const X=prob(x.adjO*h,x.adjD*l),Y=prob(y.adjO*l,y.adjD*h);
  const p=X/(X+Y),q=prob(h,l)/(prob(h,l)+prob(l,h));
  n++;correct+=Number((p>.5)===(a>c));sse+=(p-Number(a>c))**2;base+=(q-Number(a>c))**2;
}
console.log({n,correct,brier:sse/n,venueOnly:base/n});
for(const d of ['2026-12-12','2026-12-13']){
 const data=build(shards,teams,d),people=Object.values(data.people);
 assert(people.every(p=>p.sd>0&&[p.o,p.d,p.mpg].every(Number.isFinite)));
 console.log(d,data.games,people.length,Object.keys(data.teams).length,data.teams[2306].rank);
}
// Exercise the updater with archived inputs and simulated time. No remote writes.
const vm=require('node:vm');
let now=1,day='2026-12-12',fail=false;
const localStorage=new Map(),app={
  Date:{now:()=>now},AbortSignal,activeTab:'roster-tool',document:{addEventListener(){}},
  setInterval(){},localStorage:{getItem:k=>localStorage.get(k),setItem:(k,v)=>localStorage.set(k,v)},
  PORTAL_GAME_LOG_2027_BASE:'logs/',PORTAL_ROSTER_STAGE_URLS:['roster'],rosterMetricsCache:{},renderRosterTool(){},
  async fetch(url){
    const i=Number(url.match(/games_(\d+)/)?.[1]);
    if(fail&&i===2)throw Error('test interruption');
    return {ok:true,json:async()=>url==='roster'?{teams,rosterSeason:2027}:
      url.endsWith('manifest.json')?{season:2027,shards:128,generatedAt:day,latestGameDate:day,playerGameRows:count}:input[i]};
  }
};
const sorted=shards.slice().sort((a,b)=>a.shard-b.shard);
let count,input;
async function advance(){
  now+=1000000;
  count=0;
  input=sorted.map(s=>({...s,players:Object.fromEntries(Object.entries(s.players).map(([k,a])=>{
    const r=a.filter(v=>v[2]<=day);count+=r.length;return [k,r];
  }))}));
  await app.DailyRotation.refresh();
  return app.DailyRotation.data;
}
vm.runInNewContext(fs.readFileSync(__dirname+'/daily.js','utf8'),app);
(async()=>{
 const first=await advance();
 const ids=Object.keys(first.people).filter(k=>k.endsWith(':2306')).sort().slice(0,5);
 const forecast=b=>b.avg+ids.reduce((s,k)=>s+b.people[k].o,0);
 assert.equal(ids.length,5);
 day='2026-12-13';fail=true;
 assert.equal(await advance(),first);assert(app.DailyRotation.error);
 fail=false;const second=await advance();
 assert.equal(second.through,day);assert.notEqual(forecast(first),forecast(second));
 const id=Object.keys(first.people).find(i=>!i.endsWith(":2306")&&second.people[i]);
 const incoming=b=>build.translate(b.people[id],b.teams[id.split(":")[1]],b.teams[2306],b.avg);
 assert(Number.isFinite(incoming(first).teamD));assert.notEqual(incoming(first).teamD,incoming(second).teamD);
 assert.equal(build.translate(first.people[ids[0]],first.teams[2306],first.teams[2306],first.avg),first.people[ids[0]]);
 day='2026-12-12';assert.equal(await advance(),second);
 console.log('Passed fixed rotation, failed update, recovery and rollback checks',forecast(first),forecast(second));
})();
