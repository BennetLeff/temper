#!/bin/sh
# Reproduce the low-voltage trial in a disposable copy. No device or network access.
set -eu
export LC_ALL=C PYTHONDONTWRITEBYTECODE=1
here=$(cd "$(dirname "$0")" && pwd)
src=$(cd "$here/../.." && pwd)
root=$(cd "$1" && pwd)
case $# in 1) ;; 2) test "$2" = --images ;; *) exit 2 ;; esac
c="$root/worktrees/ctrl-c51/zapote"
fw="$root/worktrees/fw-unified/firmware"
p="$root/worktrees/ps-unified/zapote/power-stage-120v"
order="$p/validation-results/08-manufacturing-package/native-21/owner-items/order"
base=2a8d15a7b28bed9b8f87bd4f79bb26428467f12a
(cd "$root"; make hardware-baseline-check && sh scripts/check_hardware_baseline.sh --board hardware/native21-stage15b/section.kicad_pcb)
(cd "$c/.."; sh scripts/assert-base.sh f02a4fb52429f8d2dd0399da1d80795dd5099c7c)
(cd "$fw/.."; sh scripts/assert-base.sh "$base")
(cd "$p/../.."; sh scripts/assert-base.sh 21be6a71f0bdfcd0c2310209f2662e9b03dd4216)
(cd "$src"; shasum -a 256 --quiet -c "$here/firmware.sha256")
(cd "$order"; shasum -a 256 --quiet -c "$here/inputs.sha256"
 for part in quote-jlc pilot-r6 pilot-r7 pilot-r8 digital-rfq03 next-rfq03; do
    (cd "$part" && shasum -a 256 --quiet -c SHA256SUMS)
 done)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
mkdir r8
# This checks the original manifest against all 400 files, builds and tests
# the R8 parent and checks the three power-mode preprocessor outcomes.
sh "$order/pilot-r8/firmware.sh" "$c" "$fw" "$work/r8" > parent.log 2>&1 || { tail -30 parent.log; exit 1; }
grep -E 'compile guard|100% tests passed' parent.log
cd r8/fw
shasum -a 256 --quiet -c "$order/digital-rfq03/firmware.sha256"
patch -s -F0 -p1 -i "$order/digital-rfq03/status-age.patch"
printf '\nCONFIG_APP_REPRODUCIBLE_BUILD=y\n' >> sdkconfig.defaults
# Never replace the R6 HAL file wholesale. Retain its input freshness fix.
git -C "$src" diff --no-ext-diff --name-only "$base" -- firmware > "$work/paths"
sed 's,^firmware/,,' "$work/paths" | cmp - "$here/overlay.txt"
git -C "$src" diff --no-ext-diff --no-color "$base" -- firmware > "$work/overlay.diff"
patch -s -F0 -p2 -i "$work/overlay.diff"
shasum -a 256 --quiet -c "$here/integrated.sha256"
cd ..
cmake -S fw/test -B host > conf.log 2>&1 || { tail -25 conf.log; exit 1; }
cmake --build host -j4 > build.log 2>&1 || { tail -25 build.log; exit 1; }
ctest --test-dir host --output-on-failure -j4 > test.log || { tail -50 test.log; exit 1; }
grep -E '^100% tests passed(, 0 tests failed)? out of 46$' test.log
host/test_platform_logic > platform.log
tail -1 platform.log
host/test_ui_transport
host/test_n21_binding
host/test_tmp122
if test "$#" = 2; then
  for pass in first second; do
    mkdir "$pass"
    TMPDIR="$PWD/$pass" bash fw/tools/home-lab/verify-images.sh > "$pass/idf.log" 2>&1 || { tail -30 "$pass/idf.log"; exit 1; }
    (cd "$pass"/temper-images.*/INHIBITED
     grep -Fx '#define CONFIG_APP_REPRODUCIBLE_BUILD 1' config/sdkconfig.h
     strings induction_cooker.elf | grep -F 'RFQ03 UI v1 INHIBITED'
     for symbol in s_cs_fault s_qual_guard ui_qual_recover_locked exp_transaction platform_debounce_released tmp122_svc_get; do
       grep -Eq " [TtbB] $symbol$" symbols
     done
     shasum -a 256 -c "$here/images.sha256")
  done
  for artifact in induction_cooker.bin induction_cooker.elf bootloader/bootloader.bin partition_table/partition-table.bin; do
    cmp first/temper-images.*/INHIBITED/"$artifact" second/temper-images.*/INHIBITED/"$artifact"
  done
  echo 'Matched two independent INHIBITED builds byte for byte.'
fi
(cd "$fw" && shasum -a 256 --quiet -c "$order/pilot-r6/base.sha256")
echo 'UI replay passed. No flash, order, or physical qualification.'
