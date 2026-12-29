// Isolated reader compatibility probe; no production reader or site is changed.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),Module=require('node:module');
const [file,base,candidate,rosterFile]=process.argv.slice(2);
const legacy=require(file);
const source=fs.readFileSync(file,'utf8');
const old='if(!p?.onoff||Math.abs(p.onoff.on.minutes-s[1])>.002||p.onoff.games!==s[3]){qa.positionRejected++;continue;}p.positions=';
const next='const independent=manifests.positions.coveragePolicy==="independent_position_minutes_v2";if(!independent&&(!p?.onoff||Math.abs(p.onoff.on.minutes-s[1])>.002||p.onoff.games!==s[3])){qa.positionRejected++;continue;}if(independent&&(s[3]>manifests.positions.gamesVerified||s[1]>s[2]+Math.max(2,.04*s[2]))){qa.positionRejected++;continue;}const positionRecord=independent?record(id,t):p;positionRecord.positions=';
assert.equal(source.split(old).length,2);
const m=new Module(file+'.shadow',module);m.filename=file;m.paths=module.paths;m._compile(source.replace(old,next),file);const v2=m.exports;
const roster=JSON.parse(fs.readFileSync(rosterFile,'utf8')),kinds=['shots','onoff','positions'];
function load(root,reader){
 const read=(k,f)=>JSON.parse(fs.readFileSync(path.join(root,'public','portal_'+k+'_2027',f),'utf8'));
 const mans=Object.fromEntries(kinds.map(k=>[k,read(k,'manifest.json')]));
 const sums={};const records={};
 for(let i=0;i<128;i++){
  const r=reader.extractPBP(...kinds.map(k=>read(k,k+'_'+String(i).padStart(3,'0')+'.json')),mans,roster,i);
  for(const [k,v] of Object.entries(r.qa))sums[k]=(sums[k]||0)+v;
  for(const p of r.rows)records[p.key]=p;
 }
 return {sums,records};
}
const b=load(base,legacy),b2=load(base,v2);
assert.deepEqual(b,b2,'Legacy snapshots must remain exactly identical');
const c1=load(candidate,legacy),c2=load(candidate,v2);
assert(c2.sums.positionKeys>=c1.sums.positionKeys);
assert(c2.sums.positionKeys>=b.sums.positionKeys);
for(const k of Object.keys(c2.records)){
 const x=c2.records[k],y=c1.records[k];
 assert.deepEqual(x.shots,y?.shots??null);
 assert.deepEqual(x.onoff,y?.onoff??null);
}
let gained=0,expanded=0,lost=0;
for(const [k,v] of Object.entries(c2.records)){
 const old=b.records[k]?.positions;
 if(v.positions&&!old)gained++;
 else if(v.positions&&old&&v.positions.games>old.games)expanded++;
}
for(const [k,v] of Object.entries(b.records))if(v.positions&&!c2.records[k]?.positions)lost++;
console.log(JSON.stringify({legacyBaselineExact:true,baseline:b.sums,legacyCandidate:c1.sums,independentCandidate:c2.sums,newPositionPlayers:gained,expandedPositionPlayers:expanded,lostPositionPlayers:lost,scope:'Pinned research reader only; not a live website regression test.'}));
