// Offline follow-up using the exact parent experiment and the same 500 rotations.
const src=require('fs').readFileSync('audit.cjs','utf8').split("fs.writeFileSync('results.json'")[0]
Function('require',src+';('+trial.toString()+')()')(require)
function trial(){
 const output={levels:{},trials:[]}
 for(const A of [10,11,12])for(const k of [Infinity,0,.5,1,2]){
 const mode=Number.isFinite(k)?k===0?'fixed':'limit'+k:'current'
 const effective=b=>b<=A||!Number.isFinite(k)?b:A+k*(b-A)/(k+b-A)
 function value(pl,p,j,m,b){
 const [c,i]=pl.slots[j-1],s=(p.impact-i)*m/40/pl.gap
 return m*c+s*((s<0?effective(b):b)*M-feed.reserve-pl.cost)
 }
 const t={A,mode}
 for(const [level,pl] of Object.entries(feed.levels)){
 const stats=[]
 for(const b of budgets.filter(b=>b*M>pl.cost+feed.reserve)){
 let missing=0,unchanged=0,recovered=0,falls=0,cross=0
 const changes=[]
 for(const [id,p] of rows){
 const q=value(pl,p,p.slot,p.mpg,b),live=model(feed,b*M,level).quote(id).value
 const v=q<0?null:round(q)
 if(p.impact>=pl.slots[p.slot-1][1]||b<=A||mode==='current')assert.equal(v,live)
 missing+=v===null;unchanged+=v===live;recovered+=live===null&&v!==null
 if(v!==null&&live!==null){
 assert(v>=live)
 changes.push(v-live)
 cross+=live<p.prices[pl.index]&&v>=p.prices[pl.index]
 }
 const prev=value(pl,p,p.slot,p.mpg,11)
 if(b>11&&prev>=0&&q>=0&&round(q)<round(prev))falls++
 }
 const gap=teams.map(team=>sum(team.map(({p,j,m})=>value(pl,p,j,m,b)))+feed.reserve-b*M)
 const item={b,missing,unchanged,recovered,falls,cross,changes:dist(changes),gap:dist(gap)}
 stats.push(item)
 if(level==='base'&&b===13)t.at13=item
 }
 if(A===11)(output.levels[level]??={})[mode]=stats
 }
 t.six=six.map(([name,id,j,m])=>[name,...[11,12,13].map(b=>round(value(plan,feed.players[id+':2306'],j,m,b)))])
 output.trials.push(t)
 }
 fs.writeFileSync('downside.json',JSON.stringify(output,null,2))
}
