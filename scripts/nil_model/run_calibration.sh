#!/usr/bin/env bash
# Only edits unpublished runner files. Existing validators and recorder run after this.
set -euo pipefail
candidate="${RUNNER_TEMP:?}/nil_candidate"
public="$PWD/public"
here="$PWD/scripts/nil_model"
if python - "$candidate" <<'PY'
import json,sys,pathlib
day=json.loads((pathlib.Path(sys.argv[1])/'nil_estimation_model_2027.json').read_text())['generatedAt'][:10]
prior=json.load(open('public/nil_estimation_model_2027.json'))
history=json.load(open('public/stock_watch/manifest_2027.json'))
sys.exit(0 if day==history['latestDate'] and not prior['release'].endswith('-calibrated-v55') else 1)
PY
then
  echo 'V5.5 will start on the next new UTC snapshot. Existing release continues today.'
  exit 0
fi
# No runner secret or GitHub token is required for this public historical input.
unset NIL_MODEL_KEY
scratch=$(mktemp -d "$RUNNER_TEMP/v55.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
pin=e5a1de3462c0ef506874190a1366c67633c3eabd
data=research_data/staged/portal_game_logs
git init -q "$scratch"
git -C "$scratch" remote add origin https://github.com/BryceHaase8/kstate-mbb-data-feed.git
git -C "$scratch" fetch --no-tags --depth=1 --filter=blob:none origin "$pin"
test "$(git -C "$scratch" rev-parse "$pin:$data")" = b9dddaa4778b96d709feb6ef65514a71bd9fd4a8
git -C "$scratch" archive "$pin" "$data" | tar -xf - -C "$scratch"
python -m venv "$scratch/venv"
"$scratch/venv/bin/python" -m pip install -q -r "$here/requirements-v55.txt"
ln -s "$public/portal_game_logs_2027" "$candidate/logs"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
"$scratch/venv/bin/python" "$here/test_calibration_v55.py"
"$scratch/venv/bin/python" "$here/calibration_v55.py" "$candidate" "$public" "$scratch/$data"
