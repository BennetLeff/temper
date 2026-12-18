#!/bin/sh
# Capture the polygons from the existing U126 projection before it totals them.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
test -f j7/.scratch && test -f j7/post/planes.tsv || exit 1
cd j7
export LC_ALL=C KICAD_CONFIG_HOME="$PWD/preparation"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
for reader in project clock;do
    sed '/actual.BooleanSubtract(plane)/a\
        if not grow and net == "RTD_SCK":\
            for index in range(actual.OutlineCount()):\
                piece = actual.Subset(index, index + 1)\
                mid = piece.BBox().Centre()\
                print("gap", b.GetLayerName(layer), mid.x, mid.y, round(2*piece.Area()))
' "adapters/$reader.py" >"adapters/map_$reader.py"
done
sed -e 's@adapters/project.py@adapters/map_project.py@;s@adapters/clock.py@adapters/map_clock.py@' \
    -e 's/("complete", "control", "balanced")/("balanced",)/' \
    -e '/^    misses = /,$d' "$here/../offset/project.py" >map.py
cat >>map.py <<'PY'
    for v in b.GetTracks():
        if isinstance(v, k.PCB_VIA):
            p = v.GetPosition()
            print("via", v.GetNetname(), p.x, p.y, int(one.Contains(p) and four.Contains(p)))
    for layer, adapter, ground in ((k.F_Cu, inner, one), (k.In2_Cu, inner, one),
                                    (k.In3_Cu, outer, four), (k.B_Cu, outer, four)):
        item = adapter["project"](b, ground, "RTD_SCK", layer)
        line = "\t".join(map(str, (case, "RTD_SCK", b.GetLayerName(layer), *item)))
        assert line in Path("post/planes.tsv").read_text().splitlines()
PY
LC_ALL=en_US.UTF-8 "$kpy" -IB map.py >map.txt 2>map.log || { tail -10 map.log;exit 1; }
rustc --edition 2021 -Dwarnings "$here/locate.rs" -o locate
./locate
cmp gaps.tsv "$here/gaps.tsv"
cmp stitches.tsv "$here/stitches.tsv"
