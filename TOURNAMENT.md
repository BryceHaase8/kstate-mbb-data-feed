# NCAA Tournament estimate · 2026–27 Kansas State

Use this for comparing hypothetical full-season rotations. It assumes postseason eligibility. It updates with the rotation and daily efficiency ratings. It does not use current wins, NET, injuries, projected bracket seeds or committee rankings. WAB and expected wins still use schedule simulation. An opponent-only schedule change at fixed roster strength does not change this estimate.

## Two routes

The [NCAA selection guide](https://www.ncaa.org/championships/march-madness/selections-101/division-i-mens-basketball-championship/) specifies 32 automatic and 44 at-large bids. Using projected offensive efficiency minus defensive efficiency, fit one logistic regression to conference championships and a second to selections among nonchampions. Add the title probability to the probability of losing the title race multiplied by the conditional at-large probability. Both terms in the expandable display are unconditional. The title model pools comparable leagues and does not simulate individual Big 12 tournament matchups.

## Historical checks

The comparison group comprises the ACC, Big East, Big Ten, Big 12, SEC and the Pac-12 through 2024. Matched 294 of 314 team-seasons from 2023–26 including all 22 champions. For each test year fit on earlier years only, starting in 2023. Use historical 68-team rules throughout evaluation.

| Test year | Teams | Actual bids | Estimated | Brier score |
|---|---:|---:|---:|---:|
| 2024 | 74 | 32 | 38.0 | .1718 |
| 2025 | 77 | 37 | 38.4 | .1735 |
| 2026 | 74 | 37 | 40.5 | .1491 |

Across 225 forecasts, Brier loss was .165 for roster margin, .167 for expected WAB standardized to 32 games and .184 for prior team margin. Lower is better. The schedule comparison was close and won in 2026. In the 20–80% group the margin model projected 75.2 bids versus 64 observed. Big 12 alone had 24.6 projected versus 22 actual in 41 cases. Treat the estimates as potentially optimistic. The underlying player model has been studied on these years. Historical teams use December participants and prior season evidence. Live rotations may use current-season evidence and staff minutes.

## Expansion sensitivity

The historical average was 36.5 at-large slots. Of 16 at-large First Four entrants, 11 came from these leagues. As a scenario, allocate that share of the 7.5 additional slots to these leagues and scale by 294/314 coverage. This adds 4.83 expected bids per season to the matched sample through a +0.4053 shift in conditional at-large log odds. The alternative scenarios assign none or all to these leagues. These scenarios only vary slot distribution. They are not statistical error bounds. No expanded tournament has yet been observed. Refit after 2027 selections and check calibration before reusing for another season.

The local staging auto-fill produced 16.18% (1.68 title plus 14.50 at-large), with 11.85% and 18.61% under the alternative assumptions. One transfer plus reallocation gave 20.44%. No price inputs. Missing-minute limits remain in effect.

## Reproduction

From the private replay working directory described in RELEASE.md, use field.py outputs including daily ESPN scoreboards. Save public/research_team_context.json from commit 50c6287 as confold for conference labels only. Place ESPN men's college basketball scoreboard JSON in finals/YYYYMMDD using dates=YYYYMMDD&groups=50&limit=500 for Selection Sunday and the preceding Saturday each year. Run selection.py with pandas, SciPy and scikit-learn. Compare printed coefficients and offsets to bid.js. Run node bid_test.cjs for probability arithmetic and monotonicity. Browser checks included a price edit, invalid rotations, a transfer and local scenario reload. Browser and Python patch results matched across 440 files.
