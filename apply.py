"""Usage: python apply.py input.zip output.zip"""
from pathlib import Path
import sys,zipfile
base=Path(__file__).resolve().parent
def change(s,old,new):
    if s.count(old)!=1:raise ValueError('Unexpected V8 layout near '+old)
    return s.replace(old,new)
with zipfile.ZipFile(sys.argv[1]) as src:
    app=src.read('app.js').decode()
    html=src.read('index.html').decode()
    app=change(app,'return impact;\n    });\n}', 'return impact;\n    });\n  window.PortalSkillGrades?.attach?.(container,valid);\n}')
    app=change(app,'let roster2027RefreshInFlight = false;', 'let roster2027RefreshInFlight = false, rosterRefreshQueued = false;')
    app=change(app,'if(roster2027RefreshInFlight)return;', 'if(roster2027RefreshInFlight){rosterRefreshQueued=true;return;}')
    app=change(app,'finally{roster2027RefreshInFlight=false;}', '''finally{
    roster2027RefreshInFlight=false;
    if(rosterRefreshQueued){rosterRefreshQueued=false;void refreshRoster2027VerifiedBoxStats();}
  }''')
    def splice(start,end,new):
        global app
        a=app.index(start);b=app.index(end,a+len(start))
        app=app[:a]+new+app[b:]
    import re,json
    schedule=re.findall(r'^  "(.*?)": \{rank:',app,re.M)
    ids=[2306,2571,2463,156,149,2097,2250,239,333,130,2628,2390,2550,85,2724,2031,2815,2437,12,38,248,197,2641,9,2132,2305,252,2116,66,254,277,2633,120,21,2599,204,97]
    assert len(schedule)==len(ids),schedule
    splice('const TEAM_RATINGS_2026_27 =','const TEAM_RATING_ALIASES','const scheduleIds='+json.dumps(dict(zip(schedule,ids)))+';\n')
    app=change(app,'return TEAM_RATINGS_2026_27[key] || null;', 'return DailyRotation.data?.teams[scheduleIds[key]] || null;')
    app=app.replace('games_${shard}.json',"games_${String(shard).padStart(3,'0')}.json")
    app=change(app,'function renderRosterTool() {','function renderRosterTool() {\n  void DailyRotation.refresh();')
    splice('function tournamentBubbleRating()', 'function nationalRankDisplay', '''function tournamentBubbleRating(){
      const b=DailyRotation.data;
      return Object.values(b.teams).find(x=>x.rank===51);
    }
    function projectedNationalRank(value,metric){return DailyRotation.rank(value,metric)}
    ''')
    splice('    let adjO = TEAM_ADJEM_MODEL','    if (Number.isFinite(adjO)', '''    let adjO=DailyRotation.data.avg+5*components.offense;
    let adjD=DailyRotation.data.avg-5*components.defense;
''')
    splice('function rosterSimulationPlayerInput(', 'function teamEnvironmentAdjEmSwing(', '''function rosterSimulationPlayerInput(item){
      const p=DailyRotation.player(item.player)||{o:0,d:0,sd:2.5};
      return {...p,minutes:Number(item.entry.minutes)};
    }
    function sampledRosterImpactComponents(inputs,rng){
      let offense=0,defense=0;
      for(const p of inputs){
        offense+=(p.o+p.sd*.8*clamp(normalSample(rng),-3,3))*p.minutes;
        defense+=((p.teamD??p.d)+p.sd*.6*clamp(normalSample(rng),-3,3))*p.minutes;
      }
      return {offense:offense/200,defense:defense/200};
    }
    ''')
    app=app.replace('const seed = rosterSimulationSeed(activeItems);','activeItems.sort((a,b)=>String(a.entry.playerId).localeCompare(String(b.entry.playerId)));\n  const seed=17327;')
    app=re.sub(r'const base = teamRating\("Kansas St\."\) \|\| \{rank: 80.*?;','const base = teamRating("Kansas St.");',app)
    splice('  const weightedValue = entries.reduce','  rosterMetricsCache = {key: cacheKey', '''  const b=DailyRotation.data;
  const active=entries.filter(x=>Number(x.entry.minutes)>0);
  const absent=active.filter(x=>!DailyRotation.player(x.player)).reduce((s,x)=>s+Number(x.entry.minutes),0);
  const invalid=minutes!==200||active.some(x=>x.entry.minutes>40)||active.length<5;
  const incompleteProjection=invalid||!b||absent>0;
  const result={entries:entries.length,rosteredPlayers,rotationPlayers,budget,schedule,minutes,nil,
    incompleteProjection,absent,invalid,needContext,simulationProjection:null};
  if(!incompleteProjection){
    const weighted=k=>active.reduce((s,x)=>s+Number(x.entry.minutes)*DailyRotation.player(x.player)[k],0)/40;
    const adjO=b.avg+weighted('o'),adjD=b.avg-weighted('d'),adjem=adjO-adjD;
    Object.assign(result,{adjO,adjD,adjem,adjORank:DailyRotation.rank(adjO,'adjO'),adjDRank:DailyRotation.rank(adjD,'adjD'),adjemRank:DailyRotation.rank(adjem,'adjEM')});
    if(Object.values(scheduleIds).every(id=>b.teams[id])){
      const sim=rosterMonteCarloProjection(active,null,adjO,adjD);
      Object.assign(result,{simulationProjection:sim,bid:rosterBidEstimate(adjem),ncaaOdds:rosterBidEstimate(adjem).total,wabChance:sim.ncaaOdds,projectedWab:sim.mean,expectedWins:sim.expectedWins,wabCutoff:sim.cutoff});
    }
  }
''')
    splice('  const projectionTone = metrics.incompleteProjection','  els.rosterSummary.innerHTML', '''  const ready=!!metrics.simulationProjection;
  const projectionTone=ready?wabTone(metrics.projectedWab):'warn';
  const oddsTone=!ready?'warn':metrics.ncaaOdds>=65?'good':metrics.ncaaOdds>=35?'warn':'bad';
''')
    splice('      ${summaryMetric("Projected Rank"', '    </div>', '''      ${summaryMetric("Projected Rank",metrics.incompleteProjection?'—':nationalRankDisplay(metrics.adjemRank))}
      ${summaryMetric("Offense Rank",metrics.incompleteProjection?'—':nationalRankDisplay(metrics.adjORank)+' · '+formatDecimal(metrics.adjO)+' AdjO')}
      ${summaryMetric("Defense Rank",metrics.incompleteProjection?'—':nationalRankDisplay(metrics.adjDRank)+' · '+formatDecimal(metrics.adjD)+' AdjD')}
      ${summaryMetric("Projected WAB",ready?formatSignedDecimal(metrics.projectedWab):'—',projectionTone)}
      ${summaryMetric("NCAA Tournament · Est.",ready?bidDisplay(metrics.ncaaOdds):'—',oddsTone)}
    </div>
    <p class="roster-scenario-note">2026–27 Kansas State schedule · Full-season simulation · ${DailyRotation.data?'ESPN games through '+DailyRotation.data.through:'Waiting for current game data'}${DailyRotation.error?' · Update unavailable':''} · WAB compares wins with the current No. 51 team. Chance of WAB ≥ 0 · ${ready?formatOdds(metrics.wabChance):'—'}. Up to 40 unverified minutes use the DI average.</p>
    ${ready?`<details class="roster-scenario-note"><summary>How the NCAA estimate works</summary>
    <p>Big 12 tournament title · ${bidDisplay(metrics.bid.automatic)} &nbsp; At-large bid without the title · ${bidDisplay(metrics.bid.atLarge)}. Each is a share of all outcomes. Rounding may affect the sum.</p>
    <p>Estimated from projected efficiency margin and 2023–26 major-conference results. Assumes K-State is eligible. This full-season estimate does not use a live résumé or committee rankings.</p>
    <p>2027 field · 32 automatic and 44 at-large bids. Expansion is untested. With no extra bids going to comparable leagues the estimate is ${bidDisplay(metrics.bid.historical)}. With all extra bids it is ${bidDisplay(metrics.bid.allExtra)}. The headline assumes 11 of every 16 extra bids go to those leagues.</p></details>`:''}
    <div>
''')
    splice('  if (metrics.incompleteProjection) warnings.push','  if (metrics.nil >', '''  if(metrics.invalid)warnings.push('Check for missing or duplicate players. Assign 0–40 minutes per player and exactly 200 total.');
  if(metrics.absent&&DailyRotation.data)warnings.push(metrics.absent+' minutes without verified DI game data. Projections paused.');
  if(!metrics.incompleteProjection&&!metrics.simulationProjection)warnings.push('Opponent data incomplete.');
''')
    app=change(app,'  const projection = seasonScheduleProjection(metrics);',"""  if(!metrics.simulationProjection){els.scheduleProjection.innerHTML='<p>Schedule simulation requires a complete rotation and current game data.</p>';return;}
  const projection = seasonScheduleProjection(metrics);""")
    splice('function rosterMinuteScore(', 'function belmontRankMinuteTarget(','''function rosterMinuteScore(player){
      const p=DailyRotation.player(player);
      return p?.transfer?Math.max(1,p.mpg):p?Math.max(1,p.mpg*clamp(1+(p.o+p.d)/12,.6,1.4)):1;
    }
    ''')
    app=change(app,'function autoFillRosterMinutes() {',"""function autoFillRosterMinutes() {
  if(!DailyRotation.data){void DailyRotation.refresh();toast('Waiting for verified game data.');return;}""")
    html=change(html,'</head>','<link rel="stylesheet" href="rotation.css?v=5">\n<script defer src="daily.js?v=4"></script></head>')
    html=html.replace('<script defer src="daily.js?v=4"></script>','')
    html=change(html,'<script src="app.js','<script src="daily.js?v=4"></script>\n  <script src="app.js')
    for name in ['app.js','skill-grades.js','player-archetypes.js','roster-team-profile.js']:
        marker='src="'+name
        prefix,rest=html.split(marker)
        html=prefix+marker+'?rotation=7'+('&'+rest[1:] if rest.startswith('?') else rest)
    profile=src.read('roster-team-profile.js').decode()
    profile=profile[:profile.index('    return `<div class="roster-profile-compact-head">')]+'    return `'+profile[profile.index('<div class="roster-profile-compact-head roster-finance-title">'):]
    app=app.replace('const tournamentWabBaseline = window.TOURNAMENT_WAB_BASELINE || {};','const tournamentWabBaseline = {summary:{selectionWabCutoff:0},bubbleReferenceRank:51};')
    app=app.replace('const incompleteProjection=invalid||!b||absent>0','const incompleteProjection=invalid||!b||absent>40').replace("DailyRotation.player(x.player)[k]","(DailyRotation.player(x.player)?.[k]??0)")
    app=app.replace("warnings.push(metrics.absent+' minutes without verified DI game data. Projections paused.');","warnings.push(metrics.absent+' minutes without verified DI data. '+(metrics.absent>40?'Projections paused.':'Using the current DI average for those minutes.'));")
    splice('  const entries = rosterEntries\n    .map(entry => ({entry, player: rosterSeasonPlayer(playerById(entry.playerId))}))\n    .filter(item => item.player);\n  if (!entries.length) {\n    toast("Add players before auto filling minutes.', '  const allocations = allocateRosterMinutes', '''  const entries=rosterEntries.map(entry=>({entry,player:playerById(entry.playerId)})).filter(x=>DailyRotation.player(x.player));
  if(entries.length<5){toast("Five players with verified game data are needed.");return;}
  rosterEntries.forEach(e=>e.minutes=0);
''')
    app=app.replace('200 minutes allocated using projected role, fit, reliable Impact and market context.', '200 minutes allocated using current DI minutes and production.')
    splice('function rosterImpactEvidence(', 'function playerTeamImpactValue(', '''function rosterImpactEvidence(p){
      const row=DailyRotation.player(p);
      return row?{value:row.o+row.d,source:'daily'}:null;
    }
''')
    splice('  const projectedBpr = playerProjectedBpr(player);\n  const assignedMinutes = positiveNumber(entry.minutes)', '  return Number.NEGATIVE_INFINITY;', '')
    app=app.replace('Number(seasonProjection.expectedWins) || projection.expectedWins','seasonProjection.expectedWins ?? projection.expectedWins').replace('Number(seasonProjection.big12Expected) || projection.big12Expected','seasonProjection.big12Expected ?? projection.big12Expected')
    app=app.replace('  const needContext = rosterNeedContext(entries);\n  const budget = rosterBudgetValue();','  const needContext = null;\n  const budget = rosterBudgetValue();')
    splice('function rosterMetricsCacheKey()', 'function projectedTournamentWabForRoster(','''function rosterMetricsCacheKey(){
      return JSON.stringify([DailyRotation.data?.stamp,rosterBudgetValue(),rosterEntries.map(e=>[e.playerId,e.position,e.minutes,e.nil,PortalSkillGrades.playerKey(playerById(e.playerId))])]);
    }
''')
    profile=profile.replace('Blended current-season Impact from ESPN; projected BPR is shown only where no observed Impact exists','Estimated contribution from current ESPN games. Includes team context.')
    splice('function rosterNoStatProjectionHtml(', 'function depthStat(','''function rosterNoStatProjectionHtml(player){
      const v=DailyRotation.player(player);
      return '<div class="no-stat-note">'+(v?'Current estimate '+formatSignedDecimal(v.o+v.d):'No verified DI games')+'</div>';
    }
''')
    app=app.replace('known.filter(x => Number.isFinite(x.player.impactV3) && Number(x.entry.minutes)>0)','known.filter(x => DailyRotation.player(x.player) && Number(x.entry.minutes)>0)').replace('sum+x.player.impactV3*Number(x.entry.minutes)','sum+playerTeamImpactValue(x.player)*Number(x.entry.minutes)')
    app=app.replace('depthStatText("Impact", teamImpactDisplay','depthStatText("Est. impact", teamImpactDisplay').replace('stat, "Impact", teamImpactDisplay','stat, "Est. impact", teamImpactDisplay').replace('<span>Impact</span><strong>${coverageLabel}', '<span>Est. impact</span><strong>${coverageLabel}').replace('<th>Impact</th></tr>','<th>Est. impact</th></tr>')
    profile=profile.replace("    const profile=compute(items);","").replace('>Impact</th>','>Est. impact</th>')
    profile=profile[:profile.index('    const covered=profile.coverage;')]+profile[profile.index('    const plannedBudget='):]
    app=app.replace('const invalid=minutes!==200','const invalid=entries.length!==rosterEntries.length||new Set(entries.map(x=>String(x.player.id))).size!==entries.length||entries.some(x=>!Number.isFinite(Number(x.entry.minutes))||Number(x.entry.minutes)<0)||minutes!==200')
    app=app.replace('function renderRosterTool() {','function renderRosterTool() {')
    app=change(app,"(DailyRotation.player(x.player)?.[k]??0)","scenarioValue(x.player,k)")
    app=change(app,"const weighted=k=>active.reduce", """const scenarioValue=(player,k)=>{
      const v=DailyRotation.player(player);
      return (k==='d' ? (v?.teamD??v?.d) : v?.[k])??0;
    };
    const weighted=k=>active.reduce""")
    grades=change(src.read('skill-grades.js').decode(),'  root.PortalSkillGrades=Object.freeze({render,',(base/'overlap.js').read_text()+(base/'fit.txt').read_text()+(base/'rotation.txt').read_text()+'  root.PortalSkillGrades=Object.freeze({attach,render,')
    roles=change(src.read('player-archetypes.js').decode(),'Object.freeze({render,valid,parts,check})','Object.freeze({refresh,render,valid,parts,check})')
    app=change(app,'function renderRosterSummary() {',(base/'bid.js').read_text()+'function renderRosterSummary() {')
    updates={'app.js':app.encode(),'index.html':html.encode(),'skill-grades.js':grades.encode(),'player-archetypes.js':roles.encode(),'roster-team-profile.js':profile.encode(),'daily.js':(base/'daily.js').read_bytes(),'rotation.css':(base/'rotation.css').read_bytes()}
    with zipfile.ZipFile(sys.argv[2],'x',zipfile.ZIP_DEFLATED) as dst:
        for name in src.namelist():
            if name not in updates:dst.writestr(name,src.read(name))
        for name,data in updates.items():dst.writestr(name,data)
