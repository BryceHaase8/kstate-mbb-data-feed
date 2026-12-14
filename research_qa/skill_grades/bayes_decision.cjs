// Private destination value per classified action, centered within family.
// Freeze the primary action and peer values on Dec 7 to avoid future role selection.
const D=require('./decision_data.cjs'),V=require('./decision_v01.cjs');
const {snapshots}=require('./shot_context_data.cjs'),{latest}=require('./perimeter_validation.cjs');
const people=D.load(process.argv[2],process.argv[3],{},[snapshots[0],snapshots.at(-1),latest]);
const {models}=V.fit(people),out={};
for(const p of people){
 const family=V.profile(p,models,D.first).primary;
 const m=models[Math.floor((Number(p.key.split(':')[0])%128)/32)][family];
 const reports=[D.first,D.last,latest.through].map(d=>p.reports[d]?.[family]);
 function interval(r,previous){
  if(!m||!r||r.n>=1000||r.n<=(previous?.n??0))return [0,0];
  let n=0,y=0;
  for(const [label,value] of Object.entries(m.values)){
   const count=q=>q?Math.round(q.n*q.mix[label]):0;
   const delta=count(r)-count(previous);
   if(!Number.isInteger(delta)||delta<0)return [0,0];
   n+=delta;
   y+=delta*(value-m.mean);
  }
  return n<=r.n-(previous?.n??0)?[y,n]:[0,0];
 }
 const [a,b,c]=reports;
 out[p.key]=[interval(a),interval(b,a),b?interval(c,b):[0,0],interval(b)];
}
process.stdout.write(JSON.stringify(out));
