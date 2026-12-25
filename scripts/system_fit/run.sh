set -euo pipefail
umask 077
dir=$(dirname "$0")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
ref=$(git -C "$3" rev-parse "$4^{commit}")
day=$(git -C "$3" log -1 --format=%cs "$ref")
for f in matrix direct; do node "$dir/$f.cjs" "$2" "$3" "$tmp" "$2/data/roster_2027_advanced.json" "$ref"; done
python "$dir/score.py" "$1" "$2" "$tmp" "$5" "$day"
