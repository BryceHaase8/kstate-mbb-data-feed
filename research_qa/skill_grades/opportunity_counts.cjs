// Reuse only reconciled Synergy reports in the current private snapshot.
const fs=require('fs'),v8=require('v8');
const [folder,date]=process.argv.slice(2);
const rows={};
for(const [i,k,field] of [[9,'dm2',null],[12,'sr','all'],[13,'post','all'],[14,'pdnew','drive'],[15,'int','post']]){
 const data=v8.deserialize(fs.readFileSync(folder+'/'+k+'.bin'));
 for(const p of data){
  const r=p.reports[date]||{},a=r[field];
  let n;
  if(i===9)n=Math.max(0,...Object.values(r).map(o=>o?.n||0));
  else if(i<=13)n=require('./screening_v01.cjs').points(a)==null?0:a.n;
  else n=require('./perimeter_v01.cjs').counts(a)?.n||0;
  if(n>0&&n<1000)(rows[p.key]??={})[i]=n;
 }
}
process.stdout.write(JSON.stringify(rows));
