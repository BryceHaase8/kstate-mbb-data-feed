# Impact V4 • offensive workload and frozen forecasts
Dec 23 2026 • impact-v4-audit from c9b2e3a • feed 3a445a8 • offline only

Reused [defensive replay](IMPACT_DEFENSE.md) dates and 395 games with 53,751 estimated possessions. Percent reduction in within-game weighted scoring error squared relative to equal teammates, higher is better. Chance sensitivity counts second chances separately.

| Model | Dec 9–13 | Dec 14–22 | Pooled | Chance |
|---|---:|---:|---:|---:|
| V3 allocated equally | .1515 | .1927 | .1783 | .1570 |
| V3 split | .1796 | .2047 | .1959 | .1870 |
| + creation | .1934 | .2220 | .2120 | .2079 |
| + creation adjusted for position and minutes | .1758 | .2049 | .1947 | .1859 |
| + defensive workload | .1998 | .2050 | .2032 | .1930 |
| + both workloads | .2147 | .2233 | .2203 | .2152 |
| + all offensive features | .1557 | .1946 | .1810 | .1774 |

Fit ridge corrections to training residuals with quarter weight. Creation uses drives, ball handler picks and isolations separately per minutes plus 100. Combined adds the existing defensive workload correction. Paired 3,000-game-resample interval for combined gain vs split +.0062 to +.0423 percentage points. Exploratory only given repeated teams and model selection. Adjusted creation loses the gain. Role and opportunity may explain it. No causal or transfer claims.

Movement alone reached .2031%, spacing proxies .1994%, drive pass frequencies .1966%, stabilized efficiency .1613%. Independent box/history model .1356%, with all offensive additions .1165%. Keep V3 anchor. Later-window offensive correlations with subsequent lineup results for players below 300 prior minutes including missing history improved .0454 to .0543 (1,432 players). Defensive workload hurt centers (.2157 to .1809, 149 players). Require at least 10 units of centered exposure on each side. These are noisy teammate-relative diagnostics.

## Replay
Follow IMPACT_DEFENSE.md and save public/portal_factual_data.json from f38f9a0 as f21.json. Run node impact_offense.cjs ESPN_GIT SYNERGY_GIT PRIVATE_FIXTURES then OPENBLAS_NUM_THREADS=1 python impact_offense.py PRIVATE_FIXTURES PAST_LOGS. Ten impact unit tests passed. Two development replays matched. Private Dec 22 ESPN and Dec 21 Synergy freeze covers 5,334 unique IDs, including 5,026 with offensive reports. SHA256 a9e4a6cfd7b7c0ffeed751f35bf4223d82d67e75e2cb38a10310c082aa838230. No later verified games available.

**Next task** — Score the five frozen forecasts on the first 400 verified games after Dec 22 without refitting. Compare combined against split as primary, with defensive position checks including centers.
