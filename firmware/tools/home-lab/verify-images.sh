#!/usr/bin/env bash
# Compile and inspect only. Isolated copies prevent sdkconfig or target contamination.
set -eu
root=$(cd "$(dirname "$0")/../.." && pwd)
work=$(mktemp -d "${TMPDIR:-/tmp}/temper-images.XXXXXXXX")
echo "Build directory $work"
export IDF_COMPONENT_MANAGER=0 IDF_TARGET=esp32s3
idf.py --version | grep -E '^ESP-IDF v5\.3\.6($|[- ])'
mkdir "$work/firmware"
cd "$root"
rsync -a --exclude __pycache__ --exclude '*.pyc' components main CMakeLists.txt config.c config.h \
  config.yaml partitions.csv sdkconfig.defaults transition_table.yaml "$work/firmware/"
cd "$work/firmware"
for mode in INHIBITED BENCH; do
  dir="$work/$mode"
  mkdir "$dir"
  printf 'CONFIG_TEMPER_POWER_HW_BINDING=y\nCONFIG_TEMPER_POWER_MODE_%s=y\n' "$mode" > "$dir/extra"
  idf.py -G 'Unix Makefiles' -B "$dir" -DSDKCONFIG="$dir/sdkconfig" \
    -DSDKCONFIG_DEFAULTS="sdkconfig.defaults;$dir/extra" build > "$dir/build.log" 2>&1 ||
    { tail -30 "$dir/build.log"; exit 1; }
  echo "$mode"
  for item in 'HW_BINDING 1' "MODE_$mode 1" 'TANK_CEILING_DA 175' 'VBUS_ERROR_BOUND_UV 0'; do
    grep -Fx "#define CONFIG_TEMPER_POWER_$item" "$dir/config/sdkconfig.h"
  done
  xtensa-esp32s3-elf-nm "$dir/induction_cooker.elf" > "$dir/symbols"
  for sym in tank_freq_step n21_acquire_step n21_thermal_add n21_thermal_mean ntc_channel_temp_c pwm_disable_all; do
    grep -E " [Tt] $sym$" "$dir/symbols"
  done
  if grep -E ' [Tt] pll_(update|disable|enable|update_loop)($|[.$])' "$dir/symbols"; then
    echo 'Unexpected legacy frequency loop' >&2; exit 1
  fi
  for sym in bench_control_tick n21_request_interlock_reset bench_application_permit n21_bench_start; do
    if grep -E " [Tt] $sym($|[.$])" "$dir/symbols"; then
      test "$mode" = BENCH
    else
      test "$mode" = INHIBITED
    fi
  done
  grep 'warning:' "$dir/build.log" || true
  (cd "$work" && shasum -a 256 "$mode/induction_cooker.bin")
done
echo 'Both native-21 images verified offline. No hardware release.'
