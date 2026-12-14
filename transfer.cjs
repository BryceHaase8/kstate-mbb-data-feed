// Replay a move into each observed destination. No future team inputs.
const db=JSON.parse(require('fs').readFileSync('replay.json')), {translate}=require('./daily.js');
const assert=require('node:assert/strict');
function unique(b){
 const m=new Map();
 for(const [k,p] of Object.entries(b.people)){
   const [id,t]=k.split(/:(.*)/s);
   m.set(id,m.has(id)?null:{...p,t});
 }
 return m;
}
for(const period of ['early','full']){
 const rows=[],b=db['2025'+period],next=unique(db['2026full']);
 for(const [id,p] of unique(b)){
   const q=next.get(id);
   if(!p||!q||p.t===q.t||!b.teams[q.t])continue;
   const a=b.teams[p.t],t=b.teams[q.t],v=translate(p,a,t,b.avg);
   assert(translate(p,a,a,b.avg)===p&&v.transfer&&v.mpg>=0&&v.mpg<=40);
   const err=z=>[Math.abs(q.mpg-z.mpg),Math.abs(q.o-z.o),Math.abs(q.d-z.d),Math.abs(q.o+q.d-z.o-z.d)];
   rows.push({id,team:q.t,min:p.min,gap:t.adjEM-a.adjEM,old:err(p),updated:err(v)});
 }
 const mae=(r,k)=>[0,1,2,3].map(i=>+(r.reduce((s,x)=>s+x[k][i],0)/r.length).toFixed(3));
 for(const [name,r] of Object.entries({all:rows,up:rows.filter(x=>x.gap>=8),down:rows.filter(x=>x.gap<=-8),limited:rows.filter(x=>x.min<80)})){
   console.log(period,name,r.length,mae(r,'old'),mae(r,'updated'));
 }
 let seed=123;
 const groups=Object.values(Object.groupBy(rows,r=>r.team));
 for(const i of [0,3]){
   const sums=groups.map(g=>[g.length,g.reduce((s,r)=>s+r.old[i]-r.updated[i],0)]);
   const boot=Array.from({length:2000},()=>{
     let n=0,x=0;
     for(let j=0;j<sums.length;j++){
       seed=(1664525*seed+1013904223)>>>0;
       const [size,y]=sums[Math.floor(sums.length*seed/4294967296)];
       x+=y;n+=size;
     }
     return x/n;
   }).sort((a,b)=>a-b);
   console.log('paired improvement interval',i,boot[50].toFixed(3),boot[1949].toFixed(3));
 }
}
