#!/bin/sh
# Source and saved-data replay only. No serial, flash, or power commands.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?path to Temper root with the three original worktrees}" && pwd)
saved_file() {
  if ! test -f "$1" || test -L "$1"; then echo "Expected a regular saved file" >&2; exit 2; fi
  directory=$(cd "$(dirname "$1")" && pwd) || exit 2
  printf "%s/%s\n" "$directory" "$(basename "$1")"
}
case "$#" in
  1) ;;
  2) if test "$2" != --history-tests; then measurement=$(saved_file "$2"); fi;;
  4) measurement=$(saved_file "$2"); history=$(saved_file "$3");;
  *) exit 2;;
esac
(cd "$root" && make hardware-baseline-check && sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb)
order="$root/worktrees/ps-unified/zapote/power-stage-120v/validation-results/08-manufacturing-package/native-21/owner-items/order"
pcb="$root/worktrees/ctrl-c51/zapote/controller/evidence/c53-order/standard-vias/board/controller.kicad_pcb"
fw="$root/worktrees/fw-unified/firmware"
archive="$order/quote-jlc/Temper-RFQ03-QUOTE-ONLY.zip"
verify(){
 test "$(shasum -a 256 "$2" | cut -d' ' -f1)" = "$1" || { echo "Wrong identity $2" >&2; exit 1; }
}
verify 6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea "$pcb"
verify 8e496ef32ef50aff237feb4780daa034602fcaa299b82836aa8c59498809d09c "$archive"
verify 0df786a9a2f7f286363452f378d20c8171387da32c0e8133323e46ea9d09ff47 "$fw/components/sensors/rtd_convert.c"
verify ddfa4d7b0145cdca09203802be809d398e0aee6edc61c5dfd6a6100c69a70e69 "$fw/components/sensors/include/rtd_convert.h"
verify 7ec41d53a5bb72a8fe9a22db0edea1ff5fe76e55320add4324796150aa765907 "$fw/config.h"
PAN_LOW=$(awk '$1=="#define" && $2=="RTD_SHORT_FAULT_OHM" {sub(/f$/, "", $3); print $3}' "$fw/config.h")
PAN_HIGH=$(awk '$1=="#define" && $2=="RTD_OPEN_FAULT_OHM" {sub(/f$/, "", $3); print $3}' "$fw/config.h")
export PAN_LOW PAN_HIGH
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
cd "$t"
unzip -p "$archive" requirements.tsv > "$t/requirements.tsv"
verify 82ee7ce8a40a96daec9650a7c37b40a680a13e80e555f287c59d774cef090125 requirements.tsv
cmp requirements.tsv "$order/quote-jlc/requirements.tsv"
"${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}" -IB - "$pcb" > export.tsv <<'PY'
# KiCad transport only. Rust checks RFQ identities and the pad contract.
import sys, pcbnew
if pcbnew.GetBuildVersion() != "10.0.4":
    raise SystemExit("Expected KiCad 10.0.4")
board = pcbnew.LoadBoard(sys.argv[1])
for fp in sorted(board.GetFootprints(), key=lambda f: f.GetReference()):
    print(fp.GetReference(), fp.GetValue(), *(p.GetNumber()+"="+p.GetNetname() for p in fp.Pads() if p.GetNumber()), sep="\t")
PY
cc -std=c11 -Werror -Wall -I"$fw" -I"$fw/components/sensors/include" -c "$here/convert.c" "$fw/components/sensors/rtd_convert.c"
build(){
 rustc --edition=2021 -Dwarnings -O -C link-arg=convert.o -C link-arg=rtd_convert.o "$here/pan.rs" "$@"
}
build --test -o tests
./tests --test-threads=1
build -o pan
ngspice -n -b "$here/oracle.cir" > oracle.log
./pan > actual.tsv
cmp "$here/results.tsv" actual.tsv
cat actual.tsv
if test -n "${measurement:-}"; then ./pan "$measurement"; fi
if test "$#" -eq 4 || test "${2:-}" = --history-tests; then
  digit="$order/digital-rfq03"
  pilot="$order/pilot-r8"
  verify 5edb0365733c452923d4a4a971af44a98702118102cd563455212dc016c67041 "$digit/SHA256SUMS"
  verify 61f0c57d31ca80a9824dcb26bee54b333374bf6b6f9cce3c34e3989327aba7a4 "$pilot/SHA256SUMS"
  (cd "$digit"; shasum -a 256 --quiet -c SHA256SUMS)
  (cd "$pilot"; shasum -a 256 --quiet -c SHA256SUMS)
  mkdir trial
  sh "$pilot/firmware.sh" "$root/worktrees/ctrl-c51/zapote" "$fw" "$t/trial" > replay.log 2>&1 || { tail -25 replay.log; exit 1; }
  cd trial
  (cd fw; shasum -a 256 --quiet -c "$digit/firmware.sha256")
  lab="$PWD/fw/tools/home-lab"
  sed -n '/^const KEYS:/,/^];/p' "$lab/status.rs" > keys.rs
  # Only sample_valid is linked. The separate age-expression test belongs to the original replay.
  sed '/^\/\/ Both expressions/,$d' "$digit/check.c" > sample.c
  cc -std=c11 -Werror -Wall -Ifw -Ifw/components/sensors/include -c sample.c
  KEYS="$PWD/keys.rs" FIXTURE="$lab/fixture.rs" INTERVAL="$lab/interval.rs" PREVIOUS="$digit/guard.rs" \
    rustc --edition=2021 -Dwarnings -O "$here/history.rs" -C link-arg=sample.o -C link-arg=../convert.o -C link-arg=../rtd_convert.o -o history
  if test "$#" -eq 4; then ./history "$measurement" "$history" "$4"; else ./history; fi
fi
