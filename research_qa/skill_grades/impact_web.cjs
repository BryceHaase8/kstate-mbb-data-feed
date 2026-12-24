// Browser and Node adapter. Validate once after loading, never replace V3 on failure.
function readCurrentImpact(doc,through) {
  if(!through || doc?.through!==through || doc.schema!==1 || doc.season!==2027 ||
     doc.model!=='current-v4-rc2' || doc.pool!=='active' || !doc.players ||
     doc.count!==Object.keys(doc.players).length || doc.count<5000) return null;
  const lag=(Date.parse(through)-Date.parse(doc.synergySnapshot))/86400000;
  if(!(lag>=0 && lag<=3)) return null;
  const rows=new Map();
  for(const [key,v] of Object.entries(doc.players)){
    if(!/^\d+:\d+$/.test(key) || !Array.isArray(v) || v.length!==9 || !v.every(Number.isFinite) ||
       Math.abs(v[0]+v[1]-v[2])>.001 ||
       v.slice(3,6).some(x=>!Number.isInteger(x)||x<1||x>doc.count) ||
       v.slice(6).some(x=>x<0||x>100)) return null;
    const metric=i=>({value:v[i],rank:v[i+3],percentile:v[i+6]});
    rows.set(key,{offense:metric(0),defense:metric(1),total:metric(2)});
  }
  return (athlete,team)=>rows.get(String(athlete)+':'+String(team))??null;
}
if(typeof module!=='undefined'){
  module.exports={readCurrentImpact};
  if(require.main===module){
    const doc=JSON.parse(require('node:fs').readFileSync(process.argv[2]));
    const assert=require('node:assert/strict'),get=readCurrentImpact(doc,doc.through);
    assert(get);assert.equal(readCurrentImpact(doc,'stale'),null);
    for(const key of Object.keys(doc.players)){
      const [id,t]=key.split(':');
      assert(get(id,t));assert.equal(get(id,'wrong'),null);
    }
    console.log('Verified',doc.count,'ranked rows through',doc.through);
  }
}
