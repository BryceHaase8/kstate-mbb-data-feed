# Offensive archetypes v0.2
2026-12-14 • research-skill-grades-20261212 • b941b1b

[Blind film instructions](FILM_ROLES.md) • [prior research and sources](CHECKPOINT_20261214_ARCHETYPES.md)

Ten overlapping styles. Handoffs remain context for linkage and review sampling only. Split pre-shot cutting and post-shot glass work. Fit the same nonnegative decomposition on 17 rates using offensive rebound play types in place of handoffs. Preserve the direct evidence gate, 80 minutes and 70% runner-up rule. National primary totals on Dec 12 were 807 spot-up, 508 ball-screen, 419 catch-and-drive, 394 offensive rebounder, 376 roll, 287 movement, 208 isolation, 164 pop, 130 cutter and 100 post. Of 5,587 players, 3,393 received offensive labels. All 189 former handoff primaries were reassigned. Defense and skill grades are unchanged.

99 received both cutter and offensive rebounder in either order. In later increments the two primary groups respectively recorded 2.79 versus 1.95 cuts and 3.17 versus 3.43 offensive rebounds per 40. The small rebound difference merits film review. Actual crashes without a credited rebound are incompletely measured.

## Independent responsibilities
Creation blends reference ranks of handling, drives, isolation, handler passing destinations and assists. Require two linked action families. A team leader meeting the high load threshold is primary, other qualifying creators secondary. Teams can have no primary. The exploratory thresholds and weights are in archetype_v02.py. 337 primary, 751 secondary, 1,950 off ball and 2,549 unknown. Of 404 scoring guards, 138 were primary, 213 secondary and 53 off ball. Guard designation uses listed position, shot volume and self-creation tendencies.

|Dec 10 responsibility|Later ball screens handled/40|Drives/40|Assists/40|
|---|---:|---:|---:|
|Primary|13.64|8.50|5.46|
|Secondary|8.31|6.52|3.87|
|Off ball|1.95|2.93|2.21|

180 connector and 246 facilitating big candidates. Connector requires modest shooting workload, non-creator usage and passing evidence. Facilitating big requires frontcourt usage, matchup or position support, assists and repeated post or screen passes. Passing counts reconstruct reported destination frequencies within each report. They miss extra passes, and assists depend on teammate makes. A facilitating big takes precedence over connector. The labels need film confirmation.

Dec 10–12 had 1,680/1,827 repeat primary styles and 1,606/1,651 repeat creator tiers among players with additional minutes and both labels. These cumulative samples overlap. Increment checks use available nondecreasing counts, not independent seasons.

## Low minutes
Test prior-year box rates (200+ minutes) against current established roles using held teams. Logistic classification got 144/331 correct versus 73 for always choosing the training majority. At a provisional .55 score threshold 44/63 matched. Of 316 historical matches under 80 current minutes, only 52 met that threshold. Keep prior_style_candidate private and separate. No automatic backfill. No players without prior evidence are assigned a historical role.

## Reproduce
Use the original pilot environment and pins. D must contain history.csv and team.json from the national review and the Dec 12 ESPN roster under baydata/data. Use a new private directory for the blind form. The public blank form has no names or predictions.

```bash
umask 077
export OPENBLAS_NUM_THREADS=1
node archetype_inputs.cjs "$REPO" "$SYN" "$D"
python archetype_v02.py "$D"
python archetype_v02_test.py "$D"
python archetype_test.py "$D"
python archetype_film.py "$D"
# After staff review
python archetype_film.py "$D" "$D/completed.csv"
```

National replay and both test suites passed. The 12-case Big 12 worksheet excludes K-State because earlier labels were shown. Cases target role boundaries and do not estimate national accuracy. Synthetic comparison and rejection of empty sheets passed. No staff film labels available. No changes to website, scheduler or staff records.

Next research task — compare independently completed staff sheets against each other and the frozen model, then investigate mismatches before changing rules.
