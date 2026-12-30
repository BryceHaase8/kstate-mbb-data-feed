# Morning analytics: two-stage refresh — Dec 30, 2026

Base ff0461f56713af7a99f846a3fb6ae85f14c1ba41. User wants updated portal on waking but Mac Synergy sign-in remains at 08:00 CT. Do not move the installed LaunchAgent or bypass interactive authentication. Keep current public dates/contracts and exact model methodology.

## Dependency audit (pinned live entrypoints)
- ESPN factual, shot/onoff/position recovery, Stock Watch: already independent of current morning Synergy export. 
- Current Impact RC2 selects latest Synergy commit at or before ESPN factual date (existing prior-export convention); can run overnight if that prior export is available. Roster 2028 reads factual + Impact; Roster Value may use matched lagged Profile/Fit as allowed by current guard; no change to dates or calculations.
- Skill Grades pin 8aacd12652c21434b9a75ba87bea5bcd306f5ae8: daily_defense.py four ESPN-only columns (rim, disruption, offensive/defensive rebound), plus opportunity_events.py ESPN-only event counts. Final opportunity preview includes disruption with mixed counts and 16 other columns in bayes_inputs/replay_extract/replay_score; do not publish partially refreshed or mismatched 20-grade files. Possession final includes matched Synergy context; Profiles, Fit, final Roster Value follow.
- No raw exports, coefficients or provisional intermediate player-level data in public repo artifacts. Exact split precompute+reuse still pending; private ephemeral storage or a single bounded runner must be evaluated, with exact output comparison and pin/hash invalidation. Do not claim speedup until measured.

## Implemented candidate
- Existing main factual schedules unchanged (2:17,5:17 etc CT). Current Impact 3:27/6:27/17:27 CT and explicit Impact→Roster→Value dispatch. Roster backstops 4:50/7:50/17:50 CT. Existing input guard stays authoritative.
- Lightweight metadata-only Synergy readiness monitor every 15 minutes 07:11–10:56 CT: checks verified factual coverage, recovery cutoff, existing grade date, recognized export subject; dispatch only when matched and no active grade/possession run. No Mac changes, no direct webhook; next poll after export rather than fixed hourly delay. Existing 09:43 and 15:43 CT grade backstops, all publication and model gates retained. Remove wasted pre-export grade runs. Explicit handoffs to possession, profiles, fit, value unchanged.
- Eight readiness unit cases; hosted PR checks and live next-day schedule pending. No production writes or Netlify deployment. Exact next task: validate the candidate and approve rollout; then design and exact-replay ESPN-only overnight cache without exposing intermediate outputs.
