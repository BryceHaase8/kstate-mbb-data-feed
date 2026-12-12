# Checkpoint 7 — national grade review
2026-12-12 | research-skill-grades-20261212 | follows 00998f938babce65bc3093a571a741ea5e807530.

## Delivered
Re-ran unchanged v0.1 model on the exact source pin f83b6961d06270bcdd20068c131fa5a612df60ce using data/current_player_season_stats.csv (25,553 records) and data/roster_2027_advanced.json. New reusable private review CLI: review_grades_v01.cjs. From repository root:
`node research_qa/skill_grades/review_grades_v01.cjs data/current_player_season_stats.csv data/roster_2027_advanced.json > /private/authorized/path/grade_review.json`
Run on the pinned inputs to reproduce this checkpoint; use an authorized private output directory, not the repository. CLI includes K-State, national leaders (raw estimates break rounded-grade ties), high-volume/low-current-accuracy, no-prior-minute/newcomer, history-only and missing Shooting examples. Player-level results reviewed privately in chat, not committed. No model coefficients or anchors published.

## Validation and aggregate findings
Exact national repeat in connected JS isolate: 25,457 retained; 96 outside DI roster team set; 0 invalid/ambiguous retained season groups. 5,587 roster keys, 3,406 Shooting (61.0%), 4,173 Threat (74.7%), 3,304 both. K-State 11 of 14 graded in both. All incumbent grade-run assertions passed; extract self-test 8 passed in isolate. Node v22.16.0 syntax check and 8 review self-test assertions passed on local review script; byte identity verified via Git blob 3ac541e0698c3b5c47b888e05e039d301a64407e. Full standalone Node checkout/national CLI not run: local environment cannot resolve GitHub. No new independent holdout; prior national MAEs repeated exactly.
- Shooting median 55, 25 at 100, 12 at 99, 96 at >=95. Threat median 56, 43 at 100, 17 at 99, 186 at >=95. Rounded max compression is real; keep underlying estimate as tie-breaker.
- 227 cases meet review screen (>=25 current 3PA, <30% current 3P, >=100 current minutes, >=6 current 3PA/40); several still have top Threat due to high volume or prior stabilized ability. Threat is predicted makes/40, not directly measured gravity; low current accuracy alone is not evidence of model failure.
- 2,258 no-effective-prior-minute roster entries, 806 Shooting and 1,224 Threat grades; 869 Threat grades have no Shooting grade (includes returning players). 183 history-only profiles. K-State examples show meaningful separation of volume vs accuracy, and some high Threat grades with low current evidence. Division exclusion follows existing DI roster membership, not a separate division-classification audit.
- No production/frontend/feed/staff data changes. No actual website or refresh regression run needed for this isolated review-only milestone.

## Next task — corrected scope
Refine the first two experimental grades with verified Synergy/PBP context where defensible, evidence credibility, competition context and upper-tail calibration; validate targeted changes against the existing baseline. Then build Finishing and Rim Pressure using the same framework. Continue developing the remaining 18 grades before website integration; do not begin frontend work now.
Preserve missingness, historical-only/evidence labels, separate grade and percentile, raw tie-breakers and existing validation; freeze parameters privately before publishing. The previous test-site-first recommendation was premature and is superseded. No production or frontend changes.

**Research preservation:** [Checkpoint 8](CHECKPOINT_20261212_RESEARCH_RECOVERY.md) supersedes the next-task pointer and links original metric specifications. No additional grade modeling was performed in that preservation milestone.
