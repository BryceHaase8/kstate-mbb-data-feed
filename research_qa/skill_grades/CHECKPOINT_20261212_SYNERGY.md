# Skill Grades checkpoint — December 12, 2026

Research-only, DI-only. Initial Synergy report QA across all 56 configured paths, pinned to synergy-data-feed e4d71d726cb5a88cef166ea96064e8c9bde6547c and DI roster f83b6961d06270bcdd20068c131fa5a612df60ce. No player grades, production data, workflows, or website changes. Six synthetic tests passed in connector execution; standalone Node CLI not tested from independent checkout.

## Preliminary results

{
  "summary": [
    {
      "group": "SHOOTING",
      "reports": 9,
      "errors": 0,
      "rows": 41132,
      "matched": 34204,
      "unmatched": 6903,
      "ambiguous": 25,
      "duplicates": 14,
      "badArithmetic": 0,
      "positive": 37014,
      "missingDenom": 4118,
      "invalidDenom": 0,
      "matchedPositive": 30783,
      "usable": 30769
    },
    {
      "group": "PLAYTYPE",
      "reports": 10,
      "errors": 0,
      "rows": 32879,
      "matched": 27363,
      "unmatched": 5501,
      "ambiguous": 15,
      "duplicates": 0,
      "badArithmetic": 0,
      "positive": 32879,
      "missingDenom": 0,
      "invalidDenom": 0,
      "matchedPositive": 27363,
      "usable": 27363
    },
    {
      "group": "HANDLER",
      "reports": 12,
      "errors": 0,
      "rows": 33098,
      "matched": 27592,
      "unmatched": 5497,
      "ambiguous": 9,
      "duplicates": 0,
      "badArithmetic": 0,
      "positive": 33098,
      "missingDenom": 0,
      "invalidDenom": 0,
      "matchedPositive": 27592,
      "usable": 27592
    },
    {
      "group": "SCREENER_DRIVE",
      "reports": 9,
      "errors": 0,
      "rows": 31974,
      "matched": 26528,
      "unmatched": 5427,
      "ambiguous": 19,
      "duplicates": 4,
      "badArithmetic": 0,
      "positive": 31974,
      "missingDenom": 0,
      "invalidDenom": 0,
      "matchedPositive": 26528,
      "usable": 26524
    },
    {
      "group": "POST",
      "reports": 9,
      "errors": 0,
      "rows": 18315,
      "matched": 15177,
      "unmatched": 3131,
      "ambiguous": 7,
      "duplicates": 0,
      "badArithmetic": 0,
      "positive": 18315,
      "missingDenom": 0,
      "invalidDenom": 0,
      "matchedPositive": 15177,
      "usable": 15177
    },
    {
      "group": "DEFENSE",
      "reports": 7,
      "errors": 0,
      "rows": 32029,
      "matched": 26629,
      "unmatched": 5382,
      "ambiguous": 18,
      "duplicates": 8,
      "badArithmetic": 0,
      "positive": 32029,
      "missingDenom": 0,
      "invalidDenom": 0,
      "matchedPositive": 26629,
      "usable": 26621
    }
  ],
  "totals": {
    "reports": 56,
    "errors": 0,
    "rows": 189427,
    "matched": 157493,
    "unmatched": 31841,
    "ambiguous": 93,
    "duplicates": 26,
    "badArithmetic": 0,
    "positive": 185309,
    "missingDenom": 4118,
    "invalidDenom": 0,
    "matchedPositive": 154072,
    "usable": 154046
  }
}

Counts are report-row observations, NOT unique players, and the same events can appear in multiple reports. 'Matched' means normalized name + full team resolved to exactly one DI roster athlete/team key. This intentionally omits known aliases and jersey matching until the website identity mapping is available; unresolved records are not low skill. 'Usable' means recognized positive denominator, unique matched identity, no duplicate and no flag in the implemented checks; it does not establish validity of individual metrics. Missing denominators are not zero. No actual player-level metric database produced by this audit.

## Blocking integrity issue

Two reads of the same pinned Off the Dribble report returned different 2PT count values for the first data row (one inconsistent, another internally consistent). The aggregate connector audit returned zero arithmetic flags, so these results cannot be certified as byte-for-byte reproducible. Treat all counts as provisional and do not train or publish on them. Re-run from a clean local checkout of both pinned commits, validate Git blob hashes, compare aggregates, and add a regression fixture for split-count arithmetic. Do not assume any source correction occurred. Current scraper run freshness not independently verified; the pinned Synergy snapshot is the December 11 revision, not proof of today's refresh.

## Next actions
1. Independent checkout CLI smoke test and reproduce all 56 audits; reconcile source differences, denominator semantics and alias/jersey identity mapping from website rules. Validate contest bin overlap and cross-report totals separately.
2. Build field-level count-backed Synergy extraction keyed by ESPN athlete ID + season + team, retaining provenance and quarantining duplicates/unknowns. Never commit raw or player-level data to public research branch.
3. Audit verified shot and lineup PBP shards, then join with ESPN extraction; preserve historical priors and coverage/missingness.
4. Only then develop 3PT Shooting and 3PT Threat and evaluate time-forward performance. All grades still experimental. No merge, PR, deployment, workflow changes or public-feed changes.

Local CLI: node research_qa/skill_grades/synergy_audit.cjs --self-test; node research_qa/skill_grades/synergy_audit.cjs /path/to/synergy-checkout data/roster_2027_advanced.json 2027 > /tmp/synergy-qa.json
