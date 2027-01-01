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

[PBP Recovery V3 integration](research_qa/pbp_v3/CHECKPOINT.md) · Jan 1 · Research candidate verified (89 tests), corrected prior has zero minute overages. Isolated daily adapter integration branch, explicit shadow-only activation, exact frozen replay pending. No main merge or live publication.
