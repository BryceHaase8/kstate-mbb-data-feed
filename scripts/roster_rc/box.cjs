'use strict';
const mean=a=>a.reduce((s,x)=>s+x,0)/a.length;
function build(shards,teams,through,year=2027,observe=null){
  const byName=new Map(Object.entries(teams).map(([id,n])=>[n,id]));
  const games=new Map(), people={};
  for(const shard of shards)for(const [id,rows] of Object.entries(shard.players)){
    for(const r of rows){
      const [season,g,date,name,opp,site,score,against]=r,t=byName.get(name),u=byName.get(opp);
      if(!t||!u||season!==year||date>through)continue;
      if(!games.has(g))games.set(g,new Map());
      const game=games.get(g);
      if(!game.has(t))game.set(t,{t,u,score,against,site,rows:new Map()});
      game.get(t).rows.set(id,r);
    }
  }
  const teamsById={},sides=[];
  for(const game of games.values()){
    if(game.size!==2)continue;
    const pair=[...game.values()];
    const sum=(s,j)=>[...s.rows.values()].reduce((n,r)=>n+Number(r[j]),0);
    const poss=mean(pair.map(s=>sum(s,18)+.475*sum(s,22)-sum(s,23)+sum(s,15)));
    if(!(poss>=40&&poss<=135)||pair.some(s=>sum(s,9)<185||sum(s,10)!==s.score||!game.has(s.u)||s.against!==game.get(s.u).score))continue;
    for(const s of pair){
      const {t,u,site}=s;
      const team=teamsById[t]??={adjO:0,adjD:0,rows:[],players:{}};
      // Half the venue margin on each side of the ball.
      const home=site==='home'?1.5:site==='away'?-1.5:0;
      const o=100*s.score/poss-home,d=100*s.against/poss+home;
      if(observe)observe(t,u,d,home);
      team.rows.push({u,o,d});sides.push(o);
      for(const [id,r] of s.rows){
        const p=team.players[id]??={min:0,gp:0,o:0,d:0,stl:0,blk:0,dr:0,pf:0};
        p.min+=r[9];p.gp+=Number(r[9]>0);
        p.o+=r[10]-1.05*(r[18]+.475*r[22])+.6*r[12]-.95*r[15]+.85*r[23];
        p.stl+=r[13];p.blk+=r[14];p.dr+=r[24];p.pf+=r[16];
        p.d+=1.2*r[13]+.75*r[14]+.25*r[24]-.16*r[16];
      }
    }
  }
  const avg=mean(sides),list=Object.values(teamsById);
  if(list.length<330||!Number.isFinite(avg))throw Error('Incomplete national sample');
  for(const x of list)x.adjO=x.adjD=avg;
  for(let pass=0;pass<30;pass++){
    const next=list.map(x=>{
      const n=x.rows.length+4;
      return [avg+x.rows.reduce((a,r)=>a+r.o-teamsById[r.u].adjD,0)/n,
              avg+x.rows.reduce((a,r)=>a+r.d-teamsById[r.u].adjO,0)/n];
    });
    list.forEach((x,i)=>[x.adjO,x.adjD]=next[i]);
  }
  for(const [t,x] of Object.entries(teamsById)){
    const players=Object.values(x.players).filter(p=>p.min>0);
    const weighted=k=>players.reduce((s,p)=>s+p[k]*p.min,0)/players.reduce((s,p)=>s+p.min,0);
    for(const k of ['o','d','stl','blk','dr','pf']){
      const rate=players.reduce((s,p)=>s+p[k],0)/players.reduce((s,p)=>s+p.min,0);
      for(const p of players)p[k]=Math.max(-6,Math.min(6,40*(p[k]-rate*p.min)/(p.min+160)));
      const center=weighted(k);
      for(const p of players)p[k]-=center;
    }
    for(const p of players)p.weight=p.min/(p.min+120);
    const scale=weighted('weight');
    for(const [id,p] of Object.entries(x.players)){
      if(!p.min)continue;
      const w=p.min/(p.min+120);
      people[id+':'+t]={stl:p.stl,blk:p.blk,dr:p.dr,pf:p.pf,soloO:p.o,soloD:p.d,o:(x.adjO-avg)*w/(5*scale)+p.o,d:(avg-x.adjD)*w/(5*scale)+p.d,mpg:p.min/p.gp,min:p.min,sd:2.3-1.4*w};
    }
    x.adjEM=x.adjO-x.adjD;
    delete x.players;delete x.rows;
  }
  list.sort((a,b)=>b.adjEM-a.adjEM).forEach((x,i)=>x.rank=i+1);
  return {teams:teamsById,people,avg,through,games:sides.length/2};
}
module.exports=build;
