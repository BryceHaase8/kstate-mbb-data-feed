'use strict';
const assert=require('node:assert/strict');
const {load}=require('./post_data.cjs');
// Reuse the exposure estimator with terminal post possessions as the sole denominator.
const V=require('./screening_v01.cjs');
const minimum=15;
function fit(a){return {...V.fit(a,minimum),target:'postPPP'};}
function score(a,m,date=V.end){
 assert.equal(m.target,'postPPP');
 return V.score(a,m,date,minimum).map(({ppc,context,...p},i)=>({
  ...p,expectedPostPPP:ppc,context:a[i].reports[date]??{}
 }));
}
function shares(r){
 const t=r.tracking;
 if(!t?.n)return {};
 const out={};
 for(const keys of [['deep','mid','high','far'],['doubled','single'],['pass','dribble']]){
  if(V.sum(keys,k=>r[k]?.n??0)!==t.n)continue;
  for(const k of keys)out[k]=(r[k]?.n??0)/t.n;
 }
 return out;
}
module.exports={load,fit,score,shares,minimum};
