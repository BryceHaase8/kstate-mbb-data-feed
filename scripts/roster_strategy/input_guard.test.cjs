const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path')
const {capture,checkPublication}=require('./input_guard.cjs')
function fixture(t) {
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'value-guard-'))
  t.after(()=>fs.rmSync(dir,{recursive:true,force:true}))
  const day='2026-12-28',lag='2026-12-22'
  const data={
    'stock-v6':{season:2027,through:day,asOf:'2026-12-29'},
    'roster-2028':{season:2028,through:day},
    impact:{season:2027,through:day},
    profiles:{season:2027,through:lag,count:1,players:{'1:2':{position:'Guard'}}},
    'system-fit':{season:2027,through:lag,count:1,players:{'1:2':[50,50]}}
  }
  const save=()=>Object.entries(data).forEach(([k,v])=>fs.writeFileSync(path.join(dir,k+'.json'),JSON.stringify(v)))
  save()
  return {dir,data,save}
}
test('compatible lagged profiles/fit remain permissible and dates explicit',t=>{
  const {dir}=fixture(t),p=capture(dir)
  assert(p.ready)
  assert.equal(p.dates.profilesThrough,'2026-12-22')
  checkPublication(p,p,{season:2028,...p.dates},null)
})
test('new profiles without matching fit must defer',t=>{
  const {dir,data,save}=fixture(t)
  data.profiles.through='2026-12-28';save()
  assert.equal(capture(dir).ready,false)
})
test('stock or impact lag must defer',t=>{
  const {dir,data,save}=fixture(t)
  data['stock-v6'].through='2026-12-27';save()
  assert(!capture(dir).ready)
  data['stock-v6'].through='2026-12-28';data.impact.through='2026-12-27';save()
  assert(!capture(dir).ready)
})
test('fit/profiles cannot look ahead of core facts',t=>{
  const {dir,data,save}=fixture(t)
  data.profiles.through=data['system-fit'].through='2026-12-29';save()
  assert(!capture(dir).ready)
})
test('completed fit refresh upgrades both source dates',t=>{
  const {dir,data,save}=fixture(t),old=capture(dir)
  data.profiles.through=data['system-fit'].through='2026-12-28';save()
  const p=capture(dir)
  assert(p.ready)
  checkPublication(p,p,{season:2028,...p.dates},old.dates)
  assert.throws(()=>checkPublication(p,old,{season:2028,...old.dates},null),/Inputs changed/)
})
test('same-day edits invalidate fingerprints for every input',t=>{
  const {dir,data,save}=fixture(t)
  for(const key of Object.keys(data)) {
    const p=capture(dir)
    data[key].correction=true;save()
    assert.throws(()=>checkPublication(capture(dir),p,{season:2028,...p.dates},null),/Inputs changed/)
  }
})
test('reject incorrect output dates and rollbacks',t=>{
  const {dir}=fixture(t),p=capture(dir)
  assert.throws(()=>checkPublication(p,p,{season:2028,...p.dates,fitThrough:'2026-12-21'},null),/Output\/source mismatch/)
  assert.throws(()=>checkPublication(p,p,{season:2028,...p.dates},{...p.dates,profilesThrough:'2026-12-28'}),/Older input/)
})
test('reject invalid dates and mismatched profile identities',t=>{
  const {dir,data,save}=fixture(t)
  data['system-fit'].players={'1:3':[50,50]};save()
  assert.throws(()=>capture(dir),/identity mismatch/)
  data['system-fit'].players={'1:2':[50,50]};data.impact.through='2026-02-30';save()
  assert.throws(()=>capture(dir),/Invalid source cutoff/)
})
