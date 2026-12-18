#!/bin/sh
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/.." && pwd)
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
cd "$w"
build() {
    cc -std=c11 -Wall -Wextra -Werror -UNDEBUG -O3 "$@" -lm
}
build "$here/frames.c" -o frames
./frames

# Keep the physical model fixed. Parameterize only start and dwell.
cp "$root/risecheck/timing.cjs" .
sed -e '/^function classify/,$d' -e 's/1708\.5+30/at+dwell/g' "$root/risecheck/line.cjs" > model.cjs
cat "$here/reference.cjs" >>model.cjs
node model.cjs

cp "$root/edgeframe/receiver.h" .
for p in framespan/timing.patch phaseorder/phase.patch earlyframe/early.patch capture/cycle.patch;do
    sed '/^--- a\/edgeframe\/encoder.c/,$d' "$root/$p" > delta
    patch -s -F0 receiver.h <delta
done
build -I. -DCHECK=0 "$here/receive.c" -o original
./original <edges.txt
patch -s -F0 receiver.h <"$here/span.patch"
build -I. -DCHECK=1 "$here/receive.c" -o revised
./revised <edges.txt
