#!/bin/sh
# Re-derives the bench expectations from the archived netlist, regenerates PROCEDURE.md
# from the same data and requires the committed files to match byte for byte.
# Needs rustc and unzip. Writes nothing in the repo, unless given --write, which copies
# the regenerated files into this folder after every other check has passed.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
rfq=$(cd "$here/../.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/io" "$tmp/parts" "$tmp/fab" "$tmp/out"
. "$here/board.conf"
unzip -q "$rfq/$IO_ZIP" "$NET_MEMBER" "$PCB_MEMBER" -d "$tmp/io" </dev/null &
p1=$!
unzip -q "$rfq/$PARTS_ZIP" "$INV_MEMBER" -d "$tmp/parts" </dev/null &
p2=$!
unzip -q "$rfq/$FAB_ZIP" "$BOM_MEMBER" "$NOTES_MEMBER" -d "$tmp/fab" </dev/null &
p4=$!
rustc -O --edition 2021 "$here/model.rs" -o "$tmp/model" &
p3=$!
wait "$p1"; wait "$p2"; wait "$p3"; wait "$p4"

fail=0
bad() { echo "FAIL: $*" >&2; fail=1; }
got=$( (shasum -a 256 "$tmp/io/$PCB_MEMBER" 2>/dev/null || sha256sum "$tmp/io/$PCB_MEMBER") | cut -d' ' -f1)
[ "$got" = "$BOARD_SHA" ] || bad "PCB is $got, board.conf says $BOARD_SHA"

# The model exits non-zero if the good circuit is ambiguous or loses a trip, a tolerance
# corner changes an injection result, a board pad differs from the netlist, a printed value fails
# its floor, a source folder no longer states a figure, or the template carries a value.
"$tmp/model" "$tmp/io/$NET_MEMBER" "$tmp/parts/$INV_MEMBER" "$tmp/fab/$BOM_MEMBER" \
    "$tmp/io/$PCB_MEMBER" "$tmp/out" "$here" "$tmp/fab/$NOTES_MEMBER" </dev/null || bad "model or generator reported failures"
[ -s "$tmp/out/PROCEDURE.md" ] || { bad "nothing was generated"; exit 1; }

generated="expected.tsv faults.tsv undetected.tsv summary.tsv necessity.tsv taps.tsv signatures.md injections.md injection-margins.tsv estimates.md PROCEDURE.md README.md"

# 1. Committed files are what the source produces today.
if [ "${1:-}" != --write ]; then
    for f in $generated; do
        cmp -s "$tmp/out/$f" "$here/$f" || {
            bad "$f differs from what the source generates"
            diff "$here/$f" "$tmp/out/$f" | head -6 | cut -c1-160 >&2 || true
        }
    done
fi

proc="$tmp/out/PROCEDURE.md"
# 2. Every injection row (pads and both resistor values) is in the procedure.
while IFS= read -r row; do
    grep -qF -- "$row" "$proc" || bad "PROCEDURE.md lacks injection row: $row"
done < "$tmp/out/injections.md"

# 3. Every powered test the model reads is named in the procedure.
# Trip rows name a test once: ".r0-.r3", ".a", ".b" and the "n" variant follow from it.
for id in $(tail -n +2 "$tmp/out/expected.tsv" | cut -f1 | sort -u \
    | sed -E 's/\.(on|run|r[0-3]|a|b|c|d)$//; s/^(S2\.(OCP|OVP|HOT5|LS_[A-Z]+|H[AB]_[A-Z]+|LAT[PN]))[nx]$/\1/'); do
    grep -qF -- "$id" "$proc" || bad "PROCEDURE.md does not mention step $id"
done

# 4. Every fault no powered test can see has an unpowered check.
tail -n +2 "$tmp/out/undetected.tsv" | cut -f1 > "$tmp/undetected"
while IFS= read -r f; do
    grep -qF -- "| $f |" "$proc" || bad "no stage 0 check for undetected fault: $f"
done < "$tmp/undetected"

# 5. Coverage is a gated count, not prose.
want="faults injected	846
hide at least one trip	255
  of those, seen by a bench step	243
  of those, NOT seen	12
harmless to the trips and not seen	158
bench steps with readings	294
trip scenarios	21"
[ "$(cat "$tmp/out/summary.tsv")" = "$want" ] || bad "coverage counts changed"

# 6. The tests that are easy to drop still carry faults nothing else sees.
for g in S2.OCP S2.OVP S2.HOT5 S2.CTP S2.CTN S2.FLD S2.DIP S2.KEL S3.BUS; do
    n=$(awk -F'\t' -v g="$g" '$1==g{print $2}' "$tmp/out/necessity.tsv")
    [ "${n:-0}" -gt 0 ] || bad "test group $g no longer catches anything alone"
done

# 7. The audit's claim and its correction, from faults.tsv.
awk -F'\t' '$1=="U51 bridge 4-5" && $2 ~ /OCP/ && $2 ~ /OVP/ && $2 ~ /HOT5/ && $2 ~ /CT \+90/ && $2 !~ /CT latch/ && $3!="NOT SEEN"' \
    "$tmp/out/faults.tsv" | grep -q . || bad "U51 pin 4-5 result changed"
awk -F'\t' '$1=="U58 bridge 4-5" && $2 ~ /CT latch/ && $3!="NOT SEEN"' \
    "$tmp/out/faults.tsv" | grep -q . || bad "U58 pin 4-5 result changed"
awk -F'\t' '$1=="R33 open" && $3 !~ /^S2\.0:/' "$tmp/out/faults.tsv" | grep -q . \
    && bad "R33 open is no longer caught by the S2.0 readings"

[ "$fail" = 0 ] || exit 1
if [ "${1:-}" = --write ]; then
    for f in $generated; do cp "$tmp/out/$f" "$here/$f"; done
    echo "written: $generated"
fi
echo "bringup checks passed"
