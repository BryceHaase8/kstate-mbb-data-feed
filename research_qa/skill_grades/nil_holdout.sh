#!/usr/bin/env bash
# Private, reproducible release comparison. No write access to the live feed needed.
set -euo pipefail
umask 077
here=$(cd "$(dirname "$0")" && pwd)
cd "$(git -C "$here" rev-parse --show-toplevel)"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
root=$(mktemp -d)
trap 'rm -rf -- "$root"' EXIT
archive() {
  local dest=$1 commit=$2
  shift 2
  mkdir -p "$dest"
  git archive "$commit" "$@" | tar -xf - -C "$dest"
}
outcomes=$(git rev-parse --verify "${1:?Pass the verified main commit}^{commit}")
echo "Outcomes $outcomes"
archive "$root/results" "$outcomes" public/portal_game_logs_2027
logs="$root/results/public/portal_game_logs_2027"
if [[ ${2:-} != --rehearse ]]; then
  python "$here/nil_holdout.py" "$logs"
fi
archive "$root" e5a1de3462c0ef506874190a1366c67633c3eabd research_data/staged/portal_game_logs
commits=(c18863ee847ea422b360d2f277c45ede16b832db 18f2a5ae04298512fd460d8a055edeec38719d36 34113f711be160b58c0caa05f211265cbb4bbd35 ab341b18407b39c194cb8d5cd818630a641daa5b)
for i in 0 1 2 3; do
  archive "$root/$i" "${commits[$i]}" public/portal_game_logs_2027 public/nil_estimation_model_2027.json
  cp "$root/$i/public/nil_estimation_model_2027.json" "$root/$i/nil.json"
done
archive "$root" "${commits[3]}" public/stock_watch
python "$here/nil_holdout.py" "$logs" "$root" "${2:-}"
