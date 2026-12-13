# 04 Midrange & Touch • 2026-12-13
Research branch research-skill-grades-20261212, implementation ef844f6, base aafa6fd. Experimental. Pinned ESPN f83b6961d06270bcdd20068c131fa5a612df60ce including raw game blobs, Synergy e4d71d726cb5a88cef166ea96064e8c9bde6547c. From here with sibling synergy-data-feed clone named syn:

```sh
for f in midrange_v01_test rim_v02_test rim_pressure_v01_test finishing_v01_test pbp_extract synergy_extract; do node "$f.cjs" --self-test || exit 1; done
node midrange_v01.cjs ../.. ../../../syn
node rim_v02.cjs ../.. ../../../syn
```

19 new and 53 regression assertions passed. Repeated scoring matched. Rim v0.2 national aggregate byte-identical after sharing the event reader. CLI aggregate only. For future refreshes use score(people,fitted) with a privately retained fit(people) artifact and updated inputs. Pinned adapter only, no automated publication.

## Measurement
Estimate separate conversion probabilities on verified Short Paint and Midrange twos. Each combines its own counts, a fractional contribution from the other zone centered to the target zone baseline, and an FT-informed prior. Current dated game-log FT plus 2023–26 DI history, excluding current season totals to prevent duplication. 145 unmatched player-game rows omitted from FT. Tune prior strength, FT stabilization and slope, and cross-zone borrowing by shot Brier on Nov 13–21 using inputs through Nov 12 on athlete shards 0–95. Partial borrowing and FT selected. Apply a common attempt mix and zone means from training through Nov 21. Shooting-style knots from 805 training profiles with ≥10 direct attempts. National percentile separate. Snapshot-specific, no competition adjustment.

128 shot shards, 128 log shards. Short Paint 12,034/28,217 (3,893 profiles), Midrange 10,344/28,019 (3,605), both 3,270. Matched ESPN descriptions identify 5,648 pull-ups and 5,137 floating shots. 68 ambiguous events retain verified zones. Positive Synergy floater frequency and PPC available on 2,302 profiles. Both sources describe context only. No PPC as FG%, inferred attempt counts or overlapping additions.

5,587 grades, 4,228 direct, 741 FT only, 618 population only. 841 lack any verified shot record. 2,058 have ≥10 direct attempts. Min/p10/p25/p50/p75/p90/max 18/29/38/51/58/71/100. 160 grade ≥90, five with <10 attempts, none FT only. Display evidence flags and component splits.

## Validation
Shards 96–127, through Nov 21 forecasts scored on later shots at actual zone. 930 players, 6,753 shots. Brier raw zone rates with pooled fallback .294952, zone means .238924, no FT .238671, fully shared .238725, independent zones .238561, selected .238575. Player-clustered approximate 95% difference vs zone means [−.000817,+.000119]. No clear incremental gain. No early attempts subgroup 118 players, 313 later shots, .241299 vs .241308 pooled. Freeze this as a used test.

Early grades 0–39, 40–59, 60–79, 80–100 produced later conversion 696/1767, 910/2326, 647/1694, 438/966. Only the highest band separated descriptively. Common-mix grade ordering below 80 is weak. Do not rely on fine differences. Partial season, repeated teams, changing roles and missing contest context limit interpretation.

Next task — validate grade separation and zone borrowing against fresh dated games before research approval.
