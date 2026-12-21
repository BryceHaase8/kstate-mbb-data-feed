#!/usr/bin/env bash
# Only edits unpublished runner files. Existing validators and recorder run after this.
set -euo pipefail
candidate="${RUNNER_TEMP:?}/nil_candidate"
public="$PWD/public"
here="$PWD/scripts/nil_model"
# The quote selector preserves the dated history policy during the V6 rollout.
version=$(python "$here/select_release.py" "$candidate" "$public" "${STOCK_WATCH_RELEASE:-v60}")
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
"$scratch/venv/bin/python" "$here/test_calibration_v60.py"
if [[ "$version" == v60 ]]; then
  git archive HEAD public/portal_game_logs_2027 | tar -xf - -C "$scratch"
  "$scratch/venv/bin/python" "$here/calibration_v60.py" "$candidate" "$public" "$scratch/$data" "$scratch/public/portal_game_logs_2027"
else
  "$scratch/venv/bin/python" "$here/calibration_v55.py" "$candidate" "$public" "$scratch/$data"
fi
