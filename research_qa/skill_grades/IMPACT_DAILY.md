# Current Impact RC2 • daily handoff
Dec 24 2026 · impact-v4-audit calculator 9f2d8d8 · workflow merged in PR 50 at 757a55a.

## Integration
[Workflow](https://github.com/BryceHaase8/kstate-mbb-data-feed/blob/main/.github/workflows/current-impact.yml) and [reader](https://github.com/BryceHaase8/kstate-mbb-data-feed/blob/9f2d8d822b8295c98787abcb2232fc96de7f8859/research_qa/skill_grades/impact_web.cjs). The public numeric file is [impact.json](https://raw.githubusercontent.com/BryceHaase8/kstate-mbb-data-feed/skill-grades-feed/impact.json). No publication from test branches.

Copy impact_web.cjs into the site as impact-web.js and include as a classic script before app.js. Fetch once per factual refresh, use the same latest game date as the 2027 game log manifest, and join by exact ESPN athlete and team IDs. Example for the active season only:

```js
async function loadImpact(through) {
  try {
    const response = await fetch('https://raw.githubusercontent.com/BryceHaase8/kstate-mbb-data-feed/skill-grades-feed/impact.json', {cache:'no-store'});
    if (response.ok) return readCurrentImpact(await response.json(), through);
  } catch { /* use existing V3 */ }
  return null;
}
const lookup = await loadImpact(manifest.latestGameDate);
const rating = lookup?.(espnAthleteId, teamId);
```

When rating exists, rating.total, rating.offense and rating.defense each expose value, rank and percentile. Higher values are better on both sides. Show rank 1 as best. Use numeric sorting. If the lookup fails or a row is absent, keep existing V3 total and suppress RC2 components and ranks. Preserve historical seasons. Do not alter projections, NIL, skill grades or Roster Tool inputs.

Schema 1 rows have nine numbers ordered offense, defense, total, then their three ranks, then their three percentiles. All current players with positive logged minutes qualify. Rank equals one plus the count strictly above the displayed value. Equal values receive the same rank. Percentile equals 100 times the fraction below plus half the tied fraction, rounded to one decimal. The feed includes no names, prior ratings, coefficients or raw Synergy.

## Operation
The workflow uses the same GitHub repositories as skill grades. It runs following a successful main Refresh DI skill grades run, manually, or on a daily 23:27 UTC retry. It selects the newest available pregame Synergy export dated on or before the ESPN game cutoff, allowing three days of lag. The commit date is a freshness proxy. Source dates, IDs, coverage, rank math and score sums are checked. Build uses a disposable copy of the publisher with a lineup observer. Historical logs and V3 anchors are pinned. Rebuild locally with a fresh output directory:

```sh
bash impact_daily.sh ESPN_GIT SYNERGY_GIT PRIVATE_OUTPUT ESPN_SHA SYNERGY_SHA
node impact_web.cjs PRIVATE_OUTPUT/impact.json
```

Publication is enabled on main only. The workflow runs after changes to its own file on main, too. Set the GitHub repository variable IMPACT_RC2_PUBLISH to disabled and cancel pending publishers to stop updates. Unset or enabled allows main publication. A successful build stages only the numeric file. Never publish the build folder. Reruns skip identical files. Concurrent updates retry from the latest feed. Stale dates and coverage loss above 2% stop publication. Retain the V3 reader for website rollback.

## Validation
Using ESPN 6d68db3 and Synergy 6838db9, all 5,334 displayed rows including ranks matched the site-based replay. One small coefficient discrepancy between the archived research source and site produced four intermediate differences of 0.001. All displayed values matched. The initial local run exposed a missing position field in the anchor adapter, fixed in 9f2d8d8. All 38 Impact tests passed. The exact publish script on an isolated feed preserved concurrent changes, repeated without a duplicate commit and rejected a stale file. The [independent forecast comparison](IMPACT_RC2.md) remains pending. No website modification.

[Hosted branch run](https://github.com/BryceHaase8/kstate-mbb-data-feed/actions/runs/51633099295) passed all 38 tests and verified 5,334 rows through Dec 23. Hosted and local SHA256 matched at 9cbba5cfd298ccaf0079ac5af612d49788eff5364848e0927dd27bd77ac68be1. Upload and publish skipped as intended. GitHub flagged deprecated Node 20 action runtimes and ran them successfully on Node 24.

## Activation on Dec 24, 2026
[First main run](https://github.com/BryceHaase8/kstate-mbb-data-feed/actions/runs/51634632094) passed all 38 tests and published only impact.json at b077abb on skill-grades-feed. The anonymous download matched the tested file byte for byte. The browser reader verified 5,334 ranked rows through Dec 23, including 14 Kansas State rows. Independent forecast evaluation remains pending. The website is unchanged.

Next task is [website integration](IMPACT_SITE_PROMPT.md).
