const fs=require('node:fs'),assert=require('node:assert/strict')
const read=k=>JSON.parse(fs.readFileSync(k+'.json'))
const f=read('../incoming/system-fit')
assert.deepEqual(Object.keys(f).sort(),['count','fields','players','season','synergyThrough','through','version'])
for(const name of ['profiles','possession','grades']){
 const d=read(name)
 assert.equal(d.through,f.through)
 assert.equal(d.count,f.count)
}
if(fs.existsSync('system-fit.json'))assert(read('system-fit').through<=f.through)
