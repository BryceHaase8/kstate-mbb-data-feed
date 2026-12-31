# Collective Portal Site — current development checkpoint
[PBP Recovery V2 rollout](scripts/PBP_RECOVERY.md) · Dec 30 · All eight production feeds verified through Dec 29; automatic Profiles→Fit→Roster Value handoffs and subsequent recovered refresh verified. Browser verification and next new-game-day production refresh remain outstanding.
[Roster value V1](scripts/roster_strategy/README.md) · Dec 29 · synchronization repair candidate.
[Stock Watch reconstructed V6](scripts/nil_model/REPLAY.md) · Dec 29 · merged and automatic bot-dispatched build/publish verified.
[Roster 2028](scripts/roster_rc/README.md) · Dec 25 · roster-impact-publish · numeric candidate.
[Stock Watch V6.0](scripts/nil_model/V60.md) • Dec 21 current quotes on V6 after validation. Recorded history stays V5.5 until the next UTC snapshot.
Updated 2026-12-12. Start with [AGENTS.md](AGENTS.md).

## Repository and safety
- Repository: BryceHaase8/kstate-mbb-data-feed. Production data branch: main.
- Observed main on 2026-12-12: f83b6961d06270bcdd20068c131fa5a612df60ce (daily validated basketball facts and NIL estimates). This is an observation, not a fixed production version; refreshes continue.
- Existing site includes DI/DII, NIL, Impact, Stock Watch, Synergy, team/player/game views and roster tools. Exact deployed frontend version not independently verified in this documentation pass.
- Preserve all staff Google Sheets edits and existing refresh jobs. No production merge or Netlify deployment without approval.

## Active milestone: Roster Value synchronization — Dec 29
- Branch: fix/roster-value-input-sync-20261229; base: 1b64f0dc6268131df5830218de2b180ac06c9ff7.
- Stock Watch auto dispatch verified, Skill Grades holiday repair merged (nine tests passed); grades, possession, profiles and fit all published through Dec 28. New holiday and possession dispatch still require a production run.
- Roster Value through Dec 28, asOf Dec 29, but both analytical source dates Dec 22. Candidate adds explicit post-publish dispatch from System Fit and Stock Watch, defers known input mismatches, and protects five exact analytical input fingerprints plus four non-regressing dates. Existing numerical code, consumer contract, staff data and Netlify unchanged.
- Tests: eight guard cases added for PR and production runs. Hosted validation/publish not yet verified.
- Exact next task: verify PR checks, approve merge and confirm an automatic Roster Value refresh with profilesThrough and fitThrough Dec 28; verify future automatic chain on a new game day.

## Dec 30 — PBP Recovery V2 live completion
- Production factual/PBP head 21fcb4b701800639e75c1f5c5f5640e8b9ba9db0; recovery metadata through Dec 29; 222 sidecars, 2,276 shots games, 1,875 On/Off games, 2,035 position games; 4,511 position players. Strict caches retained; first live bootstrap has 3 fewer position profiles than incremental rehearsal (4,514), not a regression from prior production strict position feed. Initial recovered production run 52806807410; subsequent production rerun 52815153487 retained the same game counts and sidecars without failure. 
- Analytical feed verified at c01c3375643d61630efbbd022911c2e7637a41bf: grades, possession, profiles, fit all through Dec 29 with identical 5,595 player-team keys. Roster Value 4,722 players, through Dec 29, asOf Dec 30, profilesThrough and fitThrough both Dec 29; stock, impact, roster through Dec 29. Verified grade run 52807901034, possession 52809542304, Profiles 52815153475, Fit 52815802850, roster value 52815988525 and 52816702103 (idempotent). Profile→Fit→Value dispatch verified. Possession→Profiles explicit dispatch added in b3766414c07397fc8f582e4430f0568f19685e4b; first Profiles run was triggered by main path change, so that particular newly added automatic handoff has not yet been exercised. 
- No Netlify upload or staff data changes. Browser rendering not independently verified; newest site ZIP bytes unavailable. Next task: spot-check live website advanced tabs and verify first future new-game-day production automatic chain, especially Possession→Profiles. No new modeling work or production changes necessary absent an identified defect.

