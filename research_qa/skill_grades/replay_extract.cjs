// Run in private scratch. Isolate the pinned research loaders from the fit modules.
'use strict';
const fs=require('node:fs'),path=require('node:path'),v8=require('node:v8');
const [root,syn,dir]=process.argv.slice(2).map(x=>path.resolve(x));
const {GRADE_ESPN:espn='18f2a5ae04298512fd460d8a055edeec38719d36',GRADE_SYN:synPin='e006e239741996346332f9e7346333bb2e419d51',GRADE_DATE:day='2026-12-12'}=process.env;
if(![espn,synPin].every(v=>/^[a-f0-9]{40}$/.test(v))||!/^20[0-9]{2}-[0-9]{2}-[0-9]{2}$/.test(day))throw Error('Invalid snapshot');
const dest=path.join(dir,'modules');
fs.mkdirSync(dest,{recursive:true,mode:0o700});
for(const file of fs.readdirSync(__dirname).filter(f=>f.endsWith('.cjs'))){
 let src=fs.readFileSync(path.join(__dirname,file),'utf8');
 if(!file.startsWith('replay_')){
  src=src.replaceAll('f83b6961d06270bcdd20068c131fa5a612df60ce',espn)
   .replaceAll('e4d71d726cb5a88cef166ea96064e8c9bde6547c',synPin);
  if(['shot_context_data.cjs','shot_creation_data.cjs','shot_selection_v01.cjs'].includes(file))
   src=src.replaceAll("through:'2026-12-10'",`through:'${day}'`).replaceAll("'2026-12-10']",`'${day}']`).replaceAll("d<='2026-12-10'",`d<='${day}'`);
 }
 fs.writeFileSync(path.join(dest,file),src);
}
const jobs={pdnew:'perimeter_data',int:'interior_data',pass:'synergy_pass_data',cr2:'shot_creation_v02',play:'playmaking_data',vsel:'shot_selection_v02',dm2:'decision_v03',sec:'security_data',off2:'off_ball_v02',sr:'screening_data',post:'post_data'};
for(const [k,name] of Object.entries(jobs)){
 if(process.env.ONLY&&k!==process.env.ONLY)continue;
 try{
  const data=require(path.join(dest,name+'.cjs')).load(root,syn,...(['int','pdnew'].includes(k)?[[{through:day,pin:synPin}]]:[]));
  fs.writeFileSync(path.join(dir,k+'.bin'),v8.serialize(data),{mode:0o600});
  console.log(k,'loaded');
 }catch(e){console.error(k,e.stack.slice(0,450));process.exitCode=1;}
}
