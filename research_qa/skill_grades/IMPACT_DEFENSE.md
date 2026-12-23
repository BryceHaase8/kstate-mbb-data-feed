# Impact V4 | Defensive matchup and independent total audit
Dec 23, 2026 · impact-v4-audit from 23c3c9c · offline only.

## Design
Retain the [lineup study](IMPACT_PLAYERS.md) and its split as the reference. The first Synergy snapshot was committed Dec 8, so omit that day's games. Compare Dec 9–13 and Dec 14–22. These windows were used in earlier development and are not independent confirmation. Partial ESPN lineup coverage and reconstructed assignments limit generalization.

Use dated roster joins and require matching ESPN team IDs. Synergy supplied at least one positive count for 4,947/5,214 and 5,013/5,267 players respectively. Test drives, isolation, post-ups and screens, then guard, wing and big matchup reports. Shrink points per chance, rim frequency, turnovers and fouls toward leave-one-out teammate estimates within each report. Do not sum overlapping reports. Missing outcome residuals are neutral. Workload uses chances divided by minutes plus 100. Its adjusted version removes a quadratic exposure curve by listed position among positive reports. Opponent difficulty measures exposure to opposing lineup scoring and creation relative to the game average. There are no named scorer-defender pairings here.

Fit defensive adjustments against residuals within training games with ridge shrinkage. The independent version fits both sides from current and prior box rates, minutes and lineup outcomes without V3 inputs. These estimates identify differences within rotations, not a national above-average point scale.

## Lineup results
395 games, 53,751 estimated offensive possessions. Percentage reductions in weighted squared error relative to treating teammates equally. Higher is better.

|Variant|Dec 9–13|Dec 14–22|Combined|
|---|---:|---:|---:|
|Even V3 split|0.1515|0.1927|0.1783|
|Frozen V4 split|0.1796|0.2047|0.1959|
|Add workload|0.1998|0.2050|0.2032|
|Adjust workload for minutes and position|0.1896|0.2021|0.1977|
|Add action outcomes|0.1658|0.2031|0.1901|
|Add matchup outcomes|0.1578|0.1818|0.1734|
|Add opponent exposure|0.1793|0.2045|0.1957|
|All reports plus exposure|0.1729|0.1939|0.1865|
|Independent total|0.1557|0.1248|0.1356|

The workload advantage was 0.0073 percentage points (paired game bootstrap 95% interval −0.0045 to 0.0198). Shared teams and multiple comparisons make intervals exploratory.

## Separate defensive check
Estimate new rim attempts plus fouls from changes in cumulative drive frequencies between Dec 13 and 21. Require at least five additional chances, plausible deltas and two eligible teammates. Weight by new chances and remove team means. This is a containment proxy affected by assignments, help, rounding and feed revisions. It does not isolate causal defense. No Dec 21 outcome used in fitting.

Among 868 defenders and 6,048 new chances, correlation with subsequent containment was −0.075 for the frozen defensive split, −0.093 for the independent alternative and +0.104 for a stabilized direct drive measure. Adding a one-point tilt per standard deviation of peer-adjusted containment lifted the split's correlation to +0.018 but lowered combined lineup gain to 0.1476%. Keep containment separate. Retain the frozen split as a research benchmark only.

Run node impact_matchups.cjs ESPN_REPO SYNERGY_REPO PRIVATE_FIXTURES followed by python impact_defense.py PRIVATE_FIXTURES PAST_LOGS. Recreate the prior fixtures including IDs with the updated V3 reference extractor. Keep derived reports local. Eight unit tests and replay passed. No new games beyond Dec 22 were available. Independent replication remains unrun.

**Next step** — Freeze the reference and workload models, then evaluate both on newly verified games after Dec 22 with results by defensive role.
