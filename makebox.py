from pathlib import Path
import json
lib=Path("Netlify.html").read_text().splitlines()[8:30]
code=Path("roster-possession.js").read_text()
page="""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'none'">
<title>Roster Tool • Possession Battle</title>
<style>body{margin:9vh auto;padding:20px;background:#f6f4fa;color:#211c2b;max-width:560px;font:16px/1.55 system-ui}main{background:white;border-radius:18px;padding:32px;border-top:6px solid #512888}h1{line-height:1.1}small{font-weight:800;letter-spacing:2px;color:#512888}input,button{display:block;margin:22px 0;max-width:100%}button{font:inherit;font-weight:650;color:white;background:#512888;border:none;border-radius:9px;padding:12px 18px;cursor:pointer}button:disabled{opacity:.5}output{font-size:14px}</style>
<main><small>ROSTER TOOL</small><h1>Possession Battle</h1>
<p>Select the latest Portal ZIP to add one summary box below Defense Rank. Your file stays on this computer.</p>
<input type=file accept=".zip" id=pick aria-label="Portal ZIP">
<button disabled id=build>Create updated ZIP</button><output id=status aria-live=polite></output></main>
"""
page+='\n'.join(lib)+'\nconst code='+json.dumps(code)+';\n'
page+=r"""
const pick=document.querySelector('#pick'),button=document.querySelector('#build'),msg=document.querySelector('#status');
pick.onchange=()=>{button.disabled=!pick.files.length;msg.textContent=''};
button.onclick=async()=>{
 button.disabled=true;
 try{
  const files=fflate.unzipSync(new Uint8Array(await pick.files[0].arrayBuffer()));
  const get=k=>new TextDecoder().decode(files[k]),put=(k,s)=>files[k]=new TextEncoder().encode(s);
  const home=Object.keys(files).filter(k=>/^(?:[^/]+\/)?index\.html$/.test(k)&&files[k.replace(/index\.html$/,'app.js')]).sort((a,b)=>a.length-b.length)[0];
  if(!home)throw Error('Missing index.html or app.js.');
  const prefix=home.slice(0,-10),key=prefix+'app.js',app=get(key);
  if(app.includes('RosterPossession'))throw Error('This ZIP already has the update.');
  const start=app.indexOf('function renderRosterSummary('),end=app.indexOf('function ',start+12);
  const section=app.slice(start,end);
  const m=section.match(/\$\{\s*summaryMetric\(\s*["'` ]*Projected WAB/i);
  if(start<0||!m||!section.includes('Defense Rank')||!section.includes('rosterMetrics()')||
    !['DailyRotation','PortalSkillGrades.playerKey','rosterSeasonPlayer','rosterEntries'].every(x=>app.includes(x)))throw Error('The roster layout has changed. No files were modified.');
  const marker='${summaryMetric("Possession Battle",window.RosterPossession?.value(metrics) ?? "—")}';
  const at=start+m.index;
  put(key,app.slice(0,at)+marker+'\n      '+app.slice(at)+'\n;'+code+'\nif(typeof activeTab!=="undefined" && activeTab==="roster-tool")renderRosterSummary();\n');
  put(home,get(home).replace(/(src=["'](?:\.\/|\/)?app\.js)([^"']*)/g,(_,src,q)=>src+q+(q?'&':'?')+'pb=1'));
  const archive={};
  for(const [k,v] of Object.entries(files))if(k.startsWith(prefix)&&k!==prefix)archive[k.slice(prefix.length)]=v;
  const url=URL.createObjectURL(new Blob([fflate.zipSync(archive,{level:5})],{type:'application/zip'}));
  const link=document.createElement('a');link.href=url;link.download='Portal_V8_Possession_Battle.zip';link.click();
  setTimeout(()=>URL.revokeObjectURL(url),30000);
  msg.textContent='Updated ZIP created. The original is unchanged.';
 }catch(e){msg.textContent=e.message}finally{button.disabled=false}
};
</script></html>"""
Path('PossessionBox.html').write_text(page)
