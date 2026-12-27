const power=new Set(('103 25 228 150 52 59 97 2390 152 153 87 221 2567 24 183 258 259 154 '+ // ACC
'9 12 239 252 2132 38 248 66 2305 2306 197 2628 2641 2116 254 277 '+
'356 84 2294 120 130 127 135 158 77 194 204 213 2509 164 26 30 264 275 '+
'2086 41 156 305 46 269 2507 2550 2599 222 2752 '+
'333 8 2 57 61 96 99 344 142 201 145 2579 2633 251 245 238').split(' '))
const fs=require('node:fs'),assert=require('node:assert/strict'),market=require('./market'),build=require('./value')
const read=f=>JSON.parse(fs.readFileSync(process.argv[2]+'/'+f+'.json'))
const nil=read('stock-v6'),r=read('roster-2028'),profiles=read('profiles'),bio=read('data/roster_2027_advanced'),fit=read('system-fit'),impact=read('impact')
assert.equal(r.season,2028)
assert.equal(nil.season,2027)
assert.equal(r.through,nil.through)
assert.equal(r.through,impact.through)
const logs={}
for(let i=0;i<128;i++){
 const g=read('public/portal_game_logs_2027/games_'+String(i).padStart(3,'0'))
 assert.equal(g.fields[9],'minutes')
 Object.assign(logs,g.players)
}
const held=new Set(nil.held.map(String)),years=new Map(bio.players.map(p=>[p[0]+':'+p[2],p[6]]))
const slots=['Guard','Guard','Wing','Forward','Big'],rows=[],eligible=[]
for(const [id,[o,d]] of Object.entries(r.players).sort(([a],[b])=>Number(a.split(':')[0])%7919-Number(b.split(':')[0])%7919)){
 const [pid,team]=id.split(':'),school=bio.teams[team],v=nil.prices[pid],pos=profiles.players[id]?.position
 if(!school||held.has(pid)||!v||!fit.players[id]||!impact.players[id]||!slots.includes(pos))continue
 const games=(logs[pid]||[]).filter(g=>g[3]===school&&g[2]<=r.through)
 const p={id,school,pos,v,tier:power.has(team)?'power':'otherDI',impact:(o+d)*r.scale+(r.offset[0]+r.offset[1])/5,gp:games.length,min:games.reduce((s,g)=>s+g[9],0)}
 assert(Number.isFinite(p.impact)&&Number.isFinite(p.min)&&Number.isSafeInteger(v)&&v>0)
 rows.push(p)
 if(years.get(id)>0&&p.gp)eligible.push(p)
}
assert(eligible.length>4000)
const ref=rows.filter(p=>p.tier==='power'),sum=f=>ref.reduce((s,p)=>s+f(p),0)
const scale=.7/(sum(p=>market(p.v,p.tier,70))/sum(p=>p.v)-1)
assert(scale>0&&Number.isFinite(scale))
const target=Object.entries(r.teams).filter(([k])=>k!=='2306').map(([,v])=>v[0]+v[1]).sort((a,b)=>b-a)[50]
const levels={none:0,conservative:25,moderate:45,base:70,elevated:100,aggressive:125}
const feed={schema:1,season:2028,through:r.through,asOf:nil.asOf,profilesThrough:profiles.through,fitThrough:fit.through,reserve:525000,target,levels:{},players:{}}
for(const p of eligible)feed.players[p.id]={slot:slots.indexOf(p.pos)+1,mpg:p.min?Math.min(40,p.min/p.gp):null,impact:p.impact,prices:[]}
for(const [name,rate] of Object.entries(levels)){
 const price=p=>market(p.v,p.tier,rate*scale)
 const model=build(eligible,{target,games:[[0,0]],coef:[0,0]},price,50e6)
 assert(model&&model.stats.every(s=>s.n>=5))
 feed.levels[name]={index:Object.keys(feed.levels).length,cost:model.cost,gap:(50e6-feed.reserve-model.cost)/model.unit,slots:model.stats.map(s=>[s.c,s.i])}
 for(const p of eligible){
 const a=feed.players[p.id].prices,v=price(p)
 assert(Number.isSafeInteger(v)&&v>=(a.at(-1)||p.v))
 a.push(v)
 }
}
fs.writeFileSync(process.argv[3],JSON.stringify(feed))
console.log(feed.through,feed.asOf,eligible.length,target,feed.levels.base.cost)
