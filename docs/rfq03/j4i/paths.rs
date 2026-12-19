// Read both KiCad exports independently. A logical harness contract is not
// a test of connectors, propagation, isolation, power-up or voltage levels.
use std::{collections::BTreeMap, fs, path::Path};
type Table = BTreeMap<String, String>;
fn read(dir: &str, name: &str) -> Table {
    let mut t = Table::new();
    for row in fs::read_to_string(Path::new(dir).join(name))
        .unwrap()
        .lines()
    {
        let mut v = row.split('\t');
        assert!(t
            .insert(v.next().unwrap().into(), v.next().unwrap().into())
            .is_none());
    }
    t
}
fn net(t: &Table, name: &str, list: &str) {
    let mut pins = list.split_whitespace().collect::<Vec<_>>();
    pins.sort_unstable();
    let actual = t
        .iter()
        .filter(|(_, v)| *v == name)
        .map(|(k, _)| k.as_str())
        .collect::<Vec<_>>();
    assert_eq!(actual, pins, "fanout of {name}");
}
fn main() {
    let args = std::env::args().collect::<Vec<_>>();
    let [_, power, controller] = args.as_slice() else {
        panic!("pass both export directories")
    };
    let p = read(power, "xml-pins.tsv");
    let c = read(controller, "xml-pins.tsv");
    let a = read(power, "xml-parts.tsv");
    let b = read(controller, "xml-parts.tsv");
    assert_eq!(
        (p.len(), c.len(), a.len(), b.len()),
        if cfg!(j4j) {
            (2249, 1147, 677, 369)
        } else {
            (2249, 1078, 677, 351)
        }
    );
    let order="bias_good selv_gnd v3v3 selv_gnd pwm_ha pwm_la pwm_hb pwm_lb permit bus_fault vbus_p vbus_n ct_zc ct_mon selv_gnd line_zc";
    for (k, n) in order.split_whitespace().enumerate() {
        let pin = format!("J4.{}", k + 1);
        assert_eq!(p[&pin], n, "power {pin}");
        assert_eq!(
            c[&pin],
            if k == 0 { "bias_good_j4" } else { n },
            "controller {pin}"
        );
    }
    assert_eq!(p["U56.4"], "j4_drive");
    assert_eq!(p["R154.1"], "j4_drive");
    net(&p, "j4_mid", "R154.2 R155.1");
    net(&p, "bias_good", "R155.2 J4.1");
    net(&c, "bias_good_j4", "J4.1 R124.1");
    net(&c, "BIAS_GOOD_RB", "R124.2 C97.1 R123.1 U4.28");
    for (k, n) in ["h_feed_a", "h_key_a", "h_feed_b", "h_key_b"]
        .iter()
        .enumerate()
    {
        assert_eq!(p[&format!("J11.{}", k + 1)], *n);
    }
    assert_eq!(a["J12"], "B2B-XH-A(LF)(SN)");
    assert_eq!(a["J12"], b["J16"]);
    assert_eq!(b["U53"], "SN74LVC1G17DBVR");
    assert_eq!(b["U8"], "TCA9555PWR");
    assert_eq!(p["J12.2"], "selv_gnd");
    assert_eq!(c["J16.2"], "selv_gnd");
    net(&p, "i_armed", "U184.4 R181.1");
    net(&p, "i_status", "R181.2 J12.1");
    net(
        &c,
        "arm_status",
        if cfg!(j4j) {
            "J16.1 R160.1 R161.1 U53.2 U54.2 U61.2"
        } else {
            "J16.1 R160.1 R161.1 U53.2"
        },
    );
    net(&c, "arm_local", "U53.4 R162.1");
    net(&c, "p03", "R162.2 R163.1 U8.7");
    println!("All 16 revised J4 positions matched. J11 local. Separate ARMED through J12/J16 to U8.7 and grant through J4.1 to U4.28.");
    // The pairs share the actual sense input and supplies. Check the two
    // output nodes are distinct and feed the correct downstream branches.
    for (old, new, one, two) in [
        (9, 190, "U13.1", "U105.1"),
        (10, 191, "U13.3", "U105.3"),
        (11, 192, "U13.6", "U105.6"),
        (32, 193, "U25.1", "U104.1"),
        (33, 194, "U25.3", "U104.3"),
        (34, 195, "U25.6", "U104.6"),
    ] {
        let iso = old == 9 || old >= 32;
        let pin = |u: i32, k: i32| &p[&format!("U{u}.{k}")];
        let mpn = if iso { "ISO7710DWR" } else { "TLV3201AIDBVR" };
        for u in [old, new] {
            assert_eq!(a[&format!("U{u}")], mpn);
        }
        let common: &[i32] = if iso {
            &[1, 3, 4, 7, 9, 14, 16]
        } else {
            &[2, 3, 4, 5]
        };
        for &k in common {
            assert_eq!(pin(old, k), pin(new, k), "U{new}.{k}");
        }
        let out = if iso { 13 } else { 1 };
        assert_ne!(pin(old, out), pin(new, out));
        assert_eq!(pin(old, out), &p[one]);
        net(&p, pin(new, out), &format!("U{new}.{out} {two}"));
    }
    println!("Six receiver pairs share sense inputs and have distinct output nets. Original J4 remains incompatible.");
}
