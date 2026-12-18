# Dec 18 · archetypes-v4 · from 99be71f

Research only. Daily-compatible separate player map keyed athlete:team. Keep existing defensive assignments separately. Run with umask 077 from this directory using python profile_v4.py ESPN_REPO SYN_REPO ESPN_REF SYN_REF ROSTER_REF NEW_PRIVATE_JSON. Requires daily_roles dependencies and its historical Dec 10 pins. Run python profile_v4_test.py for regression checks.

Dec 17 matched run (459791a, cbef0e4, 6a37b6f) passed. V4 uses the selected ESPN date instead of the legacy Dec 12 cap. Dec 10 comparison filters game rows to Dec 10. The old production pin remains untouched. Counts include 3,792 handler records with rim, midrange, three and pass breakdowns. Pass frequencies reflect recorded destinations, not all passes. Rejects, slips, coverage, handedness, efficiency and defensive specialties are outside this first pass. Matchup labels remain separate.

Heuristic position from roster size/position, handling, assists and interior activity. Rates use 40 extra exposure minutes. No historical individual priors yet. Fewer than 80 minutes or limited action evidence suppresses role and traits. 5,595 positions, 3,191 roles (35 labels), 2,935 players with traits (22 labels). 347 of 3,538 with 80+ minutes unassigned. Dec 10 assigned players with 150+ minutes retained 2,284/2,318 positions and 2,036/2,318 roles. Overlapping windows measure stability only. Synthetic tests passed for sparse evidence, ball-screen distinctions, shooting and forward separation. No film validation, scheduling or site deployment.

Next task: review positional boundaries and unassigned profiles against staff examples, especially Point Forward vs Passing Forward and guard vs movement shooter.

## Dec 18 · V4.1 on archetypes-v4 from 26d877d

[Catalog and gaps](PROFILE_CATALOG.md). New private command replaces the V4 invocation above. Run python profile_v4.py ESPN_REPO SYN_REPO ESPN_REF SYN_REF ROSTER_REF MATCHED_GRADES_JSON MATCHED_POSSESSION_JSON NEW_PRIVATE_JSON with umask 077. No production changes.

Dec 16 end-to-end replay (f671586, 9e69bc5) equaled cached evaluation. Dec 17 (459791a, cbef0e4, same roster 6a37b6f) used private daily grade rebuild and matched battle. Synthetic profile tests, stale date and key rejection, unique trait and label length checks passed. No contradictory pairs in four checks (drive direction, pass/score first, 3PT volume, P&R shot/pass). New grade-dependent labels are excluded from the longer Dec 10 diagnostic. Full model Dec 16 to 17 retained 222/258 roles among players with at least 80 previous minutes, an existing role and more minutes the next day. This is stability only. No film validation.

45 roles and 46 traits observed. Dec 17 assigned 3,328 roles, 3,120 players with traits. 104 roles under 80 minutes including 21 without minutes rely on previous season. At 80+ minutes 3,224/3,538 national, 101/106 on conference review list, 10/10 K-State. Only two Point Forwards. A trial prioritizing them over all competing labels overrode clearly stronger driving profiles and was discarded. Defensive thresholds reflect narrower grade distributions. No scheduled run or website change.

Next task is to replay a role-change threshold across multiple dated snapshots with particular attention to close competing labels and players crossing the 80-minute boundary.

## Dec 18 · V4.2 candidate on archetypes-v4 from d141cab

Use the V4.1 command with a new private output path and append the previous successful output's .private path after the initial run. Keep the state file private between runs. State keys include team, season and athlete. Same or future dates are rejected. The public-facing candidate still uses the V4 player schema. Existing matchup data remains separate. Never serve the .private file.

An established role changes on a clear same-position lead or a repeated candidate on two updates with added minutes. No change on idle dates. Position switches and losing a label require confirmation. Roles below 80 minutes yield immediately to current evidence at the threshold. Traits refresh separately. Thresholds are heuristic. A first update from empty history delays many changes. Evaluate continued operation separately.

Reproduce with profile_replay.py CACHE_PARENT using a12, a16 and a17 extraction folders and v41/scores as the baseline. Dec 10 comes from the frozen reference inside a12. Inputs are 18f2a5a/e006e23, f671586/9e69bc5 and 459791a/cbef0e4, roster 6a37b6f. Full matched Dec 16–17 test reduced changes from 36 to 3 among 258 previously labeled players with 80+ minutes who played. The separate four-date behavior-only replay excludes grade-dependent rules. Its final update had 21 changes among 260, 19 confirmed from earlier observations. These overlapping windows measure stability, not accuracy. No film review.

Reviewed changed roles, positional boundaries, Kansas State, Big 12 and national examples using action evidence. A single-game cross-position switch motivated requiring confirmation. See PROFILE_CATALOG.md for remaining limitations.

Dec 17 release candidate has 5,595 rows, 3,332 roles and 3,159 players with traits. At 80+ minutes, 3,228/3,538 have roles, including 10/10 Kansas State and 101/106 conference review players. Full CLI export matched replay after rebuilding with the position rule. Missing FGA synthetic test initially failed, fixed with an early return. Both profile_v4_test.py and profile_stability_test.py passed. No main, schedule or site changes. Next task is a staging workflow that persists protected state and publishes display fields separately after approval.

## Dec 18 · website handoff on archetypes-v4

PR 40 daily-profiles-v42 at d5f0e82 pins bb2b244. [Integration prompt](WEBSITE_V42.md) and adapter tests at 7fc88ac. Hosted read-only run 50330315050 matched Dec 16 SHA256. Local Dec 17 publication rehearsal reconstructed Dec 16 decisions using pinned snapshots and prior display labels, matched the Dec 17 release byte for byte and skipped a repeat. This avoids publishing private state. If the current raw candidate differed from the published role on an idle day, reconstruction can infer a pending change. Persistent state equivalence beyond the tested dates remains unverified. Both adapter snapshots passed 5,595 lookups and failure tests. Eight bad publication cases rejected. Existing grades, possession and roles remain untouched. No main merge, public profile URL verification or website deployment yet. Next task is approved merge and first live publication check.
