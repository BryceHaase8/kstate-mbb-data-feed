# K-State Value | budget review, 2026-12-30
Research only. Parent retention-distributions-v31 698119c, latest website checkpoint V3.6 Purple consolidated TEST. Reviewed pinned main 21fcb4b scripts/roster_strategy/{README.md,build.cjs,value.js,strategy.js,market.js,offer.js,engine.js}, prior cap, pair and strategy experiments. No live website, feed or pricing changes. Run bash reproduce.sh from a clean copy here with Node 24, curl and sha256sum. Inputs pinned in script. Optional python3 chart.py requires matplotlib. Only aggregate statistics and the six requested examples stored.

![Budget response and quote loss](budget.png)

## Diagnosis
Each split contributes minutes × (market replacement cost per minute + (projected Impact minus position baseline) × (cap minus reserve minus replacement rotation cost) / (40 × Impact gap)). The sum is linear in minutes at constant productivity. A positive role can offset a negative one. Planned cost changes only vsPlan. Existing contracts affect feasibility, not this full-cap reference apart from the explicit reserve. Never subtract the reserve twice. Feed includes eligible, positive-games records with valid joins and non-held pricing. Market inflation depends on source tier and price. The Base market curve targets 70% aggregate uplift over the power reference group, with player-specific rates. Slot costs respond to inflation through the reference group. No separate Fit or continuity multiplier.

Replacement candidates are the lower half by uninflated price per MPG within each position among eligible power-school minutes ranks 6–9 with at least 150 minutes. Cost = summed scenario prices / summed MPG, Impact weighted by MPG. This is a modeled reserve sample, not the cheapest accessible Board replacement. Guard used twice. Base slot baseline Impact and cost per game minute: guards -0.400/$31,123, wing +0.016/$37,242, forward +0.512/$45,906, big +1.271/$45,710. Their full 200 minutes cost $7,644,185 plus $525,000 reserve. Target margin 14.594 (51st comparison team excluding K-State), gap 13.594. A proxy for bubble quality, not direct individual WAB pricing. A $1M cap increase raises dollars per full Impact by $73,561.

With 40 minutes per slot and a team exactly at target, signed credits sum to one. Raw dollar values plus reserve then equal the cap for ANY such lineup. A deficit requires buying more Impact elsewhere and the implied unit price rises with cap. This is defensible as a signed opportunity-cost ledger. It is not proof a real substitute became available or that the market price of a retained player fell. The formula can produce negative raw contributions and null (not $0) quotes. An explicit zero-minute role returns zero at valid budgets. No submitted plan prices influence these slopes. No evidence of a slider calculation defect.

## Reproduction
Morning 7468f3f and late c01c337 feed, same day. Inferred single-slot roles, not verified staff allocations. See results.json morning/current arrays for exact USD. Morning values in thousands:

|Player|Role|11|12|13|
|---|---|---:|---:|---:|
|Rechsteiner|1 × 30|1410|1582|1755|
|Vice|5 × 25|1585|1735|1884|
|Alexander|1 × 20|853|936|1019|
|Malovec|3 × 22|720|675|631|
|Abraham|3 × 18|546|493|441|
|Gilhool|4 × 15|519|461|402|

Late feed Base zero crossings for last three: $30.87M, $23.11M and $20.03M. Malovec 11 wing + 11 forward instead gives $784,066 → $691,819. Role matters. In population tests use feed slots and constant feed MPG; a separate 8, 18 and 30 minute sweep gave identical slope signs and null counts. No claim about manually assigned site splits.

## Full eligible pool
4,722 unique athletes. Negative raw values / unavailable by budget in millions. Dash means the entire model is unavailable because the baseline is unaffordable. No rounded zeros at observed MPG.

|Level|Floor M|6|8|10|11|12|13|15|18|20|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|None|5.93|0|21|1723|2242|2531|2735|2964|3140|3232|
|Conservative|6.73|–|0|244|1408|2039|2370|2753|3019|3125|
|Moderate|7.37|–|0|28|266|1331|1963|2524|2894|3027|
|Base|8.17|–|–|0|22|192|1016|2142|2713|2887|
|Elevated|9.13|–|–|0|0|6|89|1356|2391|2688|
|Aggressive|9.93|–|–|0|0|0|6|385|2064|2464|

