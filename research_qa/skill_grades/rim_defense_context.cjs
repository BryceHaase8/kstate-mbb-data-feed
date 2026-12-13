'use strict';
// Private supporting context only. All-chance rim frequencies, never defender FG%.
const D=require('./perimeter_data.cjs'),{latest}=require('./perimeter_validation.cjs');
function context(root,syn){
 const a=D.load(root,syn,[latest],{drive:'Actions/Drives',big:'Matchups/Bigs'});
 return Object.fromEntries(a.map(p=>[p.key,p.reports[latest.through]??{}]));
}
module.exports={context};
if(require.main===module)console.log(JSON.stringify(context(...process.argv.slice(2))));
