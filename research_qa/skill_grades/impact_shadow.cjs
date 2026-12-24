// QA only. Deliberately no automatic fallback to a different player or season.
function readShadow(doc, athlete, team, through) {
  if (doc?.schema !== 1 || doc.season !== 2027 || doc.status !== 'research-only' ||
      doc.destination !== 'Kansas State Wildcats' || doc.through !== through ||
      doc.fields?.join(',') !== 'currentContext,destinationBoxProxy' ||
      doc.components?.join(',') !== 'offense,defense,total') return null;
  const row = doc.players?.[String(athlete)+':'+String(team)];
  const valid = v => Array.isArray(v) && v.length === 3 && v.every(Number.isFinite) &&
    Math.abs(v[0]+v[1]-v[2]) < .001;
  if (!Array.isArray(row) || row.length !== 2 || !valid(row[0]) ||
      (row[1] !== null && !valid(row[1]))) return null;
  return {currentContext: row[0], destinationBoxProxy: row[1]};
}
module.exports = {readShadow};
if (require.main === module) {
  const assert = require('node:assert/strict');
  const doc = JSON.parse(require('node:fs').readFileSync(process.argv[2]));
  let projected = 0;
  for (const key of Object.keys(doc.players)) {
    const [id,team] = key.split(':');
    const row = readShadow(doc,id,team,doc.through);
    assert(row);
    assert.equal(row.destinationBoxProxy===null,team==='2306');
    if (row.destinationBoxProxy) projected++;
    assert.equal(readShadow(doc,id,team,'stale'),null);
    assert.equal(readShadow(doc,id,'unknown',doc.through),null);
  }
  console.log('Validated',Object.keys(doc.players).length,'players and',projected,'destination rows');
}
