#!/bin/sh
# Offline rerun of the sourcing checks. Needs rustc, unzip, shasum. Exits non-zero on any failure.
# usage: sh check.sh            check committed files
#        sh check.sh --update   regenerate rot.tsv and corrected/ first
set -eu
cd "$(dirname "$0")"
rfq=../..
bom=$rfq/benchparts/assembly/Full-BOM.csv
cpl=$rfq/benchparts/assembly/Full-CPL.csv
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
fail() { echo "CHECK FAILED: $1" >&2; exit 1; }

echo "== board"
unzip -p $rfq/benchio/Temper-Bench1-IO-Study.zip Temper-Bench1-IO-Study/section.kicad_pcb > "$t/board.kicad_pcb"
sha=$(shasum -a 256 "$t/board.kicad_pcb" | cut -d' ' -f1)
[ "$sha" = e1096a6371bdfbc2eec64a367dad9796b9e3469f42f9ab0b9ce8e3aa52119780 ] || fail "board SHA-256 $sha"

echo "== tests"
rustc --edition 2021 -D warnings --test override.rs -o "$t/test"
"$t/test" -q
rustc --edition 2021 -D warnings -O override.rs -o "$t/override"
rustc --edition 2021 -D warnings -O rot.rs -o "$t/rot"

echo "== rotations from board pads and supplier pad records"
"$t/rot" "$t/board.kicad_pcb" pads.tsv sites.tsv variants.tsv > "$t/rot.tsv"
[ "${1:-}" = --update ] && cp "$t/rot.tsv" rot.tsv
diff rot.tsv "$t/rot.tsv" || fail "rot.tsv is stale"
# Negative control: a wrong offset must be caught by the pads.
awk -F'\t' -v OFS='\t' '$1=="u71"&&$2=="q1"{$7=90} {print}' variants.tsv > "$t/bad.tsv"
if "$t/rot" "$t/board.kicad_pcb" pads.tsv sites.tsv "$t/bad.tsv" > /dev/null 2>&1; then fail "rot accepted a 180-degree error"; fi

echo "== command line on the archived BOM/CPL"
if "$t/override" verify --bom $bom --cpl $cpl 2> "$t/err"; then fail "archived BOM with 0.25 W gate resistors passed"; fi
grep -q 'under-rated' "$t/err" || fail "archived BOM failed for another reason: $(cat "$t/err")"
make() { # name u71 buffer
  "$t/override" apply --bom $bom --cpl $cpl --choose u71=$2 --choose buffer=$3 --choose gate=crcw1 \
    --out-bom "$t/$1-BOM.csv" --out-cpl "$t/$1-CPL.csv" > /dev/null
  "$t/override" verify --bom "$t/$1-BOM.csv" --cpl "$t/$1-CPL.csv" > /dev/null
}
make preferred dwer dbvr
make fallback q1 dbvt
[ "${1:-}" = --update ] && { mkdir -p corrected; cp "$t"/preferred-*.csv "$t"/fallback-*.csv corrected/; }
for f in preferred-BOM preferred-CPL fallback-BOM fallback-CPL; do
  diff corrected/$f.csv "$t/$f.csv" || fail "corrected/$f.csv is stale"
done
for bad in bias=R24C2T25-R ct=CST3015-200ED buffer=C19829662 gate=old; do
  if "$t/override" apply --bom $bom --cpl $cpl --choose u71=dwer --choose buffer=dbvr --choose gate=crcw1 \
       --choose $bad --out-bom "$t/x.csv" --out-cpl "$t/y.csv" 2> /dev/null; then fail "accepted $bad"; fi
done
[ ! -e "$t/x.csv" ] && [ ! -e "$t/y.csv" ] || fail "a refused run wrote output"

echo "== stock table arithmetic"
tr '",\r' '\n\n\n' < $bom > "$t/designators"
grep -v '^#' stock.tsv | tail -n +2 > "$t/stock"
tab=$(printf '\t')
while IFS="$tab" read -r line refs mpn class need confirmed _ status _; do
  n=0
  for d in $refs; do
    n=$((n + 1))
    # J1 and F1 are hand-fitted; the F1 cartridge and J1 are not rows of the SMT BOM.
    case $d in J1|F1) ;; *) grep -qx "$d" "$t/designators" || fail "$line: $d not in BOM" ;; esac
  done
  base=$((5 * n)); tenth=$(((base + 9) / 10))
  case $class in
    chip) spare=$((tenth > 10 ? tenth : 10)) ;;
    part) spare=$((tenth > 2 ? tenth : 2)) ;;
    fuse) spare=5 ;;
    *) fail "$line: class $class" ;;
  esac
  [ "$need" -eq $((base + spare)) ] || fail "$line $mpn: need $need, expected $((base + spare))"
  if [ "$confirmed" = - ]; then want=NOT-CHECKED
  elif [ "$confirmed" -ge "$need" ]; then want=OK
  else want=SHORT; fi
  [ "$status" = "$want" ] || fail "$line $mpn: status $status, expected $want"
done < "$t/stock"
awk -F'\t' '$8!="OK"{printf "  open: %s %s (%s)\n",$1,$3,$8}' "$t/stock"

echo "== gate resistor power (inputs: 661 nC, 60 kHz; 0.75 W to 70 C, zero at 155 C)"
awk 'BEGIN {
  p15 = 661e-9*15*60e3; p17 = 661e-9*17*60e3        # whole gate-loop power, upper bound for one resistor
  d100 = 0.75*(155-100)/85
  printf "  all gate power %.2f-%.2f W; rating at 100 C %.3f W; 0.27 W allowed to %.0f C\n", p15, p17, d100, 155-0.27*85/0.75
  exit !(0.27 < d100 && p17 < 0.75*(155-75)/85)
}' || fail "gate resistor derating"
echo "ALL CHECKS PASSED (open sourcing lines above are not failures)"
