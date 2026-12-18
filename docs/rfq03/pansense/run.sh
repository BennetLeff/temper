#!/bin/sh
set -eu
: "${trial:?}" "${work:?}" "${here:?}" "${root:?}"
shasum -a256 --quiet -c "$here/history/inputs.sha256" "$here/j4hold/firmware.sha256"
(cd "$root/worktrees/fw-unified"; shasum -a256 --quiet -c "$trial/data.sha256")
for kind in points runs; do
    test "$(wc -l <"$root/worktrees/fw-unified/docs/research/mit-product-design/readiness/power/coil-$kind.csv")" -eq 1
done
awk -F '\t' '$4=="ct_zc" || $4=="CT_ZC_MCU"' "$here/interface/endpoints.tsv" | cmp - "$trial/pins.tsv"
grep -Eq '^#define CTRL_GPIO_CT_ZC_MCU +38 ' components/hal/include/controller_pins.h
grep -Eq '^#define N21_GPIO_CT_ZC +CTRL_GPIO_CT_ZC_MCU$' components/power/include/n21_pins.h
p=components/power
grep -Fq '[C0_CTZC] = {0, N21_GPIO_CT_ZC, false, false}' "$p/n21_hw_esp32.c"
grep -Fq 'phase_valid = r->phi_n >= 4u' "$p/n21_binding.c"
grep -Fq 'N21_FAULT_CT_ZC_STALE' "$p/n21_binding.c"
# Use the exact two capture log definitions, ISR, read window and phase decoder.
sed -n '/^#define CAP_EDGES /,/^enum { C0_HA,/p' "$p/n21_hw_esp32.c" >"$work/types.inc"
sed -n -e '/^static bool IRAM_ATTR on_cap(/,/^}/p' -e '/^static void cap_window(/,/^}/p' \
    -e '/^static uint32_t phase_from(/,/^}/p' -e '/^static bool hw_read_ct_zc(/,/^}/p' \
    "$p/n21_hw_esp32.c" >"$work/native.inc"
sed -n '/^        uint32_t zc = 0;/,/^            phi_valid = true;/p' "$p/n21_binding.c" >"$work/receipt.inc"
grep -Fq 'observed - zt > b->cfg.ct_zc_max_age_us' "$work/receipt.inc"
cc -std=c11 -Wall -Wextra -Werror -O2 -UNDEBUG -fsanitize=address,undefined -fno-sanitize-recover=all \
   -I"$work" -I"$p/include" -Icomponents/hal/include -I. "$trial/probe.c" \
   "$p/n21_signal.c" "$p/input_limits.c" "$p/blower_aux.c" "$p/fullbridge_adapter.c" "$p/burst_scheduler.c" -lm -o "$work/probe"
"$work/probe" >"$work/out"
cat "$work/out"
cmp "$trial/results.tsv" "$work/out"
