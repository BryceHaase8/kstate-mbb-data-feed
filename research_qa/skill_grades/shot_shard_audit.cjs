// Research-only per-shard shot validation, independent of on/off and positions.
function auditShotShard(s,roster,shard){
 const idx=new Set(roster.players.map(p=>String(p[0])+":"+String(p[2])));
 if(s.season!==2027||s.shard!==shard||s.modulo!==128||s.schemaVersion!==1||JSON.stringify(s.fields)!==JSON.stringify(["gameId","teamId","opponentId","shotValue","made","courtX","courtY","assistId","zone"]))throw Error("schema");
 let rows=0,invalid=0,unmatched=0,accepted=0,keys=new Set(),threeA=0,threeM=0;
 const zones=["Rim","Short Paint","Midrange","Corner 3","Above Break 3","Deep 3"];
 for(const [id,ls] of Object.entries(s.players)){
  if(!/^\d+$/.test(id)||+id%128!==shard||!Array.isArray(ls))throw Error("shard");
  const g=new Map();
  for(const a of ls){
   rows++;if(!Array.isArray(a)||a.length!==9||typeof a[0]!=="string"||typeof a[1]!=="string")throw Error("identity");
   const [game,t,opp,v,m,x,y,ast,z]=a;if(!idx.has(id+":"+t)){unmatched++;continue}
   const k=t+":"+game,h=g.get(k)||{bad:false,rows:[]};g.set(k,h);
   if(!game||!opp||![2,3].includes(v)||![0,1].includes(m)||!Number.isFinite(x)||!Number.isFinite(y)||!zones.includes(z)||(v===2)!==zones.slice(0,3).includes(z)||(ast!==null&&(typeof ast!=="string"||!m))){invalid++;h.bad=true}else h.rows.push(a);
  }
  for(const h of g.values())if(!h.bad)for(const a of h.rows){accepted++;keys.add(id+":"+a[1]);if(a[3]===3){threeA++;threeM+=a[4]}}
 }
 return {shard,rows,invalid,unmatched,accepted,keys:keys.size,threeA,threeM};
}
module.exports={auditShotShard};
