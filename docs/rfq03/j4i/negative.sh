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
U100.3 v15_selv
U100.5 v3v3
U103.1 h_key_a
J11.4 h_key_a
U104.6 v3v3
U105.6 selv_gnd
U106.3 selv_gnd
U119.1 selv_gnd
U120.1 selv_gnd
U121.1 selv_gnd
U125.6 h_vcc
U127.6 h_vcc
U128.3 h_vcc
U133.3 h_vcc
U149.1 selv_gnd
U150.1 selv_gnd
U151.1 selv_gnd
U155.6 h_vcc
U157.6 h_vcc
U158.3 h_vcc
U163.3 h_vcc
U80.5 g_pass
U164.3 v3v3
U164.6 v3v3
U144.1 h_press_a
U145.2 h_press_b
U165.2 h_key_b
U166.1 h_key_a
R171.2 g_ready
C218.1 bias_hb_bad
U167.6 h_vcc
U168.6 h_vcc
U169.3 v3v3
U170.1 v3v3
U170.3 v3v3
U170.6 v3v3
U171.1 v3v3
U171.3 v3v3
U172.6 v3v3
U173.2 v3v3
U174.2 v3v3
U175.2 selv_gnd
U176.6 v3v3
U179.2 v3v3
U180.6 v3v3
U183.2 v3v3
U108.1 g_clear_a
U108.2 g_clear_b
U184.1 v3v3
U184.3 v3v3
U184.6 v3v3
J12.1 j4_drive
J12.2 v3v3
U185.1 v3v3
U185.2 v3v3
U186.1 v3v3
U186.2 v3v3
U167.6 h_a_live
U168.6 h_b_live
U187.1 h_vcc
U187.2 h_vcc
U188.1 h_vcc
U188.2 h_a_running
U189.1 h_vcc
U189.2 h_b_running
U104.1 bias_ls_bad
U104.3 bias_ha_bad
U104.6 bias_hb_bad
U105.1 bus_fault_iso
U105.3 ct_oc_pos
U105.6 ct_oc_neg
U190.1 selv_gnd
U190.14 hot5
U191.3 ct_ref_hi
U192.4 ct_ref_lo
U193.7 n_ha
U194.7 n_hb
U195.7 n_ls
END
mv good-pins xml-pins.tsv
cp build/default.net good-net
for net in g_ready g_inhibit g_pass g_clear_a g_clear_b i_second_b i_health i_status; do
    sed "s/(name \"$net\")/(name \"unexpected\")/" good-net >build/default.net
    reject 'Atopile pin'
done
mv good-net build/default.net
cp new.tsv good-parts
sed '/^U81[[:space:]]/s/1G32/1G08/' good-parts >new.tsv
reject 'resolved part U81'
mv good-parts new.tsv
./verify >/dev/null
echo 'Rejected 107 KiCad pin, 8 Atopile net and 1 resolved MPN mutations.'
