#!/usr/bin/env bash
# Private staged export with patched observer and prior.json. No publication.
set -euo pipefail
umask 077
export OPENBLAS_NUM_THREADS=1
root=$(realpath "$1")
archive=$(realpath "$2")
conference=$(realpath "$3")
site=$(realpath "$4")
repo=$(realpath "$5")
syn=$(realpath "$6")
rev=$7
pin=$8
cd "$(dirname "$0")"
git -C "$repo" show "$rev:public/portal_factual_data.json" | cmp - "$root/public/portal_factual_data.json"
cp "$root/public/portal_factual_data.json" "$root/f00.json"
stamp=$(node -p 'require(process.argv[1]).generatedAt.slice(0,10)' "$root/f00.json")
day=$(date -u -d "@$(git -C "$syn" show -s --format=%ct "$pin")" +%F)
deadline=$(date -u -d "$stamp + 1 day" +%F)
node impact_v3_reference.cjs "$site" "$root" "$stamp"
for script in impact_offense impact_matchups; do
  node "$script.cjs" "$repo" "$syn" "$root" "$rev" "$pin" "$deadline"
done
python impact_lineups.py "$root" "$root/lineups.jsonl"
if [[ ${9:-} == --current ]]; then
  node impact_history.cjs "$site" "$root" 00
  python impact_current.py "$root" "$archive" "$day"
  node impact_current.cjs "$root/impact-current-rc2.json"
else
  python impact_stage.py "$root" "$archive" "$conference" "$day" "${9:-}"
fi
