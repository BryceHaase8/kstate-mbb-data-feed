For Portal_V8_Daily_Roster_TEST.zip use **Netlify.html**. See [deployment notes](NETLIFY.md).

[Current NCAA Tournament estimate and validation](TOURNAMENT.md)

[Staging results and tournament benchmark](RELEASE.md)

[Release checklist and future recruiting fit](ROADMAP.md)

[Lineup combinations · staff guide and validation](LINEUP_FIT.md) · This cumulative build adds six planning checks under Team Strengths.

[Defensive adjustment and test results](DEFENSE.md) · This cumulative staging build adds a team-only transfer adjustment.

# Transfer estimates for V8 · December 14, 2026

Use the original Portal_V8_ARCHETYPES_TRAITS_TEST.zip with this cumulative patch. The previous daily patch is included. This is a staging experiment.

## What changes

In Team Strengths expand Rotation & roles. Each incoming DI player with verified data has a K-State minutes estimate, source MPG and separate offensive and defensive estimates. Positive values improve the projected margin. These are model contributions per 100 possessions at 40 minutes. At 20 minutes each counts half as much. The assignment drives team simulations. Auto-fill uses projected minutes as a ranking input and still applies existing rotation caps. Staff can override the allocations. K-State incumbents keep their current-season treatment.

The transfer step uses minutes, within-team box production, and source and destination ratings computed from the same dated snapshot. It reduces credit carried from teammates and uses schedule-adjusted program strength to represent competition level. No conference label penalty, staff score, old BPR, NIL or discontinued input is required. The relative strength of Kansas State enters an incoming player's estimate, so this is a K-State scenario tool. It is less certain for wholesale roster turnover. Offense and defense are proxies and cannot isolate individual causal value, especially on defense.

## Evidence

Used ESPN archives e5a1de3 for historical replay. Explored regularized fits across 2022–23 through 2024–25 outcomes and chose a simplified rule before checking 2025–26. The test links consecutive seasons by athlete ID, excludes ambiguous teams and requires both source-date school ratings. Verified different ESPN team IDs in the season table for every held-out pair. Results cover players who appeared at the destination. Minutes are per game played. Players without subsequent verified games are excluded.

Mean absolute errors for 2025–26, carrying source values forward versus translating to the new program. The early and full samples overlap.

| Source cutoff | Players | MPG | Offense proxy | Defense proxy | Combined proxy |
|---|---:|---:|---:|---:|---:|
| Dec 13, 2024 | 1,330 | 8.56 → 6.51 | 1.42 → 1.23 | 0.94 → 0.77 | 1.84 → 1.60 |
| Full 2024–25 | 1,358 | 8.65 → 6.43 | 1.33 → 1.16 | 0.94 → 0.72 | 1.72 → 1.46 |

Full-year paired destination-team bootstrap intervals for improvement were 1.88–2.56 MPG and 0.19–0.33 combined proxy units (95%, 2,000 draws). The combined target is the same model's next-season estimate. It includes destination team results. This does not establish improvement in actual wins or NCAA selection. Assigned-minute changes scale contribution linearly. Changes in usage efficiency remain untested.

A separate one-day check of 705 players in 36 games used Dec 12, 2026 grades to predict Dec 13 outcomes via five folds grouped by game. Adding 20 grades to box averages slightly worsened minutes error (5.365 → 5.405) and points error (4.055 → 4.059). Keep grades in the scouting display. Multi-season historical grade snapshots are needed for transfer testing.

For reproduction, run history.cjs then transfer.cjs with Node 22+ from a scratch directory containing past/games_*.json from the archive. Keep replay.json private. Run grade_check.py on the dated fixture described below with feed/grades.json, NumPy and scikit-learn. Chromium checks verified a transfer changed projections, auto-fill retained 200 minutes, the 20 grades remained visible, reordering was stable and the offline installer produced all 440 expected files. Scheduler runs remain unverified.

Extract this patch, open Build.html in a current browser, select the original ZIP and choose Build and download ZIP. The installer works locally. It checks SHA-256 hashes on the seven affected files. The page bundles fflate 0.8.2 under its MIT license. Stage the resulting archive privately. The original website and private player files stay outside this repository.

Alternatively, with Python 3 run `python apply.py Portal_V8_ARCHETYPES_TRAITS_TEST.zip Portal_V8_Daily_Roster_TEST.zip` from the extracted folder. Use a new output filename. The browser and Python installers produced matching contents across all 440 files in testing.

## Daily behavior

The open, visible Roster Tool checks the ESPN archive manifest every 15 minutes. A changed publication triggers a full build using the 2027 roster identity map and 128 game log files, about 6 MB uncompressed in the test. The browser keeps the last validated result when possible. Partial or older archives are rejected. On failure it retries after a minute while open. The tool never automatically alters staff minute assignments on a data refresh.

Team Strengths uses the existing dated grade and role feeds independently. All 20 skills use planned minutes divided by covered minutes, excluding zero minutes and missing grades. Select a skill to see the individual grades and role details. The projection engine does not add skill grades a second time. Financial scenarios and player drawer data remain separate.

## Experimental model

Only current verified DI games with two matched teams, plausible minutes and possessions, and matching point totals are used. Team possessions average both sides' FGA + 0.475 FTA − offensive rebounds + turnovers. The home adjustment is 1.5 points per side and the iterative opponent adjustment shrinks toward four league-average games. National ranks substitute the scenario for Kansas State among current teams.

Each player's offense and defense start from the source team's adjusted efficiency relative to the league. Credit depends on minutes. Centered production adjustments use scoring relative to shooting attempts, assists, offensive rebounds and turnovers on offense, and steals, blocks, defensive rebounds and fouls on defense. Rates shrink toward team averages over 160 minutes. Both components are centered so a team's observed minutes reproduce its adjusted ratings. These are planning estimates that include teammates and scheme. They do not isolate causal player value. Box data misses important defensive work. Transfers may carry excessive source-team credit. Coefficients and simulated uncertainty are provisional assumptions.

Auto-fill uses translated minutes for incoming players and observed minutes plus production for incumbents. Manual scenarios allow up to 40 unverified minutes at league average with a warning. More than 40 missing minutes or a rotation outside 200 total and 40 per player pauses projections. No stored BPR, recruiting score, staff rating, NIL estimate or old opponent ratings enter the new forecast. Existing descriptive metrics elsewhere remain distinct.

The 10,000 simulations use the included full-season schedule, current opponent estimates, performance variation and the current No. 51 team as a bubble benchmark. WAB ≥ 0 is a threshold frequency. The separate tournament estimate is described in TOURNAMENT.md.

## Checks

With the December 13 archive, the model retained 1,848 games, 365 teams and 5,119 players with usable minutes. A December 5 cutoff predicted 208 of 277 subsequent DI game winners through December 13. Brier loss was 0.160 vs 0.211 for venue alone. This small retrospective check tests team strength only. Expanded-field validation remains outstanding.

Run node PATH/validate.cjs from a fixture directory containing rosterlive (the fast 2027 roster JSON) and public/portal_game_logs_2027 for the December 13 snapshot. Checked date advancement with unchanged minutes, interrupted load, recovery and rollback. Chromium checks used captured feeds and the embedded grade backup. Checked 20 grades, drilldown, missing player minutes, zero minutes, 200-minute auto-fill and roster reordering. Live scheduled grade and role publication remains unverified.

Next step is private website staging with live feeds and staff comparison of realistic rotations.
