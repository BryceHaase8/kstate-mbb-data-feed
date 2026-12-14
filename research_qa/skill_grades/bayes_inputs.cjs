// Private research input. Redirect stdout to restricted scratch storage.
'use strict';
const [root,syn,cache]=process.argv.slice(2);
const get=n=>require('./'+n+'.cjs');
const read=(k,mod,build=()=>mod.load(root,syn))=>{
 if(cache)return require('v8').deserialize(require('fs').readFileSync(cache+'/'+k+'.bin'));
 const data=build();
 if(process.env.REPLAY_PRIVATE_DIR)require('fs').writeFileSync(
  process.env.REPLAY_PRIVATE_DIR+'/'+k+'.bin',require('v8').serialize(data),{mode:0o600});
 return data;
};
const players=get('synergy_pass').run(read('panel',null,()=>get('synergy_panel').panel(
 read('pass-temp',get('synergy_pass_data'))))).players;
const out=Object.fromEntries(Object.entries(players).map(([key,p])=>[key,{grades:
 ['shooting','threat','finishing','mid','making','pressure'].map(s=>p[s].grade),series:[],usage:[]}]));
const append=rows=>{
 if(new Set(rows.map(r=>r.key)).size!==5587||rows.length!==5587)throw Error('Roster mismatch');
 for(const r of rows)out[r.key].grades.push(r.grade);
};
for(const [k,n,src] of [['cr2','shot_creation_v02'],['play','playmaking_v01','playmaking_data'],
 ['vsel','shot_selection_v02'],['dm2','decision_v03'],['sec','security_v02','security_data']])
 append(get(n).run(read(k,get(src||n))).players);
const O=get('off_ball_v02'),minutes=read('off2',O);
append(O.score(minutes,O.fit(minutes)));
const U=get('role_usage_v02'),D={minutes,screen:read('sr',get('screening_data')),post:read('post',get('post_data'))};
const end='2026-12-10',latest=get('perimeter_validation').latest,roles=U.score(D,U.fit(D),end);
function series(a,field,ppc,later){
 const extra=new Map(later?.map(p=>[p.key,p.reports[latest.through]]));
 for(const p of a)out[p.key].series.push(['2026-12-07','2026-12-08','2026-12-09',end,latest.through].map(date=>{
  const r=(extra.get(p.key)&&date===latest.through?extra.get(p.key):p.reports[date])?.[field];
  if(ppc){
   const y=get('screening_v01').points(r);
   return y===null?null:[y,r.n];
  }
  const c=get('perimeter_v01').counts(r);
  return c?[c.n-c.y,c.n]:null;
 }));
}
for(const k of ['screen','post']){
 append(roles[k]);
 for(const r of roles[k])out[r.key].usage.push(r.usage);
 series(D[k],'all',true,get(k==='screen'?'screening_data':'post_data').load(root,syn,[latest]));
}
for(const [k,n,f] of [['pdnew','perimeter_v02','drive'],['int','interior_v01','post']]){
 const M=get(n),a=read(k,M);
 append(M.score(a,M.fit(a),end));
 series(a,f,false);
}
process.stdout.write(JSON.stringify(out));
