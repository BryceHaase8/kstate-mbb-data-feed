import assert from 'node:assert/strict';
import {loadProfiles} from './website_profiles.mjs';
import {readFileSync} from 'node:fs';
const [grades,data] = process.argv.slice(2).map(path=>JSON.parse(readFileSync(path)));
const fake = body => async () => ({ok:true,json: async () => body});
const find = await loadProfiles(grades,fake(data));
for(const [k,p] of Object.entries(data.players)) assert.deepEqual(find(...k.split(':')),p);
assert.equal(find(5103590,0),null);
assert.equal(find(5103590,2306).archetype,'Combo Guard');
for(const f of [fake({...data,through:'2000-01-01'}),fake({...data,version:1}),fake(null),
    async()=>({ok:false}),async()=>{throw Error('offline')}]) {
  assert.equal((await loadProfiles(grades,f))(5103590,2306),null);
}
console.log('PASS',data.count,'lookups, mismatched team, date, version, malformed and unavailable feed');
