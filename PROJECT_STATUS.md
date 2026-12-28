# Collective Portal Site — current development checkpoint
2026-12-28 · **Latest round-one website candidate:** `Portal_V8_Roster_Strategy_1_7_Retention_Explorer.zip` (SHA-256 `204aadf0525a8f2ad2aa4af92e1b1d798bde8d4c9d32f31fd462f3d0c6461fa8`). Retention V1.7 integrated, real-host controlled Chromium fixture and targeted Node checks passed; full inherited runner timed out; 654 parent files unchanged. See [Website checkpoint](handoff/WEBSITE_CHECKPOINT.md). Next: Market Scarcity, Marginal Roster Value, Market Uncertainty, consolidated regression and TEST upload. No deployment; live verification pending.
2026-12-28 · roster-decisions-v17 from 3c90b82 · Retention Decision Explorer in handoff/retention-1.7.zip. Chromium fixture and inherited module checks passed. See current17/QA.md for limits. Next task is website integration with real callback parity on the V1.6 Offer Comparison baseline.
2026-12-28 · **Latest round-one website candidate:** `Portal_V8_Roster_Strategy_1_6_Offer_Comparison.zip` (SHA-256 `19a72ecb95f636d031b446f3f537b1aa7cfcb5dd9057f7069bcbfe34281c17ac`; 102 Node checks, all six strategy tabs and Recommendations Chromium regressions, 652 parent files unchanged). Offer Comparison upgraded without changes to Codex modules. [Website integration checkpoint](handoff/WEBSITE_CHECKPOINT.md). Next: Retention Strategy, then remaining three sections. No deployment until consolidated round-one TEST upload; live staff data and full historical browser suite remain unverified.
2026-12-28 · roster-decisions-v16 based on b66786d · handoff/negotiation-1.6.zip and current16/tournament.json. Node and Chromium module checks passed. Live callback parity unverified. Next task: integrate in Recommendations Workspace TEST and verify raw sidebar parity.
2026-12-28 · **Latest website TEST candidate:** `Portal_V8_Roster_Strategy_1_5_3_Recommendations_Workspace.zip` (100 Node checks, targeted recommendation browser regression, 640 parent files unchanged). Includes independent recruiting openings, editable offers, full-width comparisons and budget-safe stretch quotes on the protected Feed Resilience base. Read [Website integration checkpoint](handoff/WEBSITE_CHECKPOINT.md) before any further website work. Next: verify the four-opening workflow on TEST, then Salary Sensitivity review. No production deployment; model handoff unchanged.
2026-12-28 · roster-decisions-v15 / current15 · Based on 44e92cc. handoff/roster-decisions-1.5.3.zip. Board scan, six financial replays and four Node suites passed. Superseded for website work by the verified host integration checkpoint above; live staff-data verification pending.
[Prompt-only handoff](https://raw.githubusercontent.com/BryceHaase8/kstate-mbb-data-feed/e32f70aaeeb7a956e5de2038d58d6784f1ec2568/handoff/roster-decisions-1.3.json) · Dec 27 · roster-decisions-v13 e32f70a · Five UTF-8 files matched release, six shared dependencies matched V1.1. Host access untested. Next task: agree on UI before wiring.
[Roster Decisions 1.3](https://codeload.github.com/BryceHaase8/kstate-mbb-data-feed/zip/f223fcd4c77fab0d6b99f62690479929d13e89b7) · Dec 27 · roster-decisions-v13 f149172 · [hosted Chrome and solver tests passed](https://github.com/BryceHaase8/kstate-mbb-data-feed/actions/runs/52158925902) after correcting fixture encoding. Staging only. Next task: verify Final adapter projection and save-copy parity on the staff site.
[Optimizer kit 1.1](optimizer-kit/START-HERE.md) · Dec 27 · roster-optimizer-kit · optional lineup goals tested in Chromium on archived board. Candidate unavailable. Next task: verify candidate adapter and projection parity.
[Roster value V1](scripts/roster_strategy/README.md) · Dec 27 · roster-value-v1 · daily economics and browser module.
[Stock Watch reconstructed V6](scripts/nil_model/REPLAY.md) · Dec 25 · nil-replay-fix · separate daily consumer feed.
[Roster 2028](scripts/roster_rc/README.md) · Dec 25 · roster-impact-publish · numeric candidate.
[Stock Watch V6.0](scripts/nil_model/V60.md) • Dec 21 current quotes on V6 after validation. Recorded history stays V5.5 until the next UTC snapshot.
Updated 2026-12-12. Start with [AGENTS.md](AGENTS.md).

## Repository and safety
- Repository: BryceHaase8/kstate-mbb-data-feed. Production data branch: main.
- Observed main on 2026-12-12: f83b6961d06270bcdd20068c131fa5a612df60ce (daily validated basketball facts and NIL estimates). This is an observation, not a fixed production version; refreshes continue.
- Existing site includes DI/DII, NIL, Impact, Stock Watch, Synergy, team/player/game views and roster tools. Exact deployed frontend version not independently verified in this documentation pass.
- Preserve all staff Google Sheets edits and existing refresh jobs. No production merge or Netlify deployment without approval.

## Active milestone: Skill Grades
- Branch: research-skill-grades-20261212; observed checkpoint commit 00998f938babce65bc3093a571a741ea5e807530.
- Latest verified research checkpoint: [first national grades](https://github.com/BryceHaase8/kstate-mbb-data-feed/blob/research-skill-grades-20261212/research_qa/skill_grades/CHECKPOINT_20261212_FIRST_GRADES.md).
- First experimental 3PT Shooting and 3PT Threat grades executed nationally; no site integration or scheduled publishing yet. See [SKILL_GRADES.md](SKILL_GRADES.md).
- No other infrastructure gate is required before reviewing these first grades.

## Exact next task
Produce a compact, usable DI leaderboard/review of the two current experimental grades from the existing entrypoint: K-State players, national leaders, high-volume low-accuracy cases and low-evidence/newcomer cases. Validate the run in a standalone Node checkout if available, report grade coverage and upper-tail ties, and recommend only targeted adjustments before integrating these two grades into a test website. Keep player-level outputs in an authorized private workspace; do not commit them publicly.

After this task: update the research checkpoint and this status pointer, then proceed to the first working website view and automatic refresh integration in separate milestones. Do not reopen foundational research unless a concrete failure requires it.
