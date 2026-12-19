#!/bin/sh
# Only mutate temporary exports. Require the exact failing check.
set -eu
reject() {
    if ./verify > failure 2>&1; then echo "Accepted $1" >&2; exit 1; fi
    grep -Fq "$1" failure || { head failure >&2; exit 1; }
}
cp xml-pins.tsv good-pins
while read -r pin net; do
    awk -F '\t' -v p="$pin" -v n="$net" 'BEGIN{OFS=FS} $1==p{$2=n} {print}' good-pins >xml-pins.tsv
    reject "KiCad pin $pin"
done <<'END'
U1.1 pwm_ha
U1.2 pwm_la
U2.1 pwm_hb
U2.2 pwm_lb
U1.5 leg_a-raw_dis
U2.5 leg_b-raw_dis
U65.1 j4_arm
U79.3 g_a_nc
U80.5 g_b_nc
U77.1 v3v3
U78.3 v3v3
U90.2 leg_b-driver_dis
U91.2 leg_a-driver_dis
U93.6 v3v3
U96.3 v3v3
U97.3 v3v3
U96.6 v3v3
U97.6 v3v3
U77.6 j4_por
U78.6 j4_por
U78.1 g_ok_a
U78.3 g_ok_b
U56.2 v3v3
U98.1 selv_gnd
U98.3 selv_gnd
U98.6 selv_gnd
U99.3 v3v3
U99.6 v3v3
J4.1 v15_selv
END
mv good-pins xml-pins.tsv
cp build/default.net good-net
for net in g_ready g_inhibit g_pass g_clear_a g_clear_b; do
    sed "s/(name \"$net\")/(name \"unexpected\")/" good-net >build/default.net
    reject 'Atopile pin'
done
mv good-net build/default.net
cp new.tsv good-parts
sed '/^U81[[:space:]]/s/1G32/1G08/' good-parts >new.tsv
reject 'resolved part U81'
mv good-parts new.tsv
./verify >/dev/null
echo 'Rejected 29 KiCad pin, 5 Atopile net and 1 resolved MPN mutations.'
