# Dec 18 · archetypes-v4 · from 99be71f

Research only. Daily-compatible separate player map keyed athlete:team. Keep existing defensive assignments separately. Run with umask 077 from this directory using python profile_v4.py ESPN_REPO SYN_REPO ESPN_REF SYN_REF ROSTER_REF NEW_PRIVATE_JSON. Requires daily_roles dependencies and its historical Dec 10 pins. Run python profile_v4_test.py for regression checks.

Dec 17 matched run (459791a, cbef0e4, 6a37b6f) passed. V4 uses the selected ESPN date instead of the legacy Dec 12 cap. Dec 10 comparison filters game rows to Dec 10. The old production pin remains untouched. Counts include 3,792 handler records with rim, midrange, three and pass breakdowns. Pass frequencies reflect recorded destinations, not all passes. Rejects, slips, coverage, handedness, efficiency and defensive specialties are outside this first pass. Matchup labels remain separate.

Heuristic position from roster size/position, handling, assists and interior activity. Rates use 40 extra exposure minutes. No historical individual priors yet. Fewer than 80 minutes or limited action evidence suppresses role and traits. 5,595 positions, 3,191 roles (35 labels), 2,935 players with traits (22 labels). 347 of 3,538 with 80+ minutes unassigned. Dec 10 assigned players with 150+ minutes retained 2,284/2,318 positions and 2,036/2,318 roles. Overlapping windows measure stability only. Synthetic tests passed for sparse evidence, ball-screen distinctions, shooting and forward separation. No film validation, scheduling or site deployment.

Next task: review positional boundaries and unassigned profiles against staff examples, especially Point Forward vs Passing Forward and guard vs movement shooter.
