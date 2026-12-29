// Publication-only checks; no change to prices, valuation or optimizer math.
const fs = require('node:fs'), path = require('node:path')
const crypto = require('node:crypto'), assert = require('node:assert/strict')
const names = ['stock-v6','roster-2028','impact','profiles','system-fit']
const date = x => typeof x === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(x) && !isNaN(Date.parse(x)) && new Date(x).toISOString().slice(0,10) === x
const read = (dir,name) => JSON.parse(fs.readFileSync(path.join(dir,name+'.json')))
function capture(dir) {
  const data = {}, hashes = {}
  for (const name of names) {
    const raw = fs.readFileSync(path.join(dir,name+'.json'))
    data[name] = JSON.parse(raw)
    hashes[name] = crypto.createHash('sha256').update(raw).digest('hex')
  }
  const [stock,roster,impact,profiles,fit] = names.map(n=>data[n])
  assert.equal(roster.season,2028)
  for (const d of [stock,impact,profiles,fit]) assert.equal(d.season,2027)
  for (const d of Object.values(data)) assert(date(d.through),'Invalid source cutoff')
  assert(date(stock.asOf) && stock.asOf >= stock.through,'Invalid quote snapshot')
  const dates = {through:roster.through,asOf:stock.asOf,profilesThrough:profiles.through,fitThrough:fit.through}
  // Analytics can legitimately lag the box-score/valuation date, but must
  // agree with each other. Do not relabel stale analytical inputs as current.
  const ready = roster.through === stock.through && roster.through === impact.through &&
    profiles.through === fit.through && profiles.through <= roster.through
  if (ready) {
    assert.equal(profiles.count,fit.count)
    assert.equal(Object.keys(profiles.players).length,profiles.count)
    assert.equal(Object.keys(fit.players).length,fit.count)
    assert(Object.keys(profiles.players).every(id=>Object.hasOwn(fit.players,id)),'Profile/Fit identity mismatch')
  }
  return {ready,dates,hashes,sourceCutoffs:Object.fromEntries(names.map(n=>[n,data[n].through]))}
}
function checkPublication(current,pinned,next,old) {
  assert(current.ready && pinned.ready,'Inputs not aligned')
  assert.deepEqual(current.hashes,pinned.hashes,'Inputs changed during build')
  assert.deepEqual(current.dates,pinned.dates,'Source dates changed during build')
  assert.equal(next.season,2028)
  for (const [key,value] of Object.entries(current.dates)) {
    assert.equal(next[key],value,'Output/source mismatch: '+key)
    if(old) {
      assert(date(old[key]),'Invalid previous cutoff: '+key)
      assert(old[key]<=value,'Older input: '+key)
    }
  }
}
if(require.main===module) {
  const [mode,dir,pins,output,previous]=process.argv.slice(2)
  const current=capture(dir)
  if(mode==='prepare') {
    if(!current.ready) {
      console.log('Waiting for aligned source cutoffs:',JSON.stringify(current.sourceCutoffs))
      process.exit(3)
    }
    fs.writeFileSync(pins,JSON.stringify(current))
    console.log('Aligned source cutoffs:',JSON.stringify(current.sourceCutoffs))
  } else if(mode==='publish') {
    const old=previous&&fs.existsSync(previous)?JSON.parse(fs.readFileSync(previous)):null
    checkPublication(current,JSON.parse(fs.readFileSync(pins)),JSON.parse(fs.readFileSync(output)),old)
    console.log('All five input fingerprints and cutoff guards passed')
  } else throw Error('Unknown guard mode')
}
module.exports={capture,checkPublication}
