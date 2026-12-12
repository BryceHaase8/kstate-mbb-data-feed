// Research-only in-season validation from verified ESPN game logs.
// Training and holdout are disjoint athlete shards; all target games occur after the cutoff.
const CUT='2026-11-21';
const fields=['season','gameId','date','team','opponent','homeAway','teamScore','opponentScore','started','minutes','pts','reb','ast','stl','blk','tov','pf','fgm','fga','threePm','threePa','ftm','fta','oreb','dreb'];
const int=n=>Number.isSafeInteger(n)&&n>=0;
const clamp=(x,l,h)=>Math.max(l,Math.min(h,x));
const zero=()=>({m:0,a:0,k:0,fa:0,fk:0,g:0});
function logs(shards,roster,history){
 const index=new Map();for(const p of roster.players){const id=String(p[0]);if(!index.has(id))index.set(id,[]);index.get(id).push({team:String(p[2]),name:p[1]})}
 const data=[],qa={shards:shards.length,players:0,unmatched:0,rejected:0,duplicateGames:0,eligible:0,returning:0};
 for(const s of shards){if(s.schemaVersion!==1||s.season!==2027||s.modulo!==128||JSON.stringify(s.fields)!==JSON.stringify(fields))throw Error('Game log schema');
  for(const [id,rs] of Object.entries(s.players)){qa.players++;if(+id%128!==s.shard||!Array.isArray(rs))throw Error('Shard mismatch');const keys=index.get(id);if(keys?.length!==1){qa.unmatched++;continue}const p=keys[0],teamName=roster.teams[p.team],early=zero(),late=zero(),seen=new Set();let bad=false;
   for(const r of rs){if(!Array.isArray(r)||r.length!==fields.length||r[0]!==2027||typeof r[1]!=='string'||!/^2026-\d\d-\d\d$/.test(r[2])||r[3]!==teamName||!Number.isFinite(r[9])||r[9]<0||![r[19],r[20],r[21],r[22]].every(int)||r[19]>r[20]||r[21]>r[22]){bad=true;break}
    if(seen.has(r[1])){bad=true;qa.duplicateGames++;break}seen.add(r[1]);if(!r[9])continue;
    const t=r[2]<=CUT?early:late;t.m+=r[9];t.k+=r[19];t.a+=r[20];t.fk+=r[21];t.fa+=r[22];t.g++;
   }
   if(bad){qa.rejected++;continue}
   if(!early.m||!late.m)continue;const ls=(history.get(id)||[]).filter(x=>x.season<2027);if(ls.some(x=>x.m>0))qa.returning++;
   data.push({id,team:p.team,name:p.name,shard:s.shard,early,late,ls});qa.eligible++;
  }
 }
 return {data,qa};
}
function evaluate(rows,model,base){
 const enrich=rows.map(r=>{const h=base.evidence(r.ls,2026,model.shoot.decay),v=base.evidence(r.ls,2026,model.threat.decay),history=h.m>0,ft=(r.early.fk+model.shoot.ftK*model.shoot.ftMu)/(r.early.fa+model.shoot.ftK);
  return {...r,history,priorS:h.a+h.fa>0?base.predict(h,model.shoot):clamp(model.shoot.mu+model.shoot.slope*(ft-model.shoot.ftMu),.1,.65),priorV:v.m>0?base.volume(v,model.threat):model.threat.rate};});
 const predS=(r,k)=>(r.early.k+k*r.priorS)/(r.early.a+k);
 const predV=(r,m)=>(40*r.early.a+m*r.priorV)/(r.early.m+m);
 const rawS=r=>r.early.a?r.early.k/r.early.a:model.shoot.mu,rawV=r=>40*r.early.a/r.early.m;
 const mae=(rs,fn,tar)=>rs.length?rs.reduce((s,r)=>s+Math.abs(fn(r)-tar(r)),0)/rs.length:null;
 const sm=rs=>rs.filter(r=>r.late.a>0),st=r=>r.late.k/r.late.a,vt=r=>40*r.late.a/r.late.m;
 const train=enrich.filter(r=>r.shard<64),test=enrich.filter(r=>r.shard>=64);
 if(!train.length||!test.length)throw Error('Empty holdout');
 const choose=(grid,fn,rs,tar)=>grid.reduce((best,k)=>mae(rs,r=>fn(r,k),tar)<mae(rs,r=>fn(r,best),tar)?k:best,grid[0]);
 const k=choose([10,25,50,100,200,400],predS,sm(train),st),m=choose([20,50,100,200,400],predV,train,vt);
 const group=(label,rs)=>{const s=sm(rs),scale=x=>x===null?null:x*100;return {label,players:rs.length,shooters:s.length,shoot:{raw:scale(mae(s,rawS,st)),prior:scale(mae(s,r=>r.priorS,st)),model:scale(mae(s,r=>predS(r,k),st))},volume:{raw:mae(rs,rawV,vt),prior:mae(rs,r=>r.priorV,vt),model:mae(rs,r=>predV(r,m),vt)}}};
 return {cutoff:CUT,train:train.length,test:test.length,groups:[group('all',test),group('returning',test.filter(r=>r.history)),group('no_DI_history',test.filter(r=>!r.history)),group('early_under_100_minutes',test.filter(r=>r.early.m<100))],selected:{k,m}};
}
module.exports={logs,evaluate,CUT};
