# Collective Portal Site — current development checkpoint
[Roster Decisions 1.4 prompt-only handoff](https://raw.githubusercontent.com/BryceHaase8/kstate-mbb-data-feed/f9ee4a8009563cf36697490ecbcacbf10bef5068/handoff/roster-decisions-1.4.json) · roster-decisions-v14 33e1633 · [Hosted solver and Chrome tests passed](https://github.com/BryceHaase8/kstate-mbb-data-feed/actions/runs/52166352583). Expanded salary, four plans, all eligible retention, 1–5 scarcity, marginal and risk. Experimental planning estimates. Final site unavailable. Verify V1.1 host callback and saved scenarios in staging.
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
