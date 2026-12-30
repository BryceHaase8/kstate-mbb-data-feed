set -eu
root=https://raw.githubusercontent.com/BryceHaase8/kstate-mbb-data-feed
curl -fsSL "$root/21fcb4b701800639e75c1f5c5f5640e8b9ba9db0/scripts/roster_strategy/strategy.js" -o strategy.js
curl -fsSL "$root/c01c3375643d61630efbbd022911c2e7637a41bf/strategy/value-2028.json" -o feed.json
curl -fsSL "$root/7468f3f66fd32d1364d31fd9d08de77616d853d8/strategy/value-2028.json" -o morning.json
sha256sum -c inputs.sha256
node audit.cjs
sha256sum -c output.sha256
