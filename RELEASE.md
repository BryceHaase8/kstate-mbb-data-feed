> Update — [The separate NCAA estimate](TOURNAMENT.md) is now in staging. The WAB threshold remains a schedule measure.

# Roster projection staging review · December 14, 2026

Use Build.html with the original Portal_V8_ARCHETYPES_TRAITS_TEST.zip. Browser and Python installers produced matching contents for all 440 files. Keep the generated site private.

## Decision for staff

Use the rank, offense, defense, expected wins and wins above bubble estimates to compare plans on the same 2026–27 Kansas State schedule. This is a hypothetical full season. WAB measures wins above the expected total for the current No. 51 team on that schedule. The percentage counts simulations reaching zero or better. Do not describe it as a tournament probability.

## Historical field experiment

Run bids.py on the private outputs described in DEFENSE.md and TEAM_VALIDATION.md. Logistic regression uses projected offense minus the revised projected defense. Each fit begins with 2023 and ends before the test year. The comparison fits the same model with prior team efficiency margin. Outcomes include all actual bids in the matched sample. Lower Brier scores indicate better probability predictions.

| Season | Teams | Actual bids | Estimated bids | Prior team Brier | Roster Brier |
|---|---:|---:|---:|---:|---:|
| 2024 | 298 | 64 | 62.7 | .1192 | .1142 |
| 2025 | 299 | 64 | 66.7 | .1203 | .1095 |
| 2026 | 269 | 61 | 64.1 | .1224 | .1119 |

For 2026 the 56 teams estimated between 20% and 50% averaged 32% predicted and 25% actual. The earlier WAB simulation summed to just 40 expected bids when misused as a bid predictor. These samples exclude teams with limited returning data. Historical roster membership uses December participants. Underlying player projections have already been studied on these years. Only the logistic fits are forward by season. This is exploratory and does not model automatic qualifiers, current field rules or Big 12 selection separately.

## Staging checks

Chromium used local responses with downloaded feeds. The manifest matched the published copy, covering December 13. Freshly fetched grades covered December 12 and roles December 13. Each listed 5,595 records. Both scheduled workflow histories were empty at review. Confirm a subsequent successful publication reaches an open plan before production.

The 200-minute auto-fill produced rank 128 and 12.25 expected wins. Adding a transfer and reallocating minutes yielded rank 112 and 12.90 wins. This includes all minutes changes. Price edits and reversing player order left projections unchanged. Tested five players at 40, ten transfers, negative minutes, duplicates, zero minutes and the 40/41 unverified boundary. The phone check covers lineup box widths at 390 pixels. stress.py and restore.py are snippets for the private Playwright harness.

The December 5 ratings correctly favored 208 of 277 subsequent games through December 13. Brier was .160 versus .211 for venue alone. validate.cjs also passed failed refresh, recovery and older data rejection. This short replay does not establish full-season win range coverage.

A simulated shared plan opened as a local copy and retained the same projections after a full reload. The production shared Sheet was untouched. Verify real shared storage on private staging.
