# Impact private daily replay • Dec 24 2026
Branch impact-v4-audit from 19ee79b. No live workflow, website or grade changes. Leave V3 in production. The [transfer study](IMPACT_DESTINATION.md) used a box-derived target. Its encouraging correlations cannot establish lineup value.

## Decision
Retain the calibrated defensive-context model for research. Keep the team benchmark and transfer minutes estimates separate. Do not add RAPM residuals, the entire interior block, presumed absences, inferred positional penalties or high-major corrections to live ratings. Reject the destination box proxy for staff use as Projected Impact. Do not display a difference between current and destination scores. A destination estimate for an existing K-State player is null.

## Reproduction
Use a private disposable export of ESPN 6d68db3 including all 2,227 game files, player box, roster, 128 log shards and the factual and manifest JSON files. Apply impact_observe.patch to the disposable publisher per IMPACT_PLAYERS.md and place historical V3 prior.json at the export root. Use the archived site reference, historical logs and research_team_context.json from IMPACT_TEAMS.md. Pin Synergy 6838db9. Run from this directory with absolute paths.

    bash impact_refresh.sh EXPORT PAST_LOGS TEAM_CONTEXT SITE ESPN_GIT SYNERGY_GIT ESPN_SHA SYNERGY_SHA --review
    node impact_shadow.cjs EXPORT/impact-shadow.json

Omit --review for a routine shadow rebuild. Run serially after a complete source refresh. The scripts do not install a scheduler, fetch credentials, publish artifacts or change the site. Snapshot dates are commit dates for Synergy, not a claim of full play coverage. A snapshot later than the game cutoff or over three days old stops the build. Keep static December model assumptions under review before any later-season use. Use a new isolated export for each revision and carry forward the last valid shadow file if comparing release coverage.

## Contract
Private JSON schema 1, season 2027. Exact athlete:team key. Each row contains current context and a nullable destination proxy, each ordered offense, defense, total. The reader rejects wrong dates, unknown identities, incompatible metadata and inconsistent sums. Only research-only status is supported. Player-level exports, external targets and coefficients do not belong in a public website bundle.

## Evidence and limitations
Reconstruct transfer forecasts from the previous full season and destination identity, with training classes ending 2024–26. No current performance features. This is retrospective and conditional on a transfer playing. Use game-side centered offensive and defensive scoring residuals per 100, controlling for other players with half of qualified prior V3 on each side and zero for missing history. Remove each focal player's own prior from the adjustment. Require at least 50 weighted centered exposure on both sides. Compare transfers within destinations with at least two qualifying transfers by subtracting their group means.

| Group | N | Offense | Defense | Total | Raw total | Within destination |
|---|---:|---:|---:|---:|---:|---:|
| Transfers | 1,285 | −.010 | .101 | .042 | .027 | .005 (1,244) |
| High-major move-ups | 193 | −.083 | .064 | −.050 | −.062 | −.018 (178) |

Lineup outcomes are noisy and correlated across teammates. They do not establish cause. This is a different test from forecasting box scores. Do not interpret negative small correlations as evidence that moving up makes a player worse.

Through Dec 23, 1,756 games passed reconstruction and 1,477 passed final filters. Six post-Dec 22 games qualify toward the original 400. Frozen SHA256 unchanged. Of 1,867 players below 100 minutes, 114 reached absolute current Impact 5 before rounding and 115 after rounding versus 26 in the V3 replay. One had −14.43 after 14 minutes. This is a scale and exposure warning, not proof of individual error.

30 tests passed. A fresh rebuild and an incremental lineup replay produced byte-identical private JSON. The QA reader checked 5,334 active rows, including 5,320 non-K-State projections. No private data committed. The scheduled refresh and live website integration remain inactive.

**Next task** — Test minutes-dependent shrinkage of current Impact versus the V3 prior using later lineup outcomes by exposure, preserving the original independent test.
