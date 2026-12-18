#!/bin/sh
# Reproduce the low-voltage trial in a disposable copy. No device or network access.
set -eu
export LC_ALL=C PYTHONDONTWRITEBYTECODE=1
here=$(cd "$(dirname "$0")" && pwd)
src=$(cd "$here/../.." && pwd)
root=$(cd "$1" && pwd)
case "$#:${2-}" in
    1:|2:--images) hashes="$here/images.sha256";;
    2:--trial-images) hashes="$here/firmware-audit/images.sha256";;
    *) exit 2;;
esac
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
sh "$here/u30/controls.sh" "$work/r8"
# Never replace the R6 HAL file wholesale. Retain its input freshness fix.
git -C "$src" diff --no-ext-diff --name-only "$base" -- firmware > "$work/paths"
sed 's,^firmware/,,' "$work/paths" | cmp - "$here/overlay.txt"
git -C "$src" diff --no-ext-diff --no-color "$base" -- firmware ':!firmware/main/state_handlers.c' > "$work/overlay.diff"
patch -s -F0 -p2 -i "$work/overlay.diff"
# The local R8 parent deliberately removes PLL calls from native builds.
# Merge against the common Git ancestor and reject any content conflict.
git -C "$src" show "$base:firmware/main/state_handlers.c" > "$work/base-handlers.c"
git merge-file -p main/state_handlers.c "$work/base-handlers.c" "$src/firmware/main/state_handlers.c" > "$work/merged.c"
cp "$work/merged.c" main/state_handlers.c
shasum -a 256 --quiet -c "$here/integrated.sha256"
for audit in firmware-audit j4hold; do
  (cd "$here/$audit" && shasum -a 256 --quiet -c results.sha256)
done
sh "$here/firmware-audit/check.sh" "$PWD"
# This host comparison patches a private copy. Keep the verified U47 source intact.
sh "$here/protection/reset.sh" "$PWD"
sh "$here/history/check.sh" "$PWD"
sh "$here/j4hold/check.sh" "$root" "$PWD"
echo 'U41 readback control'
sh "$here/u41/controls.sh" "$PWD"
echo 'Revised R8 readback'
sh "$here/pairing/sample.sh" "$PWD"
if test "${2-}" = --trial-images; then
  echo 'Disposable UI freshness trial. Keep the R8 inhibition guard.'
  shasum -a 256 --quiet -c "$here/integrated.sha256"
  (cd main/platform && patch -s -F0 -p1 -i "$here/firmware-audit/back.patch")
fi
cd ..
cmake -S fw/test -B host > conf.log 2>&1 || { tail -25 conf.log; exit 1; }
cmake --build host -j4 > build.log 2>&1 || { tail -25 build.log; exit 1; }
ctest --test-dir host --output-on-failure -j4 > test.log || { tail -50 test.log; exit 1; }
grep -E '^100% tests passed(, 0 tests failed)? out of 46$' test.log
host/test_platform_logic > platform.log
tail -1 platform.log
for suite in test_state_machine_only test_c1_runtime_only; do
  "host/$suite" > "$suite.log" || { tail -20 "$suite.log"; exit 1; }
  grep 'Tests 0 Failures 0 Ignored' "$suite.log"
done
host/test_ui_transport
host/test_n21_binding
host/test_tmp122
if test "${RFQ03_SANITIZE:-0}" = 1; then
  cmake -S fw/test -B sanitize \
    -DCMAKE_C_FLAGS="-fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer" > san.log 2>&1 ||
      { tail -25 san.log; exit 1; }
  cmake --build sanitize -j4 >> san.log 2>&1 || { tail -25 san.log; exit 1; }
  ctest --test-dir sanitize --output-on-failure -j3 > checked.log || { tail -50 checked.log; exit 1; }
  echo 'AddressSanitizer and UndefinedBehaviorSanitizer'
  grep -E '^100% tests passed(, 0 tests failed)? out of 46$' checked.log
fi
if test "$#" = 2; then
  for pass in first second; do
    mkdir "$pass"
    TMPDIR="$PWD/$pass" bash fw/tools/home-lab/verify-images.sh > "$pass/idf.log" 2>&1 || { tail -30 "$pass/idf.log"; exit 1; }
    (cd "$pass"/temper-images.*/INHIBITED
     grep -Fx '#define CONFIG_APP_REPRODUCIBLE_BUILD 1' config/sdkconfig.h
     strings induction_cooker.elf | grep -F 'RFQ03 UI v2 INHIBITED'
     for symbol in power_bias_step platform_permit_step platform_bias_idle_step platform_bias_lost_step s_cs_fault s_qual_guard ui_qual_recover_locked exp_transaction platform_debounce_released tmp122_svc_get; do
       grep -Eq " [TtbB] $symbol$" symbols
     done
     shasum -a 256 -c "$hashes")
  done
  for artifact in induction_cooker.bin induction_cooker.elf bootloader/bootloader.bin partition_table/partition-table.bin; do
    cmp first/temper-images.*/INHIBITED/"$artifact" second/temper-images.*/INHIBITED/"$artifact"
  done
  echo 'Matched two independent INHIBITED builds byte for byte.'
fi
(cd "$fw" && shasum -a 256 --quiet -c "$order/pilot-r6/base.sha256")
echo 'UI replay passed. No flash, order, or physical qualification.'
