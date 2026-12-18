#!/bin/sh
# Invoke in a disposable, already built INHIBITED image directory.
set -eu
: "${pan:?}" "${work:?}"
shasum -a256 --quiet -c "$pan/../lastbuild/images.sha256"
grep -Fqx '#define CONFIG_TEMPER_POWER_MODE_INHIBITED 1' config/sdkconfig.h
xtensa-esp32s3-elf-nm induction_cooker.elf >"$work/nm"
# Link evidence is specific to this ELF. A symbol omitted from a filtered
# report alone would not establish that its text section was discarded.
awk '
  /^Discarded input sections/ {discard=1}
  /^Linker script and memory map/ {discard=0}
  discard && $1 ~ /^[.]text[.]pan_detect_(set_timer|init)$/ {
      name=$1
      if (getline==1 && $1=="0x00000000" && $3=="esp-idf/main/libmain.a(pan_detect.c.obj)") {
          print "discarded",name
          ++d
      }
  }
  END {exit !(d==2)}
' induction_cooker.map
if grep -Eq ' [Tt] pan_detect_(init|set_timer)($|[.])' "$work/nm"; then exit 1; fi
for symbol in state_pan_det_update detect_pan_presence pan_detect_run power_service_pan_pulse; do
    grep -E " T $symbol$" "$work/nm"
    xtensa-esp32s3-elf-objdump -d --disassemble="$symbol" induction_cooker.elf >"$work/$symbol.dump"
done
grep -E ' b s_timer_handle$' "$work/nm"
grep -E 'call8.*<detect_pan_presence>' "$work/state_pan_det_update.dump"
grep -E 'l32r.*<s_timer_handle>' "$work/detect_pan_presence.dump"
grep -E 'call8.*<pan_detect_run>' "$work/detect_pan_presence.dump"
grep -E 'call8.*<power_service_pan_pulse>' "$work/pan_detect_run.dump"
awk '/^[0-9a-f]+:/ {print $0; code=code " " $3} $3=="movi.n" && $4=="a2," && $5==0 {zero=1}
     END {exit !(zero && code==" entry movi.n retw.n")}' "$work/power_service_pan_pulse.dump"
