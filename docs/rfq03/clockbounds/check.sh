#!/bin/sh
set -eu
export LC_ALL=C
cd "$(dirname "$0")"
shasum -a 256 --quiet -c results.sha256
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
node widths.cjs >"$tmp/observed"
node relative.cjs >>"$tmp/observed"
cmp results.txt "$tmp/observed"
cat "$tmp/observed"
reject() {
    sed "$1" widths.cjs >"$tmp/changed.cjs"
    if cmp -s "$tmp/changed.cjs" widths.cjs; then exit 1; fi
    if node "$tmp/changed.cjs" >"$tmp/log" 2>&1; then exit 1; fi
    grep -Fq "Error: $2" "$tmp/log"
}
reject 's/minV: \.24/minV: .22/' 'induction fails on HIGH'
reject 's/minV: \.35/minV: .32/' 'induction fails on LOW'
reject 's/const error = 2/const error = 4/' 'induction fails on HIGH'
reject 's/const latestCut = cross(chargeMax,0,\.90)/const latestCut = cross(chargeMax,0,1.92)/' 'upper bounds'
reject 's@const ground = 30/(r+10)@const ground = .35@' '125 ns admission'
reject 's/const five = phases(182,182,5)/const five = phases(182,182,4)/' 'five-edge check'
echo 'Six invalid timing variants failed at their expected checks.'
