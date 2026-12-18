# Roster Tool • one Possession Battle box

## Prompt for ChatGPT

Use the attached Portal_V8_Compact_Trait_Tags_RELEASE.zip. Return a complete Netlify-ready ZIP with index.html at the root. Preserve the current compact trait tags, data connections, dashboard, projections and roster behavior. Do not deploy.

Add exactly one existing-style summary metric between Defense Rank and Projected WAB in renderRosterSummary(). Use the existing summaryMetric helper. The title is Possession Battle and the value format is Rank #42 · +2.1 TSA/G. That's an example, never hardcode it. TSA/G is projected team minus opponent true shot attempts per game.

Append the script below to the existing app.js in the same scope as the roster tool and insert this interpolation into its summary template. Update the app.js cache version. Verify the release still uses DailyRotation.data.people with min, PortalSkillGrades.playerKey, rosterSeasonPlayer, rosterEntries, playerById and activeTab. Adapt only those bindings if needed. Preserve any existing player possession grades. Use the current site loader for the same matched possession feed if available. Do not duplicate the card.

```js
${summaryMetric("Possession Battle",window.RosterPossession?.value(metrics) ?? "—")}
```

Verify the rank updates when minutes change, the box shows an em dash if dates mismatch or the rotation is incomplete, and the other projections stay unchanged. Keep the text legible on small screens.


```js
// Possession Battle | estimated net true shot attempts per game, neutral opponent.
(function(root){
'use strict';
const url='https://raw.githubusercontent.com/BryceHaase8/kstate-mbb-data-feed/refs/heads/skill-grades-feed/possession.json';
// Undo the rounded normal-CDF grade. Clip the two open endpoints at half a grade.
const values=Array.from({length:101},(_,g)=>{
  if(g===50)return 0;
  const p=Math.max(.005,Math.min(g,100-g)/100);
  const t=Math.sqrt(-2*Math.log(p));
  const z=t-(2.515517+.802853*t+.010328*t*t)/(1+1.432788*t+.189269*t*t+.001308*t*t*t);
  return (g>50?1:-1)*1.13*z/40;
});
function prepare(data,feed){
  const grades=feed?.possessionBattle;
  if(!data||!grades||feed.season!==2027||data.through!==feed.through||
     !/^202[67]-\d\d-\d\d$/.test(feed.through)||feed.count<5500||Object.keys(grades).length!==feed.count)return null;
  const teams=new Map(),players=new Map();
  for(const [key,p] of Object.entries(data.people)){
    const id=key.split(':')[1],g=grades[key];
    if(!data.teams[id]||!(p.min>0))continue;
    const row=teams.get(id)||{minutes:0,covered:0,total:0};
    row.minutes+=p.min;
    if(Number.isInteger(g)&&g>=0&&g<=100){
      players.set(key,values[g]);
      row.covered+=p.min;
      row.total+=p.min*values[g];
    }
    teams.set(id,row);
  }
  const field=[];
  for(const [id,r] of teams){
    if(id==='2306')continue;
    if(r.covered<.8*r.minutes)return null;
    field.push(200*r.total/r.minutes);
  }
  if(field.length<329||field.length!==Object.keys(data.teams).length-1)return null;
  return {field,players};
}
function estimate(model,entries){
  if(!model)return null;
  let total=0,missing=0,minutes=0;
  const seen=new Set();
  for(const {key,min} of entries){
    if(!Number.isFinite(min)||min<0||min>40)return null;
    if(!min)continue;
    if(key&&seen.has(key))return null;
    if(key)seen.add(key);
    minutes+=min;
    if(!model.players.has(key))missing+=min;
    else total+=min*model.players.get(key);
  }
  if(minutes!==200||missing>40)return null;
  return {total,rank:1+model.field.filter(v=>v>total+1e-9).length,missing};
}
function display(result){
  if(!result)return '—';
  const n=Number(result.total.toFixed(1));
  return 'Rank #'+result.rank+' · '+(n>0?'+':'')+n.toFixed(1)+' TSA/G';
}
if(typeof module!=='undefined'&&module.exports){module.exports={prepare,estimate,display};return;}
let feed=null,compiled=null,source=null,inflight=false,next=0;
async function refresh(){
  if(inflight||Date.now()<next||document.hidden||typeof activeTab==='undefined'||activeTab!=='roster-tool')return;
  inflight=true;
  next=Date.now()+60000;
  try{
    const res=await fetch(url,{credentials:'omit',cache:'no-store',signal:AbortSignal.timeout(15000)});
    if(!res.ok)return;
    const incoming=await res.json(),data=root.DailyRotation?.data;
    const model=prepare(data,incoming);
    if(!model)return;
    feed=incoming;source=data;compiled=model;
    next=Date.now()+900000;
    if(activeTab==='roster-tool')renderRosterSummary();
  }catch{/* The other projections remain usable if this feed is unavailable. */}
  finally{inflight=false;}
}
root.RosterPossession={
  value(metrics){
    try{
      const data=root.DailyRotation?.data;
      if(!data)return '—';
      if(source!==data){
        source=data;compiled=prepare(data,feed);
        if(!compiled)next=0;
      }
      void refresh();
      if(metrics.incompleteProjection||!compiled)return '—';
      const rows=rosterEntries.map(entry=>{
        const p=rosterSeasonPlayer(playerById(entry.playerId));
        return {key:p&&DailyRotation.player(p)?PortalSkillGrades.playerKey(p):null,min:Number(entry.minutes)};
      });
      return display(estimate(compiled,rows));
    }catch{return '—';}
  }
};
setInterval(refresh,60000);
})(globalThis);

```
