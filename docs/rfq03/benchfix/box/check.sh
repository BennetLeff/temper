#!/bin/sh
# Rebuilds the schematic from gen.py, requires the committed files to match, then runs KiCad's ERC, the worst-case
# limits, the pin match against Bench 1's netlist, the event simulation and the single-fault sweep, then KiCad's DRC with
# schematic match on the committed board, JLC's own lands against every footprint, and the assembly files. About a minute.
# Needs KiCad 10's kicad-cli, rustc, python3 and unzip. Writes nothing here unless given --write.
set -eu
here=$(cd "$(dirname "$0")" && pwd); rfq=$(cd "$here/../.." && pwd)
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
fail=0; bad() { echo "FAIL: $*"; fail=1; }
rustc -O --edition 2021 "$here/sim.rs" -o "$tmp/sim" & build=$!
python3 -I "$here/gen.py" "$tmp/box"
files="box.kicad_sch box.kicad_sym box.kicad_pro sym-lib-table fp-lib-table box.kicad_dru bom.csv"
kicad-cli sch erc --severity-all --exit-code-violations -o "$tmp/erc.rpt" "$tmp/box/box.kicad_sch" >/dev/null 2>&1 || { cat "$tmp/erc.rpt"; bad "KiCad ERC"; }
kicad-cli sch export netlist --format kicadxml -o "$tmp/box.xml" "$tmp/box/box.kicad_sch" >/dev/null 2>&1
kicad-cli fp export svg -o "$tmp" "$here/temper_box.pretty" >/dev/null 2>&1 || bad "a local footprint does not load"
python3 -I "$here/limits.py" "$tmp/box.xml" || { bad "limits"; echo "command box checks FAILED"; exit 1; }  # a miswired relay driver makes the simulation crawl
. "$rfq/benchfix/bringup/board.conf"
unzip -q "$rfq/$IO_ZIP" "$NET_MEMBER" -d "$tmp/io"
python3 -I "$here/pins.py" "$tmp/box.xml" "$tmp/io/$NET_MEMBER" || bad "connector pins"
wait "$build"
for p in nominal early late random; do "$tmp/sim" "$tmp/box.xml" $p > "$tmp/$p.log" 2>&1 & eval "p_$p=$!"; done
"$tmp/sim" "$tmp/box.xml" faults "$tmp/faults.tsv" > "$tmp/faults.log" 2>&1 & p_faults=$!
# broken copies must be caught: a latch clear tied high, and STOP removed from the PWM gate
python3 -I - "$tmp" <<'P'
import re, sys
t = open(sys.argv[1] + "/box.xml").read()
def rename(text, net, dev):  # move every input pin on `net` belonging to `dev` types onto 3V3
    m = re.search(r'<net [^>]*name="/%s".*?</net>' % net, text, re.S); block = m[0]
    out = [n for n in re.findall(r'<node .*?(?:/>|</node>)', block, re.S) if dev(n)]
    assert out, net
    new = block
    for n in out: new = new.replace(n, "")
    text = text.replace(block, new); v = re.search(r'<net [^>]*name="/3V3".*?(?=</net>)', text, re.S)[0]
    return text.replace(v, v + "".join(out))
inp = lambda n: 'pintype="input"' in n
open(sys.argv[1] + "/bad1.xml", "w").write(rename(rename(t, "CLR1_n", inp), "CLR2_n", inp))
open(sys.argv[1] + "/bad2.xml", "w").write(rename(t, "STOP_n", inp))
open(sys.argv[1] + "/bad3.xml", "w").write(rename(t, "MAINS_OK", inp))
P
for k in 1 2 3; do if "$tmp/sim" "$tmp/bad$k.xml" nominal >/dev/null 2>&1; then bad "broken copy $k passed"; else echo "PASS broken copy $k is caught"; fi; done
for p in nominal early late random faults; do eval "wait \$p_$p" || bad "simulation $p"; grep -v -E 'share a net|plain logic' "$tmp/$p.log" || true; done
if [ "${1:-}" = --write ] && [ $fail = 0 ]; then
    for f in $files; do cp "$tmp/box/$f" "$here/$f"; done; cp "$tmp/faults.tsv" "$here/faults.tsv"
else
    for f in $files; do cmp -s "$tmp/box/$f" "$here/$f" || bad "$f is not what gen.py makes"; done
    cmp -s "$tmp/faults.tsv" "$here/faults.tsv" || bad "faults.tsv is stale"
fi
# the board: rules, connections, schematic match; one track moved must be caught
mkdir "$tmp/pcb"; for f in $files box.kicad_pcb; do cp "$here/$f" "$tmp/pcb/"; done; cp -r "$here/temper_box.pretty" "$tmp/pcb/"; cp -r "$tmp/pcb" "$tmp/pcb2"
python3 -I - "$tmp/pcb2/box.kicad_pcb" <<'P'
import re, sys
t = open(sys.argv[1]).read(); m = [x for x in re.finditer(r'\(segment\s+\(start ([-\d.]+) ', t)]; m = m[len(m) // 2]
open(sys.argv[1], "w").write(t[:m.start(1)] + "%.4f" % (float(m[1]) + 1.5) + t[m.end(1):])
P
drc() { kicad-cli pcb drc --severity-all --schematic-parity --exit-code-violations --format json -o "$1/drc.json" "$1/box.kicad_pcb" >/dev/null 2>&1; }
drc "$tmp/pcb2" & d2=$!
if drc "$tmp/pcb"; then echo "PASS board: KiCad DRC, connections and schematic match, no findings"; else bad "board DRC"; fi
"${KICAD_APP:-/Applications/KiCad/KiCad.app/Contents}/Frameworks/Python.framework/Versions/Current/bin/python3" "$here/layout/holes.py" "$here/box.kicad_pcb" 2>/dev/null || bad "via holes in solder pads"
if wait $d2; then bad "a moved track passed DRC"; else echo "PASS a moved track is caught"; fi
sh "$here/layout/package.sh" "$tmp/fab" || bad "lands or assembly files"
[ $fail = 0 ] && echo "command box checks passed" || { echo "command box checks FAILED"; exit 1; }
