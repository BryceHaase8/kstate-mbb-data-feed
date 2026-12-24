// Research inputs only. Run on trusted archived site outside production.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const [site,root,day]=process.argv.slice(2).map((x,i)=>i<2?path.resolve(x):x);
const read=file=>JSON.parse(fs.readFileSync(path.join(root,file)));
const app=fs.readFileSync(path.join(site,'app.js'),'utf8');
const blend=require(path.join(site,'research/impact-blend-2027.js'));
const prior=read('prior.json').players;
const ctx={window:{PortalImpact2027:blend},
 impactV3ByESPNID:new Map(prior.map(([id,score,q])=>[String(id),{score,qualified:!!q}])),
 impactV3QualifiedReference:prior.filter(a=>a[2]).map(a=>a[1]).sort((a,b)=>a-b),
 liveSeasonYear:r=>+r.season};
vm.runInNewContext(app.slice(app.indexOf('function impactV3ReferencePercentile'),app.indexOf('function impactV3Display')),ctx);
const data=read('f'+day+'.json').players,rows=[];
for(const {id,val} of read('v3'+day+'.json')){
 const t=data[id],c=t.seasons.find(x=>x.season===2027);
 const p={espnAthleteId:id,liveFactual:t,hasLastSeasonStats:false};
 ctx.applyCachedImpactV3(p);
 if(p.impactV3!==val) throw Error('reference mismatch');
 const clean=blend.decide({liveFactual:{seasons:[c]}});
 const original=blend.decide(p,p.impactV3Historical===null?null:{score:p.impactV3Historical});
 rows.push({id,minutes:c.minutes,pos:c.position,resetScore:clean.weight*original.currentOnly,resetBox:val+p.impact2027Weight*(clean.currentOnly-original.currentOnly),name:c.name,mpg:c.minutes/c.gp,old:p.impactV3Historical,weight:p.impact2027Weight,
  provisional:ctx.impactV3ByESPNID.get(id)?.qualified===false,val,clean:clean.impact});
}
fs.writeFileSync(path.join(root,'history'+day+'.json'),JSON.stringify(rows),{mode:0o600});
