# Stock Watch V6.0 | Release candidate
Dec 20, 2026 · stock-valuation-pilot · base aa72159 · stage source 5bc1f4b. Offline only. No live history edits.

Fixed December training through Dec 16, 2025, with five athlete-exclusion folds. Standardized ridge replaces tree splits. Minutes shrink block, steal, offensive rebound and made three rates toward training rates with 180 prior minutes. No direct games-played price feature. A smooth bounded adjustment combines team and matchup context. Training-fold low and high price ratios correct log-price bias with continuous interpolation and a soft upper tail tied to historical V4 support. Existing historical blend, breakout weights and absolute price bounds remain. No daily cap or national redistribution. Protect provisional and special prices.

## Development results
Spearman correlation against upcoming Game Score per team game, including absences. Reused development dates, no confirmed deal validation.

|Window|Players|V5.5|V5.8 blend with same protections|V6 market|V6 season|
|---|---:|---:|---:|---:|---:|
|Dec 8–12|4539|.4128|.4321|.4487|.5490|
|Dec 14–18|3697|.4213|.4411|.4623|.5332|

Dec 16–20 replay, common eligible cohort of 3,103 updates. Median absolute change fell from $14,225 to $10,857 and p95 from $188,612 to $110,866. Changes of $250k or more fell from 73 to 18 and $500k or more from six to one. All 12,709 eligible holds stayed flat. Freezing context reversed 597 directions and left nine of 18 above $250k. Full replay panel finished 6.49% below archived raw prices. The flagged scoring example gained $187,578, including $131,505 with context fixed.

## Release rehearsal
Use the publisher scripts on PYTHONPATH, single-threaded BLAS, Python assertions enabled. Run python nil_v60_eval.py PAST STOCK OUTCOME_LOGS DEC07 DEC13 DEC16 DEC17 DEC18 DEC19 DEC20. Run python nil_v60_stage.py PAST STOCK RAW_SNAPSHOT PREVIOUS_BUNDLE PREVIOUS_LOGS NEW_PRIVATE_OUTPUT. RAW_SNAPSHOT has nil.json with matching public game logs, factual file and source manifest. Use a new immutable date. First transition uses prior V5.5 logs and prices. Reprice on a new appearance. Keep private_state.json outside public artifacts, bound to the prior feed. On failure retain the last valid bundle.

First staging attempt rejected mixed timestamps. Re-exported matched inputs and verified the factual hash. Archived V5.5 to V6 transition passed validate_publish, core publish_guard and append-only history checks. 12,745 prices, 4,729 active, 35 fourfold changes. First-day total down 0.79% versus prior bundle. Clean export and repeat produced identical price files. Five rebuilt panels matched cached results. 18 tests passed via python -m unittest test_nil_v60 test_nil_v59 test_nil_v58 test_nil_stage test_nil_holdout. Independent comparison, full production workflow with optional registers, and post-December use unverified. No changes to V5.5 activation or holdout.

**Next step** — Integrate the candidate into a disabled daily workflow and rehearse two consecutive releases with private state restoration, all production registers and rollback before activation.
