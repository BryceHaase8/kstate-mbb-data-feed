// Inject the approved labels into the standalone adapter at build time.
const fs=require('node:fs'),file=process.argv[2],labels=require('./role_labels.json');
const src=fs.readFileSync(file,'utf8');
if(!src.includes('const job=refresh();'))throw Error('Expected original grade widget');
const code=`
  const names=${JSON.stringify(labels)};
  const known=(group,k)=>typeof k==='string'&&Object.hasOwn(names[group],k);
  function validRole(r){
    return r&&[r.primary,r.secondary].every(k=>k===null||known('offense',k))&&
      (r.creation===null||known('creation',r.creation))&&
      [r.defense,r.alternate].every(a=>Array.isArray(a)&&a.length<=3&&a.every(k=>known('matchup',k)))&&
      r.tags&&Object.keys(names.tags).every(k=>[true,false,null].includes(r.tags[k]));
  }
  function roleMarkup(key){
    const r=roles?.players[key];
    if(!r)return '';
    const parts=[
      ['Offense',[r.primary,r.secondary].filter(Boolean).map(k=>names.offense[k]).join(' · ')],
      ['Creation',names.creation[r.creation]],
      ['Guards',r.defense.map(k=>names.matchup[k]).join(' / ')],
      ['Also guards',r.alternate.map(k=>names.matchup[k]).join(' / ')],
      ['Traits',Object.keys(names.tags).filter(k=>r.tags[k]).map(k=>names.tags[k]).join(' · ')]
    ].filter(([,v])=>v);
    if(!parts.length)return '';
    return '<section class="overview-card"><div class="overview-intro"><strong>Roles</strong><span>Through '+roles.through+'</span></div>'+
      parts.map(([k,v])=>'<div class="overview-metric-top"><span>'+k+'</span><strong>'+v+'</strong></div>').join('')+'</section>';
  }
  const roleUrl=url.replace('grades.json','roles.json');
`;
const refresh=src.slice(src.indexOf('  function refresh()'),src.indexOf('  async function render'))
  .replace(/    if\(!latest&&root.PortalGradeBackup\)[\s\S]*?\n    }/,'')
  .replace('refresh()', 'refreshRoles()').replace('fetch(url','fetch(roleUrl')
  .replace(/latest/g,'roles').replace(/pending/g,'rolePending').replace(/checked/g,'roleChecked')
  .replace('check(await res.json())','await res.json();\n        if(batch.version!==1||batch.season!==2027||!/^20[0-9]{2}-[0-9]{2}-[0-9]{2}$/.test(batch.through)||typeof batch.through!=="string"||batch.count<5500||Object.keys(batch.players).length!==batch.count||!Object.entries(batch.players).every(([k,r])=>/^[0-9]+:[0-9]+$/.test(k)&&validRole(r)))throw Error("Invalid roles")');
fs.writeFileSync(file,src.replace('  async function render',code+'  let roles=null,rolePending=null,roleChecked=0;\n'+refresh+'  async function render')
  .replace('const job=refresh();','const job=refresh(), roleJob=refreshRoles();')
  .replace('valid(record)?markup(record)','valid(record)?roleMarkup(key)+markup(record)')
  .replace('show(await job);','show(await job);\n    await roleJob;\n    if(latest)show(latest);')
  .replace('Uses only the public DI grade feed.', 'Uses public DI grades and roles.'));
