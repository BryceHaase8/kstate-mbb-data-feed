// Private validation only. Freeze decision role and destination values before the test.
const [root,syn]=process.argv.slice(2);
const pins=[{through:'2026-12-13',pin:'5d7f6e21c0fc9493112af8a7ded78d70de1a393a'},{through:'2026-12-15',pin:'12f3b9a9a45b9e52cc093dad98f400b0c0474081'}];
const out={};
for(const [j,k,field] of [[12,'screening','all'],[13,'post','all'],[14,'perimeter','drive'],[15,'interior','post']]){
 for(const p of require('./'+k+'_data.cjs').load(root,syn,pins)){
  const [a,b]=pins.map(d=>{
   const r=p.reports[d.through]?.[field];
   if(j<=13){const y=require('./screening_v01.cjs').points(r);return y==null?null:[y,r.n];}
   const c=require('./perimeter_v01.cjs').counts(r);return c?[c.n-c.y,c.n]:null;
  });
  if(!a||!b)continue;
  const n=b[1]-a[1],y=b[0]-a[0];
  if(n>0&&y>=0&&y<=(j<=13?4:1)*n)(out[p.key]??={})[j]=[y,n];
 }
}
const D=require('./decision_data.cjs'),V=require('./decision_v01.cjs');
const people=D.load(root,syn,{},[...require('./shot_context_data.cjs').snapshots,pins[0]]);
const {models}=V.fit(people);
for(const p of D.load(root,syn,{},pins)){
 const family=V.profile(p,models,pins[0].through).primary;
 const m=models[Math.floor((Number(p.key.split(':')[0])%128)/32)][family];
 const [a,b]=pins.map(d=>p.reports[d.through]?.[family]);
 if(!m||!a||!b||b.n<=a.n||b.n>=1000)continue;
 let n=0,y=0;
 for(const [label,value] of Object.entries(m.values)){
  const count=q=>Math.round(q.n*q.mix[label]);
  const delta=count(b)-count(a);
  if(!Number.isInteger(delta)||delta<0){n=-1;break}
  n+=delta;y+=delta*(value-m.mean);
 }
 if(n>0&&n<=b.n-a.n)(out[p.key]??={})[9]=[y,n];
}
process.stdout.write(JSON.stringify(out));
