// Current Impact candidate reader. Return null for untrusted or unavailable rows.
function currentImpact(doc, athlete, team, through) {
  if (doc?.schema!==1 || doc.model!=='current-v4-rc2' || doc.season!==2027 ||
      doc.status!=='research-only' || !through || doc.through!==through ||
      !Array.isArray(doc.components) || doc.components.join(',')!=='offense,defense,total') return null;
  const v=doc.players?.[String(athlete)+':'+String(team)];
  if (!Array.isArray(v) || v.length!==3 || !v.every(Number.isFinite) ||
      Math.abs(v[0]+v[1]-v[2])>.001) return null;
  return {offense:v[0],defense:v[1],total:v[2]};
}
module.exports={currentImpact};
if(require.main===module){
  const doc=JSON.parse(require('node:fs').readFileSync(process.argv[2]));
  const assert=require('node:assert/strict');
  assert(Object.keys(doc.players).length);
  for(const key of Object.keys(doc.players)){
    const [id,team]=key.split(':');
    assert(currentImpact(doc,id,team,doc.through));
    assert.equal(currentImpact(doc,id,'bad',doc.through),null);
    assert.equal(currentImpact(doc,id,team,'stale'),null);
  }
  console.log('Current Impact rows verified',Object.keys(doc.players).length);
}
