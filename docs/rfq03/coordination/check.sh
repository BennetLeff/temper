#!/bin/sh
# The paired path and KiCad replay are exercised by ../check.sh.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?Temper root}" && pwd)
(cd "$root"; make hardware-baseline-check
 sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb)
ps="$root/worktrees/ps-unified/zapote/power-stage-120v"
verify(){
    (cd "$ps"; shasum -a 256 --quiet -c "$here/../clearing/inputs.sha256"
     shasum -a 256 --quiet -c "$here/inputs.sha256")
}
verify
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
# Invoke the pinned historical instrument as an oracle. New calculations live in Rust.
python3 -IB - "$ps" <<'PY'
import contextlib, io, json, runpy, sys
from pathlib import Path
vr = Path(sys.argv[1]) / "validation-results"
cs = vr / "11-candidates"
old = runpy.run_path(str(cs / "g06-g08-g10-supplies-sense-io/f2/parts_calc.py"))
with contextlib.redirect_stdout(io.StringIO()):
    later = runpy.run_path(str(cs / "c28-f2/bounds.py"))
with open("history","w") as out:
    print(old["V"],old["R_FUSE"],old["I2T_MELT"],old["worst_i2t"](0.15,200.),
          later["I2T_CLEAR_CL"],later["I2T_MELT"],later["UMTH_DROP"],file=out)
with open("f1","w") as out:
    for row in json.loads((cs / "c59-drain-feed/fuse-vs-neck.json").read_text())["rows"]:
        print(row["fuse"],row["melt_I2t"],sep="\t",file=out)
PY
rustc --edition 2021 -Dwarnings -O --test "$here/loop.rs" -o solver-test
./solver-test
rustc --edition 2021 -Dwarnings -O "$here/sweep.rs" -o sweep
./sweep > result
cat result
cmp "$here/results.txt" result
reject(){
    sed "$2" "$1.original" > "$1"
    if cmp -s "$1.original" "$1" || ./sweep > error 2>&1; then exit 1; fi
    grep -Fq "$3" error
    cp "$1.original" "$1"
}
cp history history.original
cp f1 f1.original
reject history 's/43\.255/39.0/' 'old part'
reject history 's/67\.364/117.364/' 'old model'
reject history 's/39\.0/67.0/' 'c28 evidence'
reject f1 '/CCMR020/s/None/139.0/' 'melt evidence'
reject f1 '/KLDR025/s/226\.0/1710.0/' 'melt evidence'
echo 'Rejected five substitutions of part, model, melting or clearing evidence.'
verify
