# Stock Watch V5.9 movement audit
Dec 20, 2026 · stock-valuation-pilot · base e663393 · offline, no release.

Replayed 3,589 post-appearance updates across Dec 16–20. Compared with the last priced appearance, including intervening holds. Repriced all 32 combinations of old and new feature groups with fixed Dec 16 prior-season training and athlete exclusions. Averaged marginal changes across all group orders (Shapley). Groups cover production, opportunity including games played, team strength, schedule and individual matchup features, and blending weight plus anchor. Separated 15 prior upstream price differences after the initial endpoint check flagged them. All current prices and all decompositions reconciled.

Of 75 changes at least $250k, the largest absolute contribution was opportunity for 22, production for 19, opponent context for 19, team strength for 13 and blend for 2. Freezing both context groups reversed 859 directions overall, nine among the 75. Only 30 of 75 still reached $250k. Context led four of six moves above $500k. Only one of six remained above that threshold with context fixed.

Isolated feature reversals in the previously flagged scoring example showed roughly $85k sensitivity to a small change in blocks per game and $79k to one additional game played. These individual effects overlap. Synthetic combinations diagnose model sensitivity, not causal effects or actual offers.

Tested pairs and explain in stages using five trusted local fixed592026-12-DD panel pickles, matching logs, past and sw archives (python nil_attribution.py ARCHIVE_ROOT). All 15 existing tests passed. No verified transaction validation. Keep this version offline.

**Next step** — Replay a model that uses game counts for reliability only, shrinks sparse rates and smooths context inputs, retaining uncapped moves.
