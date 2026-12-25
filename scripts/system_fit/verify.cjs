const fs=require('fs'),assert=require('node:assert/strict'),load=require('./reader.cjs')
const read=k=>JSON.parse(fs.readFileSync(process.argv[2]+'/'+k+'.json'))
const fit=read('system-fit'),grades=read('grades')
assert.equal(load(fit,grades).size,grades.count)
assert.throws(()=>load({...fit,through:null},grades))
const k=Object.keys(fit.players)[0]
for(const value of [[-1,55],[12,null],[101,31],null]){
 fit.players[k]=value
 assert.throws(()=>load(fit,grades))
}
console.log('Fit contract passed')
