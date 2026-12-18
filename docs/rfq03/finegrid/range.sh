#!/bin/sh
# Run inside the retained U251 directory. Reuse both pinned KiCad readers.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
test -f .scratch
shasum -a256 --quiet -c "$here/../rimfront/boards.sha256" "$here/readers.sha256"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
for name in project clock;do
    sed -e 's/for grow in (0, 125000, 130000):/for grow in range(0, 130001, 1000):/' \
        -e '/^        actual.BooleanSubtract(plane)$/a\
        if actual.OutlineCount() and not any(measures[::2]):\
            box = actual.BBox()\
            print("first", b.GetLayerName(layer), grow, box.GetLeft(), box.GetTop(), box.GetRight(), box.GetBottom(), sep="\\t")
' "adapters/$name.py" >"$tmp/$name.py"
done
sed -e 's/runpy.run_path("adapters\//runpy.run_path(str(Path(__file__).parent) + "\//' \
    -e '/^print("board/d' -e 's/for case in ("..\/rimnext\/balanced", "balanced"):/for case in ("balanced",):/' \
    -e '/^        if name == /,/^                "plane-area/d' \
    -e '/^            if case == /,$d' "$here/../rimfront/projection.py" >"$tmp/read.py"
cat >>"$tmp/read.py" <<'PY'
            assert len(result)==264
            name_layer = b.GetLayerName(layer)
            for um in range(131):
                print("sample",name_layer,um*1000,*result[2+2*um:4+2*um],sep="\t")
PY
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
KICAD_CONFIG_HOME="$PWD/preparation" LC_ALL=en_US.UTF-8 "$kpy" -IB "$tmp/read.py" 2>"$tmp/read.log" || { tail "$tmp/read.log" >&2;exit 1; }
