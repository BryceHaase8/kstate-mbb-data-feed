const assert=require('node:assert/strict'),path=require('node:path'),fs=require('node:fs');
const [file,dir]=process.argv.slice(2).map(f=>path.resolve(f));
const roles=require(dir+'/roles.json'),grades=require(dir+'/grades.json');
assert.deepEqual(Object.keys(roles.players).sort(),Object.keys(grades.grades).sort());
global.PortalPerformanceColors={color:()=> 'blue'};
let now=Date.now(),batch=roles;
Date.now=()=>now;
global.fetch=async url=>({ok:true,json:async()=>url.endsWith('/roles.json')?batch:grades});
require(file);
const pane={isConnected:true},api=global.PortalSkillGrades;
async function show(key){
  const [espnAthleteId,teamId]=key.split(':');
  await api.render({espnAthleteId,currentESPNRoster2027:{teamId}},pane);
  assert.equal((pane.innerHTML.match(/data-skill=/g)||[]).length,20);
  return pane.innerHTML;
}
(async()=>{
  const key=Object.keys(roles.players).find(k=>roles.players[k].primary==='pnr_handler');
  batch=null;
  assert(!(await show(key)).includes('PnR Handler'));
  now+=1000000;batch=roles;
  for(const [k,r] of Object.entries(roles.players)){
    const html=await show(k);
    if(r.primary)assert(html.includes(require('./role_labels.json').offense[r.primary]));
    if(r.defense.length)assert(html.includes(r.defense.map(i=>require('./role_labels.json').matchup[i]).join(' / ')));
  }
  for(const through of ['2026-01-01','2026-12-31']){
    now+=1000000;batch=structuredClone(roles);batch.through=through;
    batch.players[key].primary=through.endsWith('01')?'post':'<script>';
    assert((await show(key)).includes('PnR Handler'));
  }
  now+=1000000;batch=structuredClone(roles);batch.through='2026-12-31';batch.players[key].primary='post';
  assert((await show(key)).includes('>Post'));
  console.log('Verified',roles.count,'player joins and refresh handling');
})();
