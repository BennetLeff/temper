#!/usr/bin/env bash
# Rerun every check from tracked files. Exits non-zero on any failure; writes nothing in the repo.
#   bash check.sh                     all checks, including the full-rule DRC (about 11 minutes)
#   bash check.sh --quick             everything except that DRC
#   bash check.sh --rebuild REPO-ROOT also recompile the Atopile source (benchio/compile.sh; offline,
#                                     so UV_CACHE_DIR must already hold atopile 0.2.69)
# Needs KiCad 10.0.4, rustc, jq, python3 with numpy, scipy and shapely (power.py), and
# ../sourcing (override tool and part tables).
set -euo pipefail
export LC_ALL=C TZ=UTC
here=$(cd "$(dirname "$0")" && pwd -P)
rfq=$(cd "$here/../.." && pwd -P)
K=${KICAD_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
quick=0
root=
while [ $# -gt 0 ]; do
    case $1 in
        --quick) quick=1 ;;
        --rebuild) root=$(cd "$2" && pwd -P); shift ;;
        *) echo "usage: check.sh [--quick] [--rebuild REPO-ROOT]" >&2; exit 2 ;;
    esac
    shift
done
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
fail() { echo "CHECK FAILED: $1" >&2; exit 1; }
step() { echo "== $1"; }
kpy() { "$K" -IB "$@" 2>>"$t/kicad.log"; }
[ "$(kicad-cli version)" = 10.0.4 ] || fail "KiCad is not 10.0.4"
python3 -I -c "import numpy, scipy, shapely" || fail "python3 lacks numpy, scipy or shapely"

step "package: rebuild, Gerber control, BOM/CPL override"
env -u BASE_BOM -u BASE_CPL -u CHOOSE bash "$here/package.sh" "$t/pkg" >"$t/package.log" 2>&1 || { tail -30 "$t/package.log"; fail "package.sh"; }
for z in Temper-Bench1-Copper-Fix-HOLD.zip Temper-Bench1-Copper-Study-HOLD.zip; do
    cmp "$t/pkg/$z" "$here/$z" || fail "$z does not reproduce"
done
new=$t/pkg/build/Temper-Bench1-Copper-Study
old=$t/pkg/shipped/Temper-Bench1-IO-Study
cat "$t/pkg/review/Gerber-changes.txt"

step "clearance pre-check of changed copper"
kpy "$here/clear.py" "$old/section.kicad_pcb" "$new/section.kicad_pcb"

step "nothing changed outside the intended boxes"
kpy "$here/copperdiff.py" "$old/section.kicad_pcb" "$new/section.kicad_pcb" >"$t/diff.txt" || { cat "$t/diff.txt"; fail "copper diff"; }
tail -1 "$t/diff.txt"

step "lead-fit holes: play, ring and copper around them on all four layers"
kpy "$here/holecheck.py" "$old/section.kicad_pcb" "$new/section.kicad_pcb" >"$t/holes.tsv" || { cat "$t/holes.tsv"; fail "holes"; }
diff "$here/holes.tsv" "$t/holes.tsv" || fail "holes.tsv is stale"
echo "$(($(wc -l <"$t/holes.tsv") - 1)) holes: lead fits the smallest hole, ring and hole-to-copper pass"

step "netlist to pads, and ERC against the shipped warnings"
erc() { # project outfile
    rm -rf "$t/sch"
    cp -R "$1" "$t/sch"
    (cd "$t/sch" && kicad-cli sch erc --severity-all --format json -o ../erc.json section.kicad_sch >/dev/null 2>&1
     kicad-cli sch export netlist --format kicadxml -o ../native.xml section.kicad_sch >/dev/null 2>&1)
    jq -r '.sheets[].violations[]|[.severity,.type,.description,(.items[].description)]|@tsv' "$t/erc.json" | sort >"$2"
}
erc "$old" "$t/erc-shipped.tsv"
erc "$new" "$t/erc-new.tsv"
diff "$t/erc-shipped.tsv" "$t/erc-new.tsv" || fail "ERC differs from shipped"
[ "$(wc -l <"$t/erc-new.tsv")" -eq 81 ] || fail "ERC count is not 81"
! grep -q '^error' "$t/erc-new.tsv" || fail "ERC errors"
echo "ERC: 81 warnings, 0 errors, identical to shipped"
kpy "$here/netcheck.py" "$new/section.kicad_pcb" "$t/native.xml" "$new/build/default.net" "$new/new.tsv"

step "negative controls"
kpy "$here/mutate.py" "$new/section.kicad_pcb" "$t/moved.kicad_pcb" move
kpy "$here/mutate.py" "$new/section.kicad_pcb" "$t/swapped.kicad_pcb" swap
if kpy "$here/copperdiff.py" "$old/section.kicad_pcb" "$t/moved.kicad_pcb" >"$t/neg.txt"; then fail "copper diff accepted a moved C10"; fi
grep -q 'unexpected footprint change C10' "$t/neg.txt" || fail "copper diff failed for another reason"
if "$K" -IB "$here/netcheck.py" "$t/swapped.kicad_pcb" "$t/native.xml" "$new/build/default.net" "$new/new.tsv" >"$t/neg2.txt" 2>&1; then fail "netcheck accepted swapped pads"; fi
grep -q 'schematic/board net mismatch' "$t/neg2.txt" || fail "netcheck failed for another reason"
echo "rejected a moved part and a swapped pad pair"

