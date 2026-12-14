'use strict';
// Internal display experiment. Keep native forecasts and role deductions separate.
const assert=require('node:assert/strict');
const S=require('./screening_v01.cjs'),U=require('./role_usage_v02.cjs'),
 P=require('./perimeter_v02.cjs'),I=require('./interior_v01.cjs'),
 V=require('./perimeter_v01.cjs'),{rating}=require('./shot_making_v01.cjs');
const {sum,held,anchor,end}=S;
const minimum={screen:30,perimeter:20,interior:10};
const map=a=>new Map(a.map(r=>[r.key,r]));
const mean=(a,f)=>sum(a,f)/a.length;
function fitScale(rows,skill){
 const ref=rows.filter(r=>!held(r)&&r.n>=minimum[skill]);
 assert(ref.length>100);
 const rms=Math.sqrt(mean(ref,r=>r.signal**2));
 assert(rms>0&&rms<1);
 return {skill,rms};
}
function display(row,scale,mode){
 if(mode==='current')return row.grade;
 const factor=mode==='full'?1/scale.rms:1/Math.sqrt(scale.rms);
 // Keep neutral at 55. For screening, use the original nonlinear PPC knots.
 const g=row.knots?rating(row.center+factor*row.signal*row.unit,row.knots):
                   P.gradeZ(row.signal*factor);
 return Math.max(0,g-row.deduction);
}
function rows(skill,a,m,date){
 if(skill==='screen'){
  const x=U.exposures(a,skill,date),base=m.base;
  const knot=g=>base.scale.find(t=>t[1]===g)[0];
  const unit=(knot(70)-knot(40))/1.348;
  return S.score(a.screen,base,date).map((r,i)=>({
   ...U.adjust(r,x[i],m),signal:((r.ppc??base.mu)-base.mu)/unit,
   center:base.mu,unit,knots:base.scale
  }));
 }
 return (skill==='perimeter'?P:I).score(a,m,date).map(r=>({...r,deduction:0,
  signal:skill==='perimeter'?((r.parts.drive?.z??0)+(r.parts.iso?.z??0))/2:r.parts.post?.z??0}));
}
function outcomes(a,k){
 return k==='screen'?S.delta(S.sample(a.screen,end),I.latest.through):
 I.future((k==='post'?I:V).sample(a,end),I.latest.through,k);
}
function forecasts(k,a,m,at){
 return outcomes(a,k).map(r=>{
  const row=at.get(r.p.key),screen=k==='screen',c=screen?r:row.parts[k];
  const raw=c.y/c.n,prior=screen?m.base.mu:c.baseline;
  const weight=screen?c.n/(c.n+m.base.k):c.reliability;
  const native=screen?row.ppc:k==='post'?row.forecast:c.expected;
  const adjust=t=>prior+(raw-prior)*weight/(weight+t*(1-weight));
  assert(Math.abs(adjust(1)-(screen?native:c.expected))<1e-8);
  return {...r,row,raw,prior,native,weaker:adjust(.5),stronger:adjust(2)};
 });
}
function validate(data,k){
 const heldRows=data.filter(r=>held(r.p));
 const metric=(r,f)=>k==='screen'?(r[f]-r.target)**2:
   r.target*(1-r[f])**2+(1-r.target)*r[f]**2;
 const fields=['raw','prior','native','weaker','stronger'];
 const loss=(a,f)=>sum(a,r=>r.w*metric(r,f))/sum(a,r=>r.w);
 for(const a of [data,heldRows]){
  assert(a.length>20);
  console.log(k,a.length,sum(a,r=>r.w),...fields.map(f=>loss(a,f).toFixed(6)));
 }
 // Paired team bootstrap on held players, conditional on the frozen fit.
 const teams=new Map();
 for(const r of heldRows){
  const key=r.p.key.split(':')[1],b=teams.get(key)??[0,0,0,0];
  b[0]+=r.w;
  ['raw','weaker','stronger'].forEach((f,j)=>b[j+1]+=r.w*(metric(r,f)-metric(r,'native')));
  teams.set(key,b);
 }
 let seed=1214;
 const blocks=[...teams.values()],draws=[[],[],[]];
 for(let t=0;t<2000;t++){
  const total=[0,0,0,0];
  for(let i=0;i<blocks.length;i++){
   seed=(Math.imul(1664525,seed)+1013904223)>>>0;
   const b=blocks[Math.floor(seed/2**32*blocks.length)];
   b.forEach((v,j)=>total[j]+=v);
  }
  draws.forEach((d,j)=>d.push(total[j+1]/total[0]));
 }
 console.log('intervals',...draws.map(d=>{
  d.sort((x,y)=>x-y);return [d[50],d[1949]].map(v=>v.toFixed(6)).join('/');
 }));
}
// Freeze the two parts together. Only the integer grade leaves this adapter.
function fitCandidate(skill,a){
 const m=skill==='screen'?U.fit(a).screen:skill==='perimeter'?P.fit(a):I.fit(a);
 return {model:m,scale:fitScale(rows(skill,a,m,anchor),skill)};
}
function scoreCandidate(a,fit,date){
 const {scale,model}=fit;
 assert(date&&scale.skill in minimum);
 return rows(scale.skill,a,model,date).map(r=>({key:r.key,grade:display(r,scale,'partial')}));
}
function movement(skill,a,m,current,scale){
 const model=JSON.parse(JSON.stringify({model:m,scale}));
 const prior=map(scoreCandidate(a,model,end));
 assert.equal(prior.size,5587);
 const next=skill==='screen'?end:I.latest.through;
 const follow=scoreCandidate(a,model,next);
 assert.deepEqual(follow,scoreCandidate(a,{model:m,scale},next));
 assert(follow.every(r=>Object.keys(r).join(',')==='key,grade'&&Number.isInteger(r.grade)&&r.grade>=0&&r.grade<=100));
 const pool=rows(skill,a,m,next);
 const grades=map(follow);
 for(const r of current)assert.equal(prior.get(r.key).grade,display(r,scale,'partial'));
 const peak=pool.filter(r=>grades.get(r.key).grade>=90);
 console.log('snapshot',next,Math.max(...follow.map(r=>r.grade)),peak.length,peak.filter(r=>r.n<minimum[skill]).length);
 const old=map(skill==='screen'?rows(skill,a,m,anchor):current);
 const more=pool.filter(r=>r.n>old.get(r.key).n);
 for(const sparse of [true,false]){
  const part=more.filter(r=>(old.get(r.key).n<minimum[skill])===sparse);
  const change=r=>Math.abs(grades.get(r.key).grade-display(old.get(r.key),scale,'partial'));
  console.log('movement',sparse,part.length,mean(part,change).toFixed(2),part.filter(r=>change(r)>=15).length);
 }
}
function review(skill,a,m,expected){
 const early=rows(skill,a,m,anchor),current=rows(skill,a,m,end),at=map(current);
 const scale=fitScale(early,skill);
 assert.deepEqual(fitCandidate(skill,a),{model:m,scale});
 assert.deepEqual(fitScale(early.map(r=>held(r)?{...r,signal:100}:r),skill),scale);
 assert.equal(at.size,5587);
 const keys=skill==='perimeter'?['drive','iso']:[skill==='screen'?'screen':'post'];
 const samples=keys.map(k=>forecasts(k,a,m,at));
 const before=map(early);
 console.log(skill);
 movement(skill,a,m,current,scale);
 for(const mode of ['current','partial','full']){
  const grade=r=>display(r,scale,mode);
  const pool=current.filter(r=>r.n>=minimum[skill]);
  const changes=current.filter(r=>r.n>before.get(r.key).n);
  const shift=r=>Math.abs(grade(r)-grade(before.get(r.key)));
  for(const r of current){
   assert.equal(r.grade,expected[r.key].grades[{screen:12,perimeter:14,interior:15}[skill]]);
   assert(Number.isInteger(grade(r))&&grade(r)>=0&&grade(r)<=100);
   if(r.signal===0)assert.equal(grade(r),55-r.deduction);
  }
  const high=current.filter(r=>grade(r)>=90);
  console.log(mode,Math.min(...current.map(grade)),Math.max(...current.map(grade)),pool.length,
   high.length,high.filter(r=>r.n<minimum[skill]).length,changes.length,
   mean(changes,shift).toFixed(2),changes.filter(r=>shift(r)>=15).length);
  for(const data of samples){
   const bands=[g=>g<45,g=>g>=45&&g<65,g=>g>=65];
   if(mode==="partial")console.log("held bands",...bands.map(f=>{const q=data.filter(r=>held(r.p)&&f(grade(r.row))),n=sum(q,r=>r.w);return n+":"+(sum(q,r=>r.target*r.w)/n).toFixed(3);}));
   console.log('bands',...bands.map(f=>{
    const q=data.filter(r=>f(grade(r.row))),n=sum(q,r=>r.w);
    return n+':'+(sum(q,r=>r.target*r.w)/n).toFixed(3);
   }));
  }
 }
 samples.forEach((data,i)=>validate(data,keys[i]));
}
module.exports={fitCandidate,scoreCandidate};
if(require.main===module){
 const [root,syn,folder,cache]=process.argv.slice(2);
 const read=(k,load)=>cache?require('v8').deserialize(require('fs').readFileSync(folder+'/'+k+'.bin')):load();
 const expected=JSON.parse(require('fs').readFileSync(folder+'/inputs.json'));
 const a=cache?{screen:read('sr'),post:read('post'),minutes:read('off2')}:U.load(root,syn);
 const later=map(require('./screening_data.cjs').load(root,syn,[I.latest]));
 for(const p of a.screen)Object.assign(p.reports,later.get(p.key).reports);
 review('screen',a,U.fit(a).screen,expected);
 for(const [skill,k,M] of [['perimeter','pdnew',P],['interior','int',I]]){
  const b=read(k,()=>M.load(root,syn));
  review(skill,b,M.fit(b),expected);
 }
}
