# Portal V8 connected grade feed
2026-12-14 • research-skill-grades-20261212 at dc808a9 • grade-widget at a2a4adc • skill-grades-feed at 5a244c2 • grade-refresh-workflow at 8830e4c

The owner authorized public numeric grades for website access. This supersedes the private-only fixture instructions for grade delivery. Keep other data, proprietary reports, credentials, original website and staff records out of the public deliverables.

## Website patch
Replace the V8 root skill-grades.js with the file inside the [single-file patch](https://codeload.github.com/BryceHaase8/kstate-mbb-data-feed/zip/refs/heads/grade-widget). Preserve the rest of the site. Invalidate any previous cached script after staging. This adapter includes a Dec 12 backup and reads the [grade-only JSON](https://raw.githubusercontent.com/BryceHaase8/kstate-mbb-data-feed/refs/heads/skill-grades-feed/grades.json) without credentials. No new Netlify function or local fixture server needed. The old private demo tests and old staging hash manifest describe the previous version.

Checks on opening the panel and every 15 minutes while visible. Failed requests retry after one minute while open. Same-day smaller, older and malformed responses cannot replace the active backup. Grades display the source date. ESPN athlete:team keys only. No DII or name fallback.

## Coverage and verification
Verified 5,595 roster keys and 111,900 integers, using portal roster 6a37b6f, ESPN 18f2a5a and Synergy e006e23. Eight players absent in the previous model roster were added before scoring. Their inclusion also changes event reconciliation and team context. 1,010 previously covered players had some change, mostly lineup-based defense. Treat the December 12 update as a roster correction. Archive selection, coverage, missing advanced input, rollback, exact contract, timed polling, failed and malformed response checks passed. HTTP 200 with cross-origin reads and byte equality verified. Chromium tested a real V8 drawer with the portal roster snapshot and live JSON, then with grade fetch blocked. Repeated with the downloaded one-file patch over the unmodified original ZIP for one of the eight additions. Staff endpoints were disabled during tests. No hosted website deployment.

## Scheduled refresh
[PR 35](https://github.com/BryceHaase8/kstate-mbb-data-feed/pull/35) targets main and adds only a separate workflow. Pending approval. No schedule on a feature branch. Targets 15:43 and 21:43 UTC. It derives the Synergy cutoff from the preceding Chicago calendar day for a pregame export, requires matching box dates and evidence of same-day shots and lineup archives, validates all player keys and advances only to a later date. This checks archive presence, not complete game-level coverage or an independently certified Synergy cutoff. Missing or delayed inputs can leave the feed dated to the previous successful batch. Existing website and ESPN/NIL jobs unchanged.

YAML and shell syntax checked. Computation stages ran locally with baseline caches. Full clean hosted run and scheduler remain unverified. No guarantee of fresh daily publication until enabled and observed.

Next task — after owner approval, activate PR 35 and check the first newly matched hosted publication against the roster and live drawer.
