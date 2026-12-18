#!/bin/sh
# This trace is valid only for the pinned U449 INHIBITED ELF.
set -eu
: "${work:?}"
dump() {
    xtensa-esp32s3-elf-objdump -d --disassemble="$1" induction_cooker.elf
}
dump power_service_pan_pulse_supported >"$work/support"
# The earlier inspection already checks the pulse function itself.
awk '/^[0-9a-f]+:/ {print; ops=ops " " $3}
     $3=="movi.n" && $4=="a2," && $5=="0" {zero=1}
     END {exit !(zero && ops==" entry movi.n retw.n")}' "$work/support"
dump pan_detect_has_inputs >"$work/query"
grep -F '<s_initialized>' "$work/query" >/dev/null
grep -F '<s_timer_handle>' "$work/query" >/dev/null
grep -F '<power_service_pan_pulse_supported>' "$work/query" >/dev/null
# Preserve every instruction, including both early returns and the call result.
awk '/^[0-9a-f]+:/ {print}' "$work/query"
dump state_pan_det_entry >"$work/entry"
grep -F '<pan_detect_has_inputs>' "$work/entry" >/dev/null
# On this exact image a zero result goes through the message helper and
# jumps to retw.n. Only the nonzero branch reaches power_set_level(5).
awk '/^4200ab80:/ {in_guard=1}
     in_guard && /^[0-9a-f]+:/ {print}
     /^4200abb8:/ {exit !in_guard}' "$work/entry"
grep -E '^4200ab85:.*bnez[[:space:]]+a10, 4200abb5 ' "$work/entry" >/dev/null
grep -E '^4200aba9:.*call8.*<show_message_then_transition>$' "$work/entry" >/dev/null
grep -E '^4200abb2:.*j[[:space:]]+4200abf5 ' "$work/entry" >/dev/null
grep -E '^4200abb5:.*movi[[:space:]]+a10, 5$' "$work/entry" >/dev/null
grep -E '^4200abb8:.*call8.*<power_set_level>$' "$work/entry" >/dev/null
grep -E '^4200abf5:.*retw.n' "$work/entry"