step "four-layer spacing screen"
bash "$here/spacing.sh" "$old" "$t/sp-old.txt"
diff "$rfq/benchio/geometry.txt" "$t/sp-old.txt" || fail "screen does not reproduce the shipped result"
bash "$here/spacing.sh" "$new" "$t/sp-new.txt"
diff "$here/spacing.txt" "$t/sp-new.txt" || fail "candidate spacing changed"
grep -q ' 0 flagged pairs' "$t/sp-new.txt" || fail "spacing flags"
cat "$t/sp-new.txt"

step "choke output paths and L1 body clearance, before and after"
for side in old new; do
    p=$old; [ $side = new ] && p=$new
    kpy "$here/power_dump.py" "$p/section.kicad_pcb" "$t/power-$side.json"
    python3 -I "$here/power.py" "$t/power-$side.json" >"$t/power-$side.txt"
    kpy "$here/bodies.py" "$p/section.kicad_pcb" >"$t/bodies-$side.txt"
done
for name in power bodies; do
    { echo "shipped"; cat "$t/$name-old.txt"; echo "candidate"; cat "$t/$name-new.txt"; } >"$t/$name.txt"
    diff "$here/$name.txt" "$t/$name.txt" || fail "$name.txt is stale"
done
cat "$t/power.txt"
# The reconnected paths must not be worse: resistance not higher, passage beside L1 not narrower.
python3 -I - "$t/power-old.txt" "$t/power-new.txt" <<'PY' || fail "choke path got worse"
import re, sys
def read(path):
    return {m[1]: (float(m[2]), float(m[3])) for m in re.finditer(r"^(\w+_filt)\t\S+\tR (\S+) mohm\t.*at L1 (\S+) mm", open(path).read(), re.M)}
old, new = read(sys.argv[1]), read(sys.argv[2])
assert len(old) == 2 == len(new)
for net in old:
    assert new[net][0] <= old[net][0] and new[net][1] >= old[net][1] - 0.05, (net, old[net], new[net])
PY

step "distances before and after, DC bias, controlled-part rotations"
kpy "$here/routes.py" "$old/section.kicad_pcb" >"$t/before.tsv"
kpy "$here/routes.py" "$new/section.kicad_pcb" >"$t/after.tsv"
diff "$here/routes-before.tsv" "$t/before.tsv" || fail "routes-before.tsv is stale"
diff "$here/routes-after.tsv" "$t/after.tsv" || fail "routes-after.tsv is stale"
python3 -IB "$here/dcbias.py" "$here/evidence/dcbias-MSASU32MAB7106KPNA01.csv"
rustc --edition 2021 -O "$rfq/benchfix/sourcing/rot.rs" -o "$t/rot"
"$t/rot" "$new/section.kicad_pcb" "$rfq"/benchfix/sourcing/{pads.tsv,sites.tsv,variants.tsv} >"$t/rot.tsv"
diff "$rfq/benchfix/sourcing/rot.tsv" "$t/rot.tsv" || fail "controlled-part rotations changed"

if [ -n "$root" ]; then
    step "recompile the Atopile source"
    mkdir -p "$t/compile/source"
    cp -R "$new/elec" "$t/compile/source/"
    (cd "$t/compile" && bash "$rfq/benchio/compile.sh" "$root")
    cmp "$t/compile/source/new.tsv" "$new/new.tsv" || fail "compiled parts differ"
    cmp "$t/compile/source/build/default.net" "$new/build/default.net" || fail "compiled netlist differs"
    echo "recompiled netlist and part table are byte-identical"
fi

if [ $quick = 0 ]; then
    step "full-rule DRC (about 11 minutes)"
    mkdir -p "$t/settings/10.0"
    cp "${KICAD_TABLES:-$HOME/Library/Preferences/kicad/10.0}"/{fp-lib-table,sym-lib-table} "$t/settings/10.0/"
    echo MaximumThreads=3 >"$t/settings/10.0/kicad_advanced"
    cp -R "$new" "$t/drc"
    cmp "$t/drc/section.kicad_dru" "$old/section.kicad_dru" || fail "rules differ from shipped"
    cmp "$t/drc/section.kicad_pro" "$old/section.kicad_pro" || fail "project settings differ from shipped"
    (cd "$t/drc" && KICAD_CONFIG_HOME="$t/settings" kicad-cli pcb drc --all-track-errors --schematic-parity \
        --format json --severity-all -o drc.json section.kicad_pcb >drc.log 2>&1)
    jq -e '(.violations|length)==0 and (.unconnected_items|length)==0 and (.schematic_parity|length)==0' "$t/drc/drc.json" >/dev/null || fail "DRC"
    echo "DRC: 0 violations, 0 unconnected, 0 parity"
fi
echo "ALL CHECKS PASSED$([ $quick = 1 ] && echo ' (full DRC skipped)')"
