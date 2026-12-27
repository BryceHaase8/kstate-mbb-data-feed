# V1.3 release evidence
GitHub Actions 52158925902, Dec 27, browser fixture with 12 synthetic players and 10 slots. Chrome exercised five salary points (430 ms), two packages (178 ms), three different retained groups (232 ms), four stress cases (196 ms), with/without (182 ms) and seven market groups (39 ms). Local worker and HiGHS, no external solver. Earlier browser harness checked text before a UTF-8 fixture finished loading. Fixed fixture encoding and wait condition. Two subsequent runs passed. Times include UI overhead for this small fixture only. Tests use fixed synthetic WAB values for plumbing. They do not evaluate basketball accuracy. Run node test.cjs, node decisions-test.cjs, then node desk-test.cjs with Chrome and playwright-core 1.55.1.

Before deployment check the site callback with the same minutes and athlete IDs as a manual scenario, the save-copy behavior and actual staff board runtime. Previous version evidence follows, separate from V1.3.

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

## 1.2 decision tests • Dec 27
Run node decisions-test.cjs and node test.cjs from the extracted directory. Synthetic constant WAB exercises threshold code only. Fully locked 10 × $100, $50 outside, $1,100 cap. $150 fits, $151 fails. Optional release at $25 plus a $50 replacement produces $1,025 spend. No payroll or staff data included.
 
Archived Chromium test using the six fixed roles and 107 candidates above, V1.1 archived impact and cost inputs. Five offers took 4.09 seconds total. The table reports the linear optimizer objective and unallocated dollars after reserve. These are fixture benchmarks, not current site forecasts.

| Malovec | Objective | Left |
|---:|---:|---:|
|644142|14.190|208167|
|750000|14.190|102309|
|1000000|13.544|337262|
|1250000|13.544|87262|
|1500000|13.321|534603|

Two packages and a repeated cached plan took 2.07 seconds. A $136,004 transfer between two locked salaries preserved total and impact. Open Malovec with a hypothetical $100K surviving commitment produced both five and six returner solutions. Flexible with/without objective 14.690 vs 15.878, $270,831 additional spend with him. This is a different minutes assumption. Missing one selected target cut the baseline objective from 13.544 to 13.464. Availability and depth are scenario tests. No predictive claim. 
Verify in the actual site that unchanged locked rosters give identical projections, equal-cost packages preserve cash, and saved copies reopen with exit charges intact. Compare a range result directly to the same manual depth chart. Check missing inputs, clear on edits and keep private staff data out of public files. Browser worker, range and plan UI, cancellation and model fixtures tested locally. Candidate adapter, actual live WAB and deployed styles untested.
