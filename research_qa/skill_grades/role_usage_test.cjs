'use strict';
const assert=require('node:assert/strict'),U=require('./role_usage_v02.cjs');
const S=require('./screening_v01.cjs');
function test(a){
 const m=U.fit(a),out=U.score(a,m);
 assert.deepEqual(U.score(a,JSON.parse(JSON.stringify(m))),out);
 for(const [k,rows] of Object.entries(out)){
  assert.equal(new Set(rows.map(r=>r.key)).size,5587);
  assert.equal(rows.length,5587);
  for(const r of rows){
   assert(Number.isInteger(r.grade)&&r.grade>=0&&r.grade<=r.efficiencyGrade);
   if(r.minutes<=100||r.usage==='unknown'||r.per40>=m[k].rate)assert.equal(r.deduction,0);
   if(r.minutes>=300&&r.usage==='inferred_low')assert.equal(r.grade,35);
   if(r.percentile!==null)assert(r.percentile>=0&&r.percentile<=100);
  }
  const run=(min,n,known=true,role=0)=>U.adjust({key:'x',grade:55},{key:'x',min,n,known,role},m[k]).grade;
  assert.deepEqual([50,100,150,200,250,300,400].map(t=>run(t,0)),[55,55,50,45,40,35,35]);
  assert.equal(run(300,0,false),55);
  for(let j=1;j<=60;j++)assert(run(300,j)>=run(300,j-1));
  const earlier=U.exposures(a,k,S.anchor),later=U.exposures(a,k,S.end);
  const compare=[false,true].map(low=>{
   const games=[];
   earlier.forEach((r,i)=>{
    const t=later[i];
    if(!r.known||!t.known||r.min<100||t.min<=r.min||t.n<r.n)return;
    const adjusted=U.adjust({key:r.key,grade:55},r,m[k]);
    if((adjusted.deduction>0)===low)games.push({min:t.min-r.min,n:t.n-r.n});
   });
   return [games.length,40*S.sum(games,r=>r.n)/S.sum(games,r=>r.min)];
  });
  console.log(k,"next day unchanged vs adjusted",compare);
  const thin=rows.filter(r=>r.minutes>=200&&r.n<=2);
  const zero=thin.filter(r=>!r.n);
  console.log(k,{thin:thin.length,before:thin.filter(r=>r.efficiencyGrade>=55).length,after:thin.filter(r=>r.grade>=55).length,
   zero:zero.length,inferred:zero.filter(r=>r.deduction).length,changed:rows.filter(r=>r.deduction).length});
 }
 return out;
}
module.exports={test};
if(require.main===module)test(U.load(...process.argv.slice(2)));
