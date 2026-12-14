const fs=require('fs'),build=require('./daily.js');
const shards=fs.readdirSync('past').filter(f=>f.startsWith('games_')).map(f=>JSON.parse(fs.readFileSync('past/'+f)));
const out={};
for(let year=2022;year<=2026;year++){
 const teams={},subset=shards.map(s=>({players:{}}));
 shards.forEach((s,i)=>{
  for(const [id,rows] of Object.entries(s.players)){
   const games=rows.filter(r=>r[0]===year);
   if(!games.length)continue;
   subset[i].players[id]=games;
   for(const r of games)teams[r[3]]=r[3];
  }
 });
 for(const [period,through] of [['early',(year-1)+'-12-13'],['full',year+'-06-30']]){
  const b=build(subset,teams,through,year);
  console.log(year,period,b.games,Object.keys(b.teams).length);
  out[year+period]=b;
 }
}
fs.writeFileSync('replay.json',JSON.stringify(out));
