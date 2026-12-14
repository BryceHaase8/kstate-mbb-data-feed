const fs=require('node:fs');
const overlap=new Function(fs.readFileSync(__dirname+'/overlap.js','utf8')+';return overlap')();
module.exports={overlap,profiles,patterns};
function profiles(year,shards){
 const sums=new Map();
 for(const s of shards)for(const [id,rows] of Object.entries(s.players)){
  for(const r of rows){
   if(r[0]!==year||r[9]<=0)continue;
   const key=id+':'+r[3],a=sums.get(key)||[0,0,0,0,0,0];
   [9,12,19,13,14,24].forEach((j,k)=>a[k]+=r[j]);
   sums.set(key,a);
  }
 }
 const keys=['pass','shoot','steal','block','board'];
 const scores=new Map([...sums].map(([id,[min,...stats]])=>[id,stats.map((v,j)=>40*(v+[8,4,4,2,16][j])/(min+160))]));
 const threshold=keys.map((_,j)=>{
  const a=[...scores.values()].map(s=>s[j]).sort((a,b)=>a-b);
  return a[Math.floor(a.length*.75)];
 });
 return id=>keys.filter((_,j)=>scores.get(id)?.[j]>=threshold[j]);
}
function patterns(items,mins,lookup){
 const rows=items.map(x=>({min:mins.get(x.entry.entryId),skills:lookup(x.entry.entryId+':'+x.raw.t)})).filter(r=>r.min);
 const out={};
 for(const k of ['pass','shoot','steal','block','board'])out[k]=rows.reduce((s,p)=>s+(p.skills.includes(k)?p.min:0),0);
 for(const [k,a] of Object.entries({spacing:['pass','shoot','shoot','shoot'],handlers:['pass','pass'],cover:['steal','block'],glass:['block','board']}))out[k]=overlap(rows,a);
 return out;
}
