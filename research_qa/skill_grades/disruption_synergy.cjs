'use strict';
// Inspect each marginal report separately. Sparse tags are not zero disruption.
const {load}=require('./perimeter_data.cjs'),{latest}=require('./perimeter_validation.cjs');
const {counts}=require('./perimeter_v01.cjs');
const a=load(...process.argv.slice(2,4),[latest]);
for(const k of ['drive','screen','iso']){
 const rows=a.map(p=>counts(p.reports[latest.through]?.[k])).filter(Boolean);
 console.log(k,rows.length,rows.reduce((n,r)=>n+r.n,0),rows.reduce((n,r)=>n+r.turnover,0));
}
