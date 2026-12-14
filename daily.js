// Current-season scenario estimates. Independent of stored BPR, NIL, staff scores and practice data.
(function(root){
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
// Transfer projection for a known destination. Use only source-date information.
// Preserve source values separately so repeated renders never compound a translation.
function translate(p,source,dest,avg){
  if(!p||!source||!dest||source===dest)return p;
  const w=p.min/(p.min+150), gap=source.adjEM-dest.adjEM;
  const so=(source.adjO-avg)/5,sd=(avg-source.adjD)/5;
  const to=(dest.adjO-avg)/5,td=(avg-dest.adjD)/5;
  const o=.4*p.soloO+.3*p.soloD+.2*so+.1*sd+.35*to+.15*td+.8*(w-.55);
  const d=.1*p.soloO+.7*p.soloD+.1*so+.2*sd+.15*to+.35*td+.4*(w-.55);
  const mpg=Math.min(40,Math.max(0,20+.48*(p.mpg-18)+.30*gap));
  // Scenario-level correction only. Individual impact and minute scores keep d.
  const teamD=d+.5*(.20*so+.15*sd+.15*to-.35*td);
  return {...p,o,d,teamD,mpg,sourceMpg:p.mpg,transfer:true,sd:Math.max(1.8,p.sd)};
}
build.translate=translate;
if(typeof module!=='undefined'){module.exports=build;return;}
let data=null,loading=false,next=0,error=false;
const key='v8-daily-rotation-5';
function accept(b){
  if(!b||!Number.isFinite(b.avg)||!/^202[67]-\d\d-\d\d$/.test(b.through)||Object.keys(b.teams).length<330||Object.keys(b.people).length<3500)return false;
  if(!Object.values(b.people).every(p=>[p.o,p.d,p.sd,p.mpg,p.soloO,p.soloD,p.min].every(Number.isFinite)&&p.sd>0)||
    !Object.values(b.teams).every(t=>[t.adjO,t.adjD,t.adjEM,t.rank].every(Number.isFinite)))return false;
  if(data&&(b.through<data.through||b.stamp<data.stamp))return false;
  data=b;return true;
}
try{accept(JSON.parse(localStorage.getItem(key)))}catch{}
async function read(url){
  const res=await fetch(url,{cache:'no-store',credentials:'omit',signal:AbortSignal.timeout(20000)});
  if(!res.ok)throw Error('Archive unavailable');
  return res.json();
}
async function refresh(){
  if(loading||Date.now()<next||document.hidden||activeTab!=='roster-tool')return;
  loading=true;next=Date.now()+900000;
  try{
    const base=root.PORTAL_GAME_LOG_2027_BASE,m=await read(base+'manifest.json');
    if(m.season!==2027||m.shards!==128)throw Error('Bad manifest');
    if(data?.stamp===m.generatedAt){error=false;return;}
    const roster=await read(root.PORTAL_ROSTER_STAGE_URLS[0]);
    if(roster.rosterSeason!==2027)throw Error('Bad season');
    const shards=[];
    for(let i=0;i<128;i+=8){
      shards.push(...await Promise.all(Array.from({length:8},async(_,j)=>{
        const k=i+j,s=await read(base+'games_'+String(k).padStart(3,'0')+'.json');
        if(s.season!==2027||s.shard!==k||s.fields.length!==25||s.modulo!==128)throw Error('Bad shard');
        return s;
      })));
    }
    const rows=shards.flatMap(s=>Object.values(s.players).flat());
    if(rows.length!==m.playerGameRows||!rows.some(r=>r[2]===m.latestGameDate)||rows.some(r=>r[2]>m.latestGameDate))throw Error('Mixed dates');
    const b=build(shards,roster.teams,m.latestGameDate);
    b.stamp=m.generatedAt;
    if(!accept(b))throw Error('Incomplete update');
    error=false;
    try{localStorage.setItem(key,JSON.stringify(b))}catch{}
  }catch(e){error=true;next=Date.now()+60000;console.warn('Rotation update',e.message)}
  finally{loading=false;if(activeTab==='roster-tool'){rosterMetricsCache.key='';renderRosterTool()}}
}
root.DailyRotation={get data(){return data},get error(){return error},refresh,
  player(p){
    const id=PortalSkillGrades.playerKey(p);
    if(!data||!id||!data.teams[2306])return null;
    return translate(data.people[id],data.teams[id.split(':')[1]],data.teams[2306],data.avg)||null;
  },
  rank(v,k){return data?1+Object.entries(data.teams).filter(([id,x])=>id!=='2306'&&(k==='adjD'?x[k]<v:x[k]>v)).length:null}
};
setInterval(refresh,60000);
document.addEventListener('visibilitychange',refresh);
})(globalThis);
