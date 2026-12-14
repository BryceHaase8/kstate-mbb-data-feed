# Run last in an isolated local Chromium context. No writes to the shared service.
expected=ev("""autoFillRosterMinutes();saveRoster();
rosterSharedLibrary=[{id:'test',name:'Local sample',budget:1000000,entries:structuredClone(rosterEntries)}];
els.rosterSharedSelect.replaceChildren(new Option('sample','test'));openSelectedSharedRosterScenario();
if(activeRosterScenario().sharedId!=='test')throw Error('local copy');
saveRoster();return readout().slice(0,6)""")
assert expected[4]>0
p.reload(wait_until='domcontentloaded')
p.wait_for_function('window.PORTAL_ROSTER_STAGE_STATUS?.loaded && window.PORTAL_FACTUAL_DATA_STATUS?.loaded')
p.locator('[data-tab="roster-tool"]').click()
p.wait_for_function("DailyRotation.data")
assert ev('const m=rosterMetrics();return [m.adjO,m.adjD,m.adjemRank,m.ncaaOdds,m.expectedWins,m.absent]')==expected
print('Local shared copy and page reload passed')