## Dec 30 — earlier morning analytical schedule
- User requested earlier Skill Grades and downstream refresh so portal is current upon waking. Skill Grades schedule changed from 09:43/15:43 winter CT (UTC cron) to 04:43, 05:43, 06:43, 07:43, 08:43, 09:43 and 15:43 America/Chicago, preserving morning and afternoon backstops. Possession, Profiles, Fit, Value explicit dispatch chain unchanged; no model or schema changes. Scheduled starts are best-effort. Existing validated no-new-batch, holiday, matched-date and rollback safeguards retained. 
- Synergy is an installed local macOS LaunchAgent (com.synergy-data-feed.daily-refresh), not a GitHub-hosted schedule. Installer default was 08:00; latest export Dec 30 was 06:12 CT; several recent exports near 08:07 CT. GitHub cannot modify installed Mac schedule. Recommend reschedule the existing local installer to 04:00, with Mac awake/logged in and valid Synergy authentication. First 04:43 attempt can consume new export only after it exists. Target all downstream updates by roughly 05:00–05:20 if input and runner timing permit; not a guaranteed deadline. No Netlify changes. Next verification: early scheduled run and full automatic new-game-day chain, browser spot check. 

[Morning analytical pipeline](scripts/MORNING_ANALYTICS.md) · Dec 30 · PR 59 merged; all 5 PR checks passed; live Impact→Roster→Value verified, including guarded retry; first next-day Synergy readiness dispatch pending; ESPN-only defensive precompute exact-replay is next.

[PBP Recovery V3 research](research_qa/pbp_v3/CHECKPOINT.md) · Dec 31 · Phase 1 and 2 passed; isolated base-defense sensitivity replay submitted. See research checkpoint for exact results and limitations.

## Dec 31 — V3 phase 1 result (research only)
- Run 53045100918 succeeded at 6315c07cdd84a358682023a490de65a25f0818b6 (14 existing + 9 new tests). Exact Dec 30 production baseline ba5280e01eca592cf8254526bc0b62ad9febe511: 2,336 source games, 2,319 shot, 1,914 full On/Off, 2,077 position, 225 sidecars. No production writes.
- Full On/Off excluded 422 games: 163 have V2 position evidence with event ambiguity; 259 lack position qualification. Of the latter, 242/215/202 have candidate starter-anchored first-half prefixes of at least 5/10/15 minutes; 4,341.25 game-clock minutes, 12,736 shots, 3,373 FTs, 5,146 DREB, 2,331 OREB, 2,852 TOV. These are diagnostic candidates, not verified lineup evidence. Prefix conflicts: 158 period boundary, 48 substitution, 43 event lineup, 6 box minutes, 3 unbalanced batch, 1 starters. Missing substitutions can precede detected conflict.
- V2 ambiguity: 147 FT, 12 shot, 14 DREB, 7 OREB, 7 TOV, 35 PF, 2 BLK, 1 STL. Metric-specific whole-game holds: possession 136, rim 12, disruption 19, OREB/DREB 29 each (overlapping). Prioritize exact event-level attribution in already clock-qualified games before partial-prefix methods.
- Explicit dead-ball rebounds 15,911 in 2,327 games; none classified as OREB/DREB by portal, none numeric actor. Supported opponent next-offense sequences after missed FGA 1,121 and missed final FT 184; among excluded On/Off games 216 and 32. The pregame possession-parser correction does not transfer directly; no live-rebound misclassification established. Need separate scoring/denominator validation if changing anything.
- Seventeen shot exclusions: 8 unknown identity, 4 extra attempts, 4 missing/mismatched makes, 1 missing-miss-only (117 mapped attempts, 1 missing). Do not elevate partial or unresolved observations to verified full-game status. No change to current shot, on/off, position, grade, model or schedule outputs.
- Exact next task: implement shadow phase 2 for the 163 already clock-qualified ambiguous games, explicitly enumerate feasible event lineups, retain only invariant identities and metric denominators, compare to exact V2 controls and audit selection bias; then assess partial-prefix independent anchors. Do not change public schemas or live workflows before validated replay and approval.
