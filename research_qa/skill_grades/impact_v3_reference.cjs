// Local only. Run on trusted site files. Writes derived staff research outside git.
const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const [site,folder]=process.argv.slice(2).map(p=>path.resolve(p));
const json=name=>JSON.parse(fs.readFileSync(path.join(folder,name)));
const app=fs.readFileSync(path.join(site,'app.js'),'utf8');
const prior=json('prior.json').players;
const ctx={window:{PortalImpact2027:require(path.join(site,'research/impact-blend-2027.js'))},
  impactV3ByESPNID:new Map(prior.map(([i,score,q])=>[String(i),{score,qualified:!!q}])),
  impactV3QualifiedReference:prior.filter(a=>a[2]).map(a=>a[1]).sort((a,b)=>a-b),
  liveSeasonYear:r=>+r.season};
vm.runInNewContext(app.slice(app.indexOf('function impactV3ReferencePercentile'),app.indexOf('function impactV3Display')),ctx);
for(const day of process.argv[4]?['00']:['07','13','22']){
  const data=json(day==='22'?'current.json':'f'+day+'.json'),scores=[];
  if(day==='00'?data.generatedAt.slice(0,10)!==process.argv[4]:data.generatedAt.slice(0,10)!=='2026-12-'+(day==='22'?'23':day))throw Error('Wrong snapshot');
  for(const [i,t] of Object.entries(data.players)){
    const c=t.seasons.find(s=>s.season===2027);
    if(!c||!c.minutes)continue;
    const p={liveFactual:t,espnAthleteId:i,hasLastSeasonStats:false};
    ctx.applyCachedImpactV3(p);
    if(!Number.isFinite(p.impactV3))throw Error('Missing V3');
    scores.push({id:i,team:c.team,min:c.minutes,val:p.impactV3});
  }
  fs.writeFileSync(path.join(folder,'v3'+day+'.json'),JSON.stringify(scores),{mode:0o600});
}
