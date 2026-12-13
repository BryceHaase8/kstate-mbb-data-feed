# Shooting and Threat v0.5 • 2026-12-13
Research branch research-skill-grades-20261212, implementation c5355ad, base 88b320c. Finalized for full-roster research use only. [Integrated v0.4 and input revisions](CHECKPOINT_20261212_SHOOTING_V04.md) remain the comparator.

Following the [20-skill research](RESEARCH_METHODS.md), separate accuracy, workload and confidence. PFF and shot-quality work motivate difficulty adjustment, BBall Index role distinctions, EvanMiya and DARKO skill-specific updating. Phase 1 consecutive-season attempt share persistence was .897 vs .194 for accuracy in differently selected cohorts. These are descriptive findings only.

Use existing ESPN career/FT posterior and historical anchors, v0.4 Synergy/PBP corrections and projected 3PA/40 × standardized shooting probability. Retire minimum samples as display gates. Keep them as very-low-confidence flags, with ability and volume reported separately. Show both labels alongside Threat. Current minutes with zero attempts reduce projected rate. Without minutes use history then fitted population rate. Without any threes use stabilized FT touch then fitted population accuracy. Population estimates are placeholders for missing individual evidence and should never be used alone for recruiting decisions. No independent versatility or gravity claim.

All 5,587 profiles have both grades. Added 2,181 Shooting and 1,414 Threat with zero changes to previously graded values. 883 played without taking a three, 382 had no current minutes (183 history, 199 population only). Of 850 without usable career attempts, 452 had FT evidence and 398 used population accuracy. Quantiles min/p10/p25/p50/p75/p90/max are 14/26/40/55/63/77/100 and 0/27/44/57/69/85/100. Larger low-confidence group changes distributions.

Reused 2026 ESPN pairs with zero prior attempts and ≥100 minutes in both seasons. Of 126 players, 52 attempted a three. Accuracy MAE 24.81 pp vs pooled 27.42 pp for those 52. Makes/40 MAE 0.050 vs pooled 1.497 across 126 including 74 non-shooters. Small selected sample, noisy percentages and many zeros. No validation of true newcomers or historical shot context. Release still requires report semantics, independent time-forward validation and private anchor freeze.

Run from research_qa/skill_grades with sibling synergy-data-feed checkout named syn and both pinned Git histories available. All 73 synthetic assertions passed plus full national coverage, uniqueness, range, formula and parity checks. CLI prints aggregates only. Use run(rows,roster,pbp,syn).players in authorized private analysis.

```sh
for f in shooting_grades_v02 shooting_grades_v03 shooting_grades_v04 national_run; do node "$f.cjs" --self-test || exit 1; done
node shooting_v05_test.cjs ../..
node shooting_grades_v05.cjs ../.. ../../../syn
```

Next task — 03 Finishing after user go-ahead.
