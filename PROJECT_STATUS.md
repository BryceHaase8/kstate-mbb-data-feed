# Collective Portal Site — current development checkpoint
[Roster value V1](scripts/roster_strategy/README.md) · Dec 27 · roster-value-v1 · daily economics and browser module.
[Stock Watch reconstructed V6](scripts/nil_model/REPLAY.md) · Dec 29 · merged and automatic bot-dispatched build/publish verified.
[Roster 2028](scripts/roster_rc/README.md) · Dec 25 · roster-impact-publish · numeric candidate.
[Stock Watch V6.0](scripts/nil_model/V60.md) • Dec 21 current quotes on V6 after validation. Recorded history stays V5.5 until the next UTC snapshot.
Updated 2026-12-12. Start with [AGENTS.md](AGENTS.md).

## Repository and safety
- Repository: BryceHaase8/kstate-mbb-data-feed. Production data branch: main.
- Observed main on 2026-12-12: f83b6961d06270bcdd20068c131fa5a612df60ce (daily validated basketball facts and NIL estimates). This is an observation, not a fixed production version; refreshes continue.
- Existing site includes DI/DII, NIL, Impact, Stock Watch, Synergy, team/player/game views and roster tools. Exact deployed frontend version not independently verified in this documentation pass.
- Preserve all staff Google Sheets edits and existing refresh jobs. No production merge or Netlify deployment without approval.

## Active milestone: Skill Grades pipeline — December 29
- Repair branch: fix/skill-refresh-holiday-gate-20261229; base: 4c24858ad3a647a01e5a5498f59d5dfd2762b31b.
- Production Skill Grades, Possession Battle, Profiles and System Fit last published through Dec 22; Dec 27 attempt rejected missing advanced game coverage. Dec 28 facts and Dec 29 Synergy export available; retry 52415695918 requested.
- Candidate adds a conservative no-game hold only if the canonical DI roster, verified ESPN coverage ledger and live final scores establish zero DI-vs-DI finals on the Synergy cutoff. No date advance or publication on hold. Uncertain evidence falls through to existing pinned model and advanced checks.
- Possession dispatch is explicit after successful grade publication; downstream Profiles/System Fit contracts and formulas unchanged. PR runs holiday-gate unit tests without publishing. Hosted tests and actual end-to-end publication remain to be verified.
- Stock Watch automation and roster-value compatibility repairs preserved. No staff changes or Netlify deployment.
- Exact next task: verify retry and PR tests, approve merge, then verify all four feeds publish the same eligible cutoff and repeat on the next new-game day. Do not weaken missing-data checks.
