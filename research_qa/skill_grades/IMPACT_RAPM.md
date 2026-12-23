# Impact V4 • interior defense, Bayesian RAPM and scale
Dec 23 2026, impact-v4-audit from cbb2ec9. Offline development only. [Defensive context](IMPACT_ROLES.md) is the prior. The original five prospective forecasts are unchanged.

## Development comparison
Reuse Dec 9–13 and Dec 14–22. Net values are percent reduction in weighted squared scoring error versus equal teammates over 395 games and 53,751 estimated possessions. Higher is better. Last column is the later-window correlation of defensive estimates with subsequent teammate-relative lineup outcomes among 149 centers. It is noisy and does not identify individual causation.

| Adjustment | First | Second | Pooled | Centers |
|---|---:|---:|---:|---:|
| Context | .23596 | .23080 | .23260 | .183 |
| RAPM light shrinkage | .14332 | .22496 | .19640 | .112 |
| RAPM medium | .21572 | .23383 | .22749 | .165 |
| RAPM strong | .23111 | .23189 | .23162 | .178 |
| Rim access | .23145 | .23363 | .23287 | .188 |
| Rim conversion | .25051 | .21571 | .22788 | .121 |
| Opponent FT attempts | .24046 | .23901 | .23952 | .145 |
| Opponent offensive rebounds | .24212 | .23061 | .23463 | .181 |
| Screen outcomes | .19472 | .22007 | .21120 | .176 |
| Assignment variety | .23772 | .23189 | .23393 | .162 |
| Individual defensive boards | .24901 | .21755 | .22855 | .158 |
| All interior inputs | .24404 | .21793 | .22706 | .095 |
| All plus medium RAPM | .22035 | .21810 | .21889 | .082 |

The Gaussian posterior mode fits offensive and defensive deviations jointly to possession-weighted residuals with separate ten-player lineup columns centered within game and team. Shared training data between prior and likelihood makes this a regularization experiment. The three prior strengths are sensitivity checks. None consistently helped. The best pooled addition, opponent free throws, had a paired game bootstrap 95% interval of −.0133 to +.0271 percentage points versus context and weaker center correlation.

Rim is within five feet according to the archived publisher. Fit access per classified field goal and makes per rim attempt against opposing rotations. Free throws and opposing offensive boards use estimated possessions. These are on-court proxies affected by scheme, opponent selection and late fouling. No direct attribution of contests, specific pick-and-roll coverage or switches. Synergy screen outcomes and minimum exposure across guard, wing and big assignments proxy those responsibilities.

## Scale
Fit one weighted zero-intercept slope on the first window for each candidate. Apply unchanged to the second. Context improved from .23080% to .25512%, medium RAPM reached .25470%, and the full model .22102%. These dates were already used for development. No independent evidence of superiority.

Center each component by minutes across 5,334 active players. Among 2,439 with at least 200 minutes, the total 10th, 25th, 50th, 75th, 90th, 95th and 99th percentiles were −4.02, −2.15, −0.08, +2.52, +5.07, +6.70 and +10.01. The maximum +18.67 warrants scrutiny. Zero is a reference convention. Within-game centering removes between-team differences, so these numbers cannot establish national point values or high-major starter labels on their own.

## Reproduction
Use IMPACT_OFFENSE.md fixtures, the disposable patched publisher from IMPACT_PLAYERS.md and the same pinned input archive. Run python impact_lineups.py EXPORT PRIVATE_FIXTURES/zones.jsonl --zones, then OPENBLAS_NUM_THREADS=1 python impact_rapm.py PRIVATE_FIXTURES PAST_LOGS. Keep player checks private. 1,749 games passed extraction before downstream filters. An intermediate cleanup dropped the required split reference. Restored it for the final replay. All 16 impact tests passed. Independent 400-game comparison remains pending.

**Next task** — Test the provisional scale against later team margins per 100 with opponent and venue controls, including a check for overstatement among top-rated players.