Same 3,662 negative slopes at every level since the Impact references are fixed. Higher inflation uses up discretionary dollars, masking some nulls. Among 3,706 valid Base pairs at $11M and $13M, 2,646 fell. 994 newly unavailable, 22 already missing. 782 valid pairs crossed from at least projected market to below it and 76 crossed upward. These are mechanical offer flags, not observed decisions.

|Group|N|Decline %|Median signed change 11→13, $K|
|---|---:|---:|---:|
|Guard|1752|74.60|-67|
|Wing|1097|80.04|-80|
|Forward|1018|83.99|-90|
|Big|855|72.75|-85|
|Impact below 0|3565|98.43|-113|
|0 to under 2|601|25.46|50|
|2 to under 4|352|0|237|
|4+|204|0|512|
|25+ MPG|1036|44.21|46|
|10 to under 25|2175|78.34|-127|
|Under 10|1511|99.27|-71|
|Under 10 and market ≤250K|1337|99.93|-73|

## Alternatives
The experiments retain the original minimum-budget gate. None require new player estimates. A fixed $11M anchor is a sensitivity assumption from the example, not a validated policy. Below half of the role baseline at that anchor, use a positive exponential extension tangent at half, preserving quality order and avoiding hard zeros. Test this assumption separately before accepting it.

1. Clipping negative credit alone erases below-baseline quality differences. 500 synthetic target rosters at $13M show median $651K excess above budget.
2. Fixed discount holds below-baseline reference dollars and retains original upside. Preserves within-slot quality, but median excess $272K at $13M and $1.21M at $20M.
3. Scale every reference dollar with net budget. Median $1K excess at $13M, but all 4,722 shares of gross cap rise from 11 to 13 because the reserve stays fixed. Pure reference values without scaling instead leave nearly $2M unallocated at $13M.
4. Preferred research direction: hold discounted role values above the anchor, allocate incremental money to positive credit only, normalize against aggregate positive credit in benchmark lineups. Below anchor, scale with net cap. Equal-minute Impact order preserved within slot, distinct position references retained. No decreasing dollar values, negative values or rounded zeros across valid tested grids. 4,404 of 4,722 shares fall from $11M to $13M. No guaranteed exact reconciliation for every lineup. A single transferable player quote cannot generally satisfy both the original signed accounting identity for every possible roster and this monotonicity rule.

Synthetic test uses two eligible players per slot from opposite sides of slot target (baseline + gap/5), no duplicates, continuous minutes set to hit target exactly. No availability or price feasibility claims. On first 250 lineups mean positive credit implies 0.876 multiplier. On separate 250 simulated draws from same player pool $13M median error -$2K, P10/P90 -$146K/+$179K, versus +$278K unnormalized. At $20M -$36K median but -$670K/+$800K range. No inflation produces +$140K median at $13M. These are construction checks, not independent deal validation. Current raw identity reconciles exactly throughout. Moving anchor $10M to $13M changes Malovec's $13M quote from $753K to $645K. This sensitivity is material. Do not adopt these constants as production assumptions.

Actual school grouping check: 328 of 365 source teams with enough eligible bodies for 80 guard and 40 each other minutes. Proportionally reassign feed MPG within position capped at 40. No eligibility extrapolation to graduated players. Median total signed value excluding reserve fell $6.11M to $5.03M from $11M to $13M; 300 groups had a null by $13M. Preferred experiment rose $6.12M to $6.45M. These are remaining-player groups, not full historical rosters or spending forecasts.

## Decision consequences
Keep one understandable K-State reference amount. Separate actual willingness to spend through funded alternatives, shared constraints and measured WAB tradeoffs. A $700K hypothetical wing offer for Malovec changes from below to above current value as budget grows, even if nobody else becomes available. Under the preferred experiment the offer remains below value. It could still be a poor use of money if a specific better player is attainable.

Roster Economics and Offer Comparison gaps or baselines change. Retention and Salary Sensitivity reference prices change but fixed offers, exits, funding and planned salaries do not. Upgrades and Recommendations can change if filtered or sorted on surplus. Market Scarcity supply and Risk exposure based only on market prices stay fixed. Automatic optimization uses Impact and cost, unchanged unless reference values populate costs or gates. No direct WAB, odds, Fit, grades or Market Value change. This is a dependency review, not a live site trace.

Next research decision: agree whether the single number should be monotone and which economic reference should anchor it. No replacement authorized.
