# Quick acceptance
Run node test.cjs for synthetic locked, exact budget, all nine coverage thresholds, missing data and duplicate checks. In the candidate run just three smoke tests.
1. Load the worker locally with no executable network dependency. Change inputs during a solve and verify stale results never render.
2. Compare Malovec at role value vs $1.5M. Verify 40 per position, 200 total, zero-minute spend counted once, same locked minutes and same eligible pool. Compare both resulting rosters against the actual depth chart. Repeat at equal price and fully locked. Salary-only differences must never change basketball outcomes.
3. Enable perimeter 30. Show coverage and the impact alternative. Confirm impossible budgets fail clearly.

## Development benchmark, archived inputs only
Chromium worker, 107 qualified archived Board candidates, ten rotation players. $12M less $525K outside rotation. Six fixed minutes in order Rechsteiner 32, Malovec 18 at forward, Abraham 16 at wing, Vice 30, Alexander 16 and Gilhool 8. Source prices for the other five were Base. Legacy floors Decisions 100, Shooting 80, Possession 60 and carry 60. Impact is the solver objective, not verified website AdjEM.
At $642,007 the objective was 14.190 with $11,264,698 rotation spend. At $1.5M it was 13.321 with $10,940,397 rotation spend. Perimeter 30 at the latter price moved coverage from 8 to 34 and objective to 12.145. All nine goals at 40 improved three-shooter coverage from 20 to 26 and objective fell to 13.319. No mandatory targets recommended.
Observed single cold solves by scenario in ms, one sample each: none 456, conservative 711, moderate 900, base 1314, elevated 578, aggressive infeasible 191. Preference runs 1165–1577 ms. Hardware and pool dependent. No private board rows are included.
The exact candidate ZIP was unavailable. Actual adapter wiring, live Board runtime, saved scenarios and full-site projections remain site-side checks.
