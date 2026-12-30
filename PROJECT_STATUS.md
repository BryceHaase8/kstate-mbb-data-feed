# Collective Portal Site — current development checkpoint
[PBP Recovery V2 rollout](scripts/PBP_RECOVERY.md) · Dec 30 · Live Dec 29 recovered data, grades and possession verified; explicit Profiles/Fit handoff repair; verify remaining analytical feed publication.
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
