# Two-way role pilot v0.3
2026-12-14 · research-skill-grades-20261212 · implementation eaed0a2

Keep [v0.2 offense](CHECKPOINT_20261214_ROLES_V02.md), including separate Cutter and Offensive rebounder, creation tiers and overlapping scoring guard, connector and facilitating big tags. No handoff role. History remains supplemental.

Defense describes opponents guarded. Require 80 minutes and 25 attributed matchups across complete guard, wing and big reports. Preserve exact leaders together (94 ties). Show a second matchup at 70% of the sole leader's count or higher (1,479 players). Frequent screens (796) describes exposure only. Missing action evidence leaves this blank.

## Evidence
Matched Dec 10 and 12 ESPN f83b696/18f2a5a and Synergy e4d71d7/e006e23, retrospectively aligned to roster 6a37b6f. Run archetype_inputs.cjs with the staged roster as fourth argument and copy that roster into the output directory as roster.json. Pass this directory to archetype_v03.py and archetype_v03_test.py. Keep outputs private.

Of 5,595 players, 3,398 have offense, 3,287 defense and 3,277 both. At 150+ minutes 2,546 of 2,586 have both. Among players adding minutes with labels on both dates, offense repeated for 1,681/1,831, creation for 1,605/1,654 and defense for 1,617/1,792. Cumulative samples overlap substantially.

On held-out teams (404 players, 2,839 later opportunities), none of 3–6 clusters beat largest matchup for later action rates. Four groups yielded weighted mean squared error 0.026926 vs 0.026599. Benchmark resolves ties by column order. Screen tag reduced error 1.48% but the team bootstrap interval for absolute gain included zero (-0.001894 to 0.002813). Drive, post and isolation tags increased error. Short window, no evidence of season-long reliability.

Both pilot test suites passed, including missing data, boundary counts, ties, row order, grade independence and blank form checks. Staff agreement untested. No production changes.

## One next task
Collect independent film labels for the same 12 blinded cases using [offense](BLIND_ROLES.csv) and [defense](BLIND_DEFENSE.csv) before revealing predictions. Record opponent type guarded most, any regular alternate and frequent screens faced. Allow ties and unknowns. Compare each field separately and flag disagreements for review.
