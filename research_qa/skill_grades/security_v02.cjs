// Development lock. Keep v0.1 grades and expose their evidence sensitivity.
'use strict';
const V=require('./security_v01.cjs'),{last}=require('./decision_data.cjs');
const {rating}=require('./shot_making_v01.cjs');
function score(people,model,date=last){
 return V.score(people,model,date).map((p,i)=>{
  const source=people[i];
  // Replace prior performance with league expectation, retaining the same
  // returning-player shrinkage, grade anchors and Synergy adjustment.
  const prior=source.h?40*(V.expected(source.h,model.h)-source.h[2])/(source.h[0]+model.history):0;
  const shift=prior*model.returning/(model.returning+p.minutes);
  const neutralHistory=source.h&&p.minutes?rating(p.value-shift,model.points):null;
  return {...p,neutralHistory,unmatched:p.tov-p.attributed,unclassified:p.attributed-p.pass-p.lost,
   flags:{historySensitive:neutralHistory!==null&&Math.abs(p.grade-neutralHistory)>=15,
    sparse:p.minutes<100,workloadSensitive:Math.abs(p.grade-p.without)>=15,
    incompleteTypes:p.tov>p.pass+p.lost}};
 });
}
function run(people){
 const model=V.fit(people),players=score(people,model);
 const count=f=>players.filter(f).length;
 return {model,players,summary:{n:players.length,historySensitive:count(p=>p.flags.historySensitive),
  workloadSensitive:count(p=>p.flags.workloadSensitive),highSparse:count(p=>p.recheck),
  neutral:count(p=>p.evidence==='population')}};
}
module.exports={score,fit:V.fit,run};
if(require.main===module)console.log(run(require('./security_data.cjs').load(...process.argv.slice(2))).summary);
