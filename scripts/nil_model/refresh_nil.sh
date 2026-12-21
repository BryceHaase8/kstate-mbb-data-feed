#!/usr/bin/env bash
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
cd "$ROOT"
SHADOW=0
case "${1:-}" in
  "") ;;
  --shadow) SHADOW=1 ;;
  *) echo "Unknown refresh option: $1" >&2; exit 2 ;;
esac
if [ "$#" -gt 1 ]; then echo "Unexpected refresh arguments" >&2; exit 2; fi
: "${NIL_MODEL_KEY:?NIL_MODEL_KEY must be configured as a repository Actions secret}"
python "$HERE/test_safety.py"
python "$HERE/test_stock_watch_reliability.py"
python tests/test_stock_watch_d1_evidence.py
python "$HERE/test_opening_review.py"
python "$HERE/test_nov06_international_priors.py"
python "$HERE/decrypt_model.py"
trap 'rm -f "$HERE/nil_estimation_model_core_shadow.joblib"' EXIT
mkdir -p "$RUNNER_TEMP/nil_candidate"
# Team strength comes from the existing Torvik scraper BRANCH IN THIS SAME REPO.
curl --fail --retry 4 --retry-delay 3 -L --max-time 90  -o "$RUNNER_TEMP/nil_candidate/team_2027.json"  'https://raw.githubusercontent.com/BryceHaase8/kstate-mbb-data-feed/torvik-daily-json-research-2026/research_qa/torvik_team_strength_2027_validated.json'
python "$HERE/nil_season_engine.py"  --factual public/portal_factual_data.json  --archived-teams "$HERE/source_data/torvik_team_context.json"  --current-teams "$RUNNER_TEMP/nil_candidate/team_2027.json"  --as-of "$(date -u +%F)"  --output "$RUNNER_TEMP/nil_candidate/nil_estimation_model_2027.json"  --preseason-anchor public/stock_watch/preseason_2027.json --late-entrants public/stock_watch/late_entrant_baselines_2027.json --opening-corrections public/stock_watch/opening_price_corrections_2027.json  --previous-model public/nil_estimation_model_2027.json --stock-history-root public/stock_watch --d1-game-logs-dir public/portal_game_logs_2027 --min-coverage .50
# Validate the same calibrated candidate in shadow and production. The calibration
# runner writes only RUNNER_TEMP; the existing shadow exit prevents publication.
bash "$HERE/run_calibration.sh"
python "$HERE/verify_nov06_priors.py" --new "$RUNNER_TEMP/nil_candidate/nil_estimation_model_2027.json" --old public/nil_estimation_model_2027.json
python "$HERE/audit_nil_coverage_2027.py" --model "$RUNNER_TEMP/nil_candidate/nil_estimation_model_2027.json"
python "$HERE/validate_publish.py"  --new "$RUNNER_TEMP/nil_candidate/nil_estimation_model_2027.json"  --manifest "$RUNNER_TEMP/nil_candidate/nil_estimation_model_2027.json.manifest.json"  --previous public/nil_estimation_model_2027.json
python "$HERE/publish_guard.py"  --new "$RUNNER_TEMP/nil_candidate/nil_estimation_model_2027.json"  --old public/nil_estimation_model_2027.json  --source public/portal_factual_data.json --anchor public/stock_watch/preseason_2027.json --legacy public/stock_watch/preseason_2027_legacy_2026_10_24.json --history public/stock_watch/manifest_2027.json --rookies public/stock_watch/freshman_preseason_2027_candidate.json --v4 public/stock_watch/v4_preseason_2027_candidate.json --others public/stock_watch/roster_other_preseason_2027_candidate.json --approved public/stock_watch/international_pro_2027_market_priors.json --pre-rebase public/stock_watch/preseason_2027_pre_international_20261027.json --top100 public/stock_watch/international_top100_noncollege_2027_priors.json --pre-top100 public/stock_watch/preseason_2027_before_top100_20261027.json --staff-review public/stock_watch/international_top100_staff_review_20271027.json --pre-staff public/stock_watch/preseason_2027_before_staff_20261027.json --late-entrants public/stock_watch/late_entrant_baselines_2027.json --opening-corrections public/stock_watch/opening_price_corrections_2027.json
# Compute snapshot in temp first, so any history-recording failure does not
# modify the checked-out published Stock Watch data.
cp -a public/stock_watch "$RUNNER_TEMP/nil_candidate/stock_watch"
if [ "$SHADOW" = 1 ]; then
  # CI validates the real scoring date. A same-day methodology change must
  # fail closed, even in a shadow run. Confirm that expected rejection is
  # non-mutating; never copy candidate model or history into public/.
  PYTHONPATH="$HERE${PYTHONPATH:+:$PYTHONPATH}" python - "$RUNNER_TEMP/nil_candidate" <<'PY'
import json, pathlib, sys
from record_stock_history import record
candidate = pathlib.Path(sys.argv[1])
root = candidate / 'stock_watch'
new = candidate / 'nil_estimation_model_2027.json'
old = pathlib.Path('public/nil_estimation_model_2027.json')
before = {str(p.relative_to(root)): p.read_bytes() for p in root.rglob('*') if p.is_file()}
try:
    record(new, root, previous_model_file=old)
except ValueError as exc:
    if str(exc) != 'NIL model transition must begin on a new calendar snapshot date':
        raise
    manifest = json.loads(before['manifest_2027.json'])
    prior = json.loads(old.read_text())
    next_model = json.loads(new.read_text())
    day = next_model['generatedAt'][:10]
    assert manifest['dates'] and day == manifest['dates'][-1], 'Not a same-day transition'
    assert prior.get('release') and next_model.get('release') and prior['release'] != next_model['release']
    assert before == {str(p.relative_to(root)): p.read_bytes() for p in root.rglob('*') if p.is_file()}, 'Rejected transition modified history'
    print('PASS: same-day model transition correctly rejected; real history left intact')
print('PASS: read-only shadow candidate; no public files changed')
PY
  exit 0
fi
python "$HERE/record_stock_history.py"  --new "$RUNNER_TEMP/nil_candidate/nil_estimation_model_2027.json"  --root "$RUNNER_TEMP/nil_candidate/stock_watch" --previous-model public/nil_estimation_model_2027.json
cp "$RUNNER_TEMP/nil_candidate/nil_estimation_model_2027.json" public/nil_estimation_model_2027.json
cp "$RUNNER_TEMP/nil_candidate/nil_estimation_model_2027.json.manifest.json" public/nil_estimation_model_2027.json.manifest.json
cp -a "$RUNNER_TEMP/nil_candidate/stock_watch/." public/stock_watch/
echo 'NIL model + Stock Watch passed: committed together with the validated basketball feed.'
