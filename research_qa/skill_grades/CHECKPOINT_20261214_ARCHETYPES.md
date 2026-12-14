# Archetypes v0.1 for roster research
2026-12-14 • research-skill-grades-20261212 • 0f3fccb

Describe the player's current job, then use the 20 separate skill grades to evaluate its execution. Keep projected Big 12 roles separate. This prototype changes no website, grades, staff data or refresh job. The reviewed feed has no Roster Tool implementation to integrate here.

## Research translated into decisions
- [Project research](RESEARCH_METHODS.md) calls for functional primary and secondary roles, empirical clustering, staff validation and distinct fit and ability measures.
- [BBall Index offense](https://www.bball-index.com/nba/about/offensive-roles) motivates half-court deployment. [Defense](https://www.bball-index.com/nba/about/defensive-roles) motivates matchup-based assignment. NCAA data here measures attributed chances, with less detail than tracking minutes against identified creators.
- [Synergy player stats](https://support.synergysports.com/support/solutions/articles/39000033829-player-stats) distinguishes play types and transition. Use separate count columns for overlapping reports. Transition can be a later modifier.
- [Yamada and Fujii](https://arxiv.org/abs/2403.13821) examine shooting style and offensive role separately for lineup analysis. Our DI factors and thresholds are local experiments. The sources do not prescribe these ten roles.

## Offensive jobs
The last two columns compare the primary group against other classified players on a later diagnostic action per 40 minutes. Numbers use Dec 10 labels and valid Dec 10–12 increments. Counts of primary labels are from Dec 12.

|Job|Diagnostic action|Primary|Group|Others|
|---|---|---:|---:|---:|
|Ball-screen organizer|Ball screens handled|441|11.70|3.97|
|Isolation creator|Isolation possessions|201|2.08|0.73|
|Catch-and-drive attacker|Drives starting on a catch|430|2.13|1.32|
|Spot-up spacer|Stationary three attempts|804|2.54|1.57|
|Movement shooter|Off-screen possessions|238|2.52|0.74|
|Handoff receiver|Handoff possessions|189|1.95|0.85|
|Cutter / glass attacker|Cuts|313|2.34|1.22|
|Roll screener|Rolls|492|12.42|1.84|
|Pop screener|Pops|175|3.81|0.81|
|Post option|Post touches|110|6.76|1.43|

## Placement
1. Match by ESPN athlete and team ID using existing alias and ambiguity safeguards. Use ESPN f83b696 and 18f2a5a, Synergy e4d71d7 and e006e23, with matched cutoffs Dec 10 and 12. Require 80 minutes, at least two shot-creation and three qualifying action reports for offense. Assign no role if insufficient. Grades remain available.
2. Fit nonnegative matrix factorization on 17 per-40 features from eligible players with 150+ minutes on Dec 10. Divide each feature by its reference 95th percentile and clip at 1.5. Include passes indirectly via assists and glass activity via offensive rebounds. These two realized outcomes are imperfect tendency proxies. Exclude grades, efficiency, listed position and player names. Sparse missing entries become zero recorded counts after linkage checks, which can understate roles when reports are incomplete.
3. Match normalized components to basketball definitions by maximum total cosine similarity. Project each player with nonnegative least squares. Require three direct observations on at least one defining measure. Use the largest surviving weight and optionally the runner-up at 70% or more of the first. Weights are descriptive, not probabilities. Reuse the initial reference across snapshots.
4. Separately track ball-screen responsibility. Lead requires the top eligible team count and at least the national 85th percentile rate. Supporting starts at the 60th percentile. Others with reported handling are limited. Missing handling stays unclassified. These are proposed rules. Teams can have no lead or a tie. This axis can identify a lead handler who also moves off screens.
5. Guard, wing and big matchup labels follow reported chances. Require 80 minutes, two reported groups and 25 combined chances. Use the same secondary ratio. Dec 12 primary counts were 980, 1,572 and 733. Subsequent corresponding matchup shares were 45.0%, 45.4% and 44.9% versus 29.9%, 35.3% and 19.7% for peers. A broad mix does not establish switchability. Avoid claiming stopper, anchor, drop coverage or specific assignments without further evidence.

## Validation
Seven through eleven factors had normalized reconstruction errors of .1263, .1132, .0980, .0786 and .0657 on 531 players held out by team ID modulo five. Ten separates isolation from organization and rolling from cutting. Eleven splits glass and cuts further. Ten is an interpretability decision. Lower reconstruction error by itself does not validate a taxonomy.

Of 5,587 profiles, 3,393 had offensive labels (1,714 secondary) and 3,285 defensive labels (1,572 secondary). For each side 38 of 2,583 with 150+ minutes were unclassified. Among 1,399 established players per side with new minutes and repeat labels, 1,283 retained the offensive primary and 1,299 the defensive primary. The earlier primary remained in the top two for 1,388 and 1,394. Overlapping cumulative samples favor agreement. Later action comparisons require positive additional minutes and comparable nondecreasing counts. Coverage selection, report corrections, shared actions and team pace remain limitations. No independent season, film validation or reliable projection of transfer role yet.

Run from this directory with a private scratch directory D. Requires Node, Python, NumPy, pandas, SciPy and scikit-learn. Keep private inputs, labels and learned parameters outside Git.

```bash
umask 077
node archetype_inputs.cjs "$REPO" "$SYN" "$D"
OPENBLAS_NUM_THREADS=1 python archetypes.py "$D" "$D/roles.private.json"
OPENBLAS_NUM_THREADS=1 python archetype_test.py "$D"
```

National run, missing matchup and handler tests, zero-minute fallback, grade independence and order checks passed.

Next research task — compare assignments against blind staff film labels on a stratified Big 12 sample, emphasizing hybrid creators, handoffs and the cutter/glass split before locking thresholds.
