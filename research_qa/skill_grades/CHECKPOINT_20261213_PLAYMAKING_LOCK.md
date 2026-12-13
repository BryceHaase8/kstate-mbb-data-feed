# 08 Playmaking v0.1 • provisional development lock
2026-12-13 • research-skill-grades-20261212 • review 13b5682. Retain [a9ab813 scoring and pins](CHECKPOINT_20261213_PLAYMAKING.md). Added recheck flag for grades ≥90 below 100 current minutes. No changes to scoring or production.

Run node playmaking_review_test.cjs ../.. ../../../syn and node playmaking_test.cjs ../.. ../../../syn here. Both passed. 5,587 graded. Reviewed statistical profiles only. Private examples selected at median and highest grades, ties by minutes.

Use complete report families, mean pass-to-shot intensity per 40 across destinations within a family, and top decile among positive values. Roles can overlap. Position filters apply only to review. CLI columns are size, median, 90+, higher and lower than without Synergy, and 90+ crossing below 90 after removing one recent assist.

|100+ minutes|N|Median|90+|
|---|---:|---:|---:|
|All|3143|55|203|
|High ball-screen passing|241|89|111|
|High drive passing within lower half of observed ball-screen passing|108|57|0|
|High post passing among forwards and centers|95|59|5|

Secondary and post passers warrant later review. Removing the passing term while holding destination effects fixed changed 880 grades by at most two points. Dec 11 RMSE on 84 held players at 0/1/2/4 times passing weight was 2.61769/2.61703/2.61645/2.61553. Small reused diagnostic. Do not tune on it. Full potential assists and missed-shot attribution unavailable.

23 high sparse grades, 13 with history. Nine cross below 90 when one recent assist is removed, holding passing intensities fixed and reducing linked counts where possible. Synthetic sensitivity only. Tested additional prior minutes fading to zero at 100 minutes. Selected on Nov 21 to Dec 7 outside held athletes. Held minutes-weighted baseline RMSE unchanged at 1.7831 for 356 without history and worse from 1.5423 to 1.5567 for 283 returners. Reject additional shrinkage. Independent and cross-grade validation deferred until all 20 are built.

Next task — develop 09 Shot Selection.
