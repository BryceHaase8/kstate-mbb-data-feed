# Primary NCAA estimate V2 • 2026-12-28
Supersedes the V1.6 shadow-only display instruction and the corresponding tournament restriction in the V1.9 checkpoint. Use the actual current website source, expected V1.9 Risk Explorer or its verified successor. Preserve all later changes. No deployment by this package. Existing installs require a website rebuild because the old headline does not read the shadow configuration.

Load bid.js once as a classic script. Use one KStateBid.open(storage) instance, with null if storage unavailable. await refresh() outside calculations. The embedded revision 2 works offline. On successful newer revision invalidate projections, strategy caches and pending work. Invalidate all legacy odds on migration. Include revision, seed, draw count, rotation, schedule and compatible team feed versions in cache identity.

Use the same paired, unsorted samples from the site's existing experimental implementation at every complete full-season projection. Each is {margin:rating.adjO-rating.adjD,wins:season.wins,wab:season.wab}. Never add another strength error, change existing seeds or rerun regular seasons. Supply opponents as the existing ordered list of 15 other Big 12 teams, each {id,margin} from compatible ratings with K-State 2306 excluded. Keep stable ordering. Use actual raw simulation mean WAB, expected wins and iterations.

    const bid = engine.evaluate({samples, opponents, mean:sim.mean,
      expectedWins:sim.expectedWins, simulations:sim.simulations, season:2028})
    result.bid = bid
    result.ncaaOdds = bid?.ncaaOdds ?? null
    strategyMetrics.odds = bid?.odds ?? null

ncaaOdds, total, automatic, atLarge, historical and allExtra use percentage points. odds and nonnegativeWab are fractions. Preserve sim.ncaaOdds as the separate WAB threshold diagnostic when applicable. Never substitute it for bid probability. An unsupported season, incomplete rotation, missing model inputs or invalid pairing must show unavailable with a reason, never zero or the old margin logistic. Do not run both shadow and primary. Remove the superseded duplicate experimental estimate. Label the headline Estimated NCAA bid, show title and at-large contributions, field assumptions and data revision in the explainer. The base expansion allocation is a planning assumption. Historical field and high allocation are sensitivities, not confidence bounds.

Audit every rosterBidEstimate, ncaaOdds, bid and odds consumer, including sidebar, saved scenario recalculation, simulation, recommendations, all six strategy tabs, comparison deltas, exports and scenario previews. Use the shared raw output. No changes to WAB, schedule draws, expected wins, impact, NIL, grades, fit or roster selection objectives. Keep expensive evaluations off the UI thread, reuse identical projections, cancel stale work and defer unused detail calculations. Do not independently approximate odds for large scans. Test native and worker parity, browser responsiveness and full-board runtime.

Run node test.cjs plus the inherited release gates and real host regressions. Confirm unchanged wins/WAB, cross-tab equality including after reload, no double scaling, no fallback to old odds, valid cache refresh, missing data and no salary-only basketball changes. The archived example is conditional on its exact inputs. Never hardcode a target percentage. Return complete updated Netlify-ready ZIP with QA, checksum and checkpoint. No deployment.
