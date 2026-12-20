// A frozen U790 inventory, explicit harness schedule and two independent exports.
#[path = "../j4fowner/net.rs"]
mod net;
use std::{
    collections::{BTreeMap, BTreeSet},
    fs,
};
type Table = BTreeMap<String, String>;
fn read(name: &str) -> String {
    fs::read_to_string(name).unwrap()
}
fn table(name: &str) -> Table {
    let mut rows = Table::new();
    for line in read(name).lines() {
        let (k, v) = line.split_once('\t').unwrap();
        assert!(rows.insert(k.into(), v.into()).is_none());
    }
    rows
}
fn equal(label: &str, expected: &Table, got: &Table) {
    assert_eq!(expected.len(), got.len(), "{label} count");
    for (k, v) in expected {
        assert_eq!(got.get(k), Some(v), "{label} {k}")
    }
}
fn main() {
    let mut parts = table("../Temper-Series-Study/new.tsv");
    let mut pins = table("../Temper-Series-Study/pins.tsv");
    assert_eq!((parts.len(), pins.len()), (456, 1343));
    for pin in ["U58.3", "U73.3", "U74.3"] {
        assert_eq!(
            pins.insert(pin.into(), "start_ok".into()).unwrap(),
            "power_ok"
        );
    }
    let mut seen = BTreeSet::new();
    for row in include_str!("parts.tsv").lines() {
        let v: Vec<_> = row.split('\t').collect();
        assert!(seen.insert(v[0]));
        assert_eq!(v[4].split(',').count(), v.len() - 5);
        let replacement = matches!(
            v[0],
            "PS1" | "PS2" | "D18" | "D19" | "Q10" | "Q11" | "R174" | "R181"
        );
        assert_eq!(
            parts.insert(v[0].into(), v[1..4].join("\t")).is_some(),
            replacement
        );
        for (i, n) in v[5..].iter().enumerate() {
            let prev = pins.insert(format!("{}.{}", v[0], i + 1), n.to_string());
            assert_eq!(prev.as_deref(), replacement.then_some(*n));
        }
    }
    assert_eq!((parts.len(), pins.len()), (483, 1426));
    equal("part", &parts, &table("new.tsv"));
    let mut compiled = net::pins(&read("build/default.net"), &read("new.tsv"), 277);
    // With two A and two B input names Atopile selects those common names.
    // Permit this exact bijection only, then check every endpoint against U790 + delta.
    for (alias, label) in [("a", "leg_a-driver_dis"), ("b", "leg_b-driver_dis")] {
        assert!(!compiled.values().any(|n| n == label));
        assert_eq!(compiled.values().filter(|n| n.as_str() == alias).count(), 5);
        for n in compiled.values_mut().filter(|n| n.as_str() == alias) {
            *n = label.into();
        }
    }
    equal("Atopile pin", &pins, &compiled);
    for v in parts.values_mut() {
        v.truncate(v.rfind('\t').unwrap())
    }
    equal("KiCad part", &parts, &table("xml-parts.tsv"));
    let native = table("xml-pins.tsv");
    equal("KiCad pin", &pins, &native);
    for (n, list) in [
        ("bridge_feed", "BR1.2 K2.2"),
        ("series_mid", "K1.2 K2.1"),
        ("l_filt", "C2.1 C3.1 J3.1 K1.1 L1.4 PS1.1 R67.1"),
        ("tco_l", "J3.2 PS2.1"),
        ("window", "R151.1 U55.6 U58.6"),
        ("power_ok", "U57.2 U84.6 U89.1"),
        ("start_ok", "U58.3 U73.3 U74.3 U84.4"),
        ("field_bad", "R188.2 U82.4 U83.1 U83.2"),
        ("ct_sense_mon", "D4.2 D5.1 R42.2 R47.1 U10.3 U11.4 U12.3"),
        ("ct_s1", "C42.1 R39.1 R42.1 R193.1 T1.3"),
        ("ct_post", "R193.2 D20.2 D21.1 U85.3 U86.4"),
        ("ct_mon", "R47.2 J4.14"),
        ("ct_clean", "U89.5 U84.3"),
        ("ct_trip_n", "U88.4 U89.6"),
        ("bias_ha-en", "R127.1 R62.2 U41.4"),
        ("bias_hb-en", "R128.2 R129.1 U42.4"),
        ("coil_clear_a", "U73.4 U75.6"),
        ("coil_clear_b", "U74.4 U76.6"),
        ("clear_n", "U58.4 U54.6 U61.6"),
        (
            "field_24",
            "D18.1 D19.1 K1.3 K1.5 K2.3 K2.5 R173.1 R180.1 R185.1 R187.1",
        ),
        (
            "field_ret",
            "Q10.2 Q11.2 R174.2 R181.2 U79.2 U80.2 R186.2 U81.3",
        ),
        ("obs_bus_present", "R184.1 U72.1"),
        ("open_a_n", "R176.2 U79.4"),
        ("open_b_n", "R183.2 U80.4"),
        ("bus_fault", "J4.10 U13.4 U51.6"),
        ("local_ok", "U51.4 U58.1 U73.1 U74.1"),
        ("fire_a", "R171.1 U75.1"),
        ("fire_b", "R178.1 U76.1"),
        ("hold_a", "R170.1 U73.6"),
        ("hold_b", "R177.1 U74.6"),
    ] {
        let got: BTreeSet<_> = native
            .iter()
            .filter(|(_, v)| *v == n)
            .map(|(k, _)| k.as_str())
            .collect();
        assert_eq!(got, list.split_whitespace().collect(), "{n}");
    }
    // Guard the analog interpretation against divider, return or receiver changes.
    for (p, n) in [
        ("U4.2", "vsense_in"),
        ("U4.4", "ocp_kelvin_p"),
        ("U4.6", "vbus_n"),
        ("U4.7", "vbus_p"),
        ("U71.6", "obs_in"),
        ("U71.7", "hv_ret"),
        ("U71.10", "obs_n"),
        ("U71.11", "obs_p"),
        ("U71.14", "obs_diag_n"),
        ("R30.2", "ocp_kelvin_p"),
        ("R5.4", "hv_ret"),
        ("J7.1", "rect_p"),
        ("J8.1", "bus_p"),
        ("J9.1", "rect_n"),
        ("J10.1", "hv_ret"),
    ] {
        assert_eq!(native[p], n);
    }
    let mut out = String::new();
    for (p, n) in compiled {
        out.push_str(&format!("{p}\t{n}\n"));
    }
    fs::write("pins.tsv", out).unwrap();
    println!("483 parts including 2 external contactors, 277 nets and 1426 pins matched.");
    println!("8 replacements with original nets, 27 additions and 3 moved inputs.");
    println!(
        "Field and CT veto reach U54, U61, U75 and U76. WINDOW, HOLD and FIRE have no drivers."
    );
}
