#!/usr/bin/env bash
# Disposable private build, with only the final numeric contract eligible for publication.
set -euo pipefail
umask 077
export OPENBLAS_NUM_THREADS=1
repo=$(realpath "$1")
syn=$(realpath "$2")
root=$(realpath -m "$3")
rev=$(git -C "$repo" rev-parse --verify "$4^{commit}")
pin=$(git -C "$syn" rev-parse --verify "$5^{commit}")
cd "$(dirname "$0")"
mkdir "$root"
git -C "$repo" archive "$rev" public/portal_game_logs_2027 public/portal_factual_data.json data/advanced_2027_pbp/games data/advanced_2027_player_box.csv.gz data/roster_2027_advanced.json scripts/publish_2027_advanced.py | tar -x -C "$root"
git -C "$repo" archive e5a1de3462c0ef506874190a1366c67633c3eabd research_data/staged/portal_game_logs research_data/staged/impact_v3_2026_all_ready.json | tar -x -C "$root"
git -C "$repo" show 2237af96182e43e3c1718f5859e7bd2a9c96708a:research_qa/ebpm_v3_coefficients.json > "$root/coeff.json"
cp "$root/research_data/staged/impact_v3_2026_all_ready.json" "$root/prior.json"
cp "$root/public/portal_factual_data.json" "$root/f00.json"
(cd "$root" && patch --batch --fuzz=0 -p1 < "$OLDPWD/impact_observe.patch")
node impact_anchor.cjs "$root"
stamp=$(node -p 'require(process.argv[1]).generatedAt.slice(0,10)' "$root/f00.json")
deadline=$(date -u -d "$stamp + 1 day" +%F)
day=$(date -u -d "@$(git -C "$syn" show -s --format=%ct "$pin")" +%F)
for script in impact_offense impact_matchups; do
  node "$script.cjs" "$repo" "$syn" "$root" "$rev" "$pin" "$deadline"
done
python impact_lineups.py "$root" "$root/lineups.jsonl"
python impact_current.py "$root" "$root/research_data/staged/portal_game_logs" "$day" > "$root/private-review.log"
node impact_current.cjs "$root/impact-current-rc2.json"
python impact_rank.py "$root"
node impact_web.cjs "$root/impact.json"
