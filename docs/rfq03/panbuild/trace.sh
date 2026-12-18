#!/bin/sh
# Run only after identifying the INHIBITED build. All addresses in this
# evidence are specific to the ELF in images.sha256.
set -eu
: "${work:?}"
dump(){
    xtensa-esp32s3-elf-objdump -d --disassemble="$1" induction_cooker.elf
}
grep -E 'movi.n[[:space:]]+a2, 2$' "$work/detect_pan_presence.dump"
grep -E 'bltui.*a10, 2,|call8.*<(profile_init_status|show_message_then_transition)>$' "$work/read_pan_or_stop.dump"
dump show_message_then_transition | grep -E 'call8.*<(pan_control_stop|power_set_level)>$'
for state in pan_det preheat no_pan heating;do
    dump "state_${state}_update" >"$work/state"
    grep -F "<state_${state}_update>:" "$work/state"
    if test "$state" = heating; then
        # Linear disassembly decodes two bytes of padding after a jump as
        # part of a three-byte instruction. Resume at the actual target of
        # both cooking-timer branches to inspect the next basic block.
        grep -E '(beqz|bnez.n).* 4200ae66 <state_heating_update\+0x72>$' "$work/state" >"$work/branches"
        test "$(wc -l <"$work/branches")" -eq 2
        cat "$work/branches"
        xtensa-esp32s3-elf-objdump -d --start-address=0x4200ae66 --stop-address=0x4200ae71 induction_cooker.elf >"$work/block"
    else
        cp "$work/state" "$work/block"
    fi
    grep -A1 'call8.*<read_pan_or_stop>$' "$work/block"
    case "$state" in
        preheat|heating) grep 'call8.*<pan_control_step>$' "$work/state";;
    esac
done
