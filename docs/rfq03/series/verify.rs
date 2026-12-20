// A frozen U781 inventory, explicit harness schedule and two independent exports.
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
    let mut parts = table("../Temper-Observer-Study/new.tsv");
    let mut pins = table("../Temper-Observer-Study/pins.tsv");
    assert_eq!((parts.len(), pins.len()), (423, 1239));
    assert_eq!(
        pins.insert("J3.1".into(), "l_filt".into()).as_deref(),
        Some("bias_feed")
    );
    for row in include_str!("parts.tsv").lines() {
        let v: Vec<_> = row.split('\t').collect();
        assert_eq!(v[4].split(',').count(), v.len() - 5);
        assert!(parts.insert(v[0].into(), v[1..4].join("\t")).is_none());
        for (i, n) in v[5..].iter().enumerate() {
            assert!(pins
                .insert(format!("{}.{}", v[0], i + 1), n.to_string())
                .is_none());
        }
    }
    assert_eq!((parts.len(), pins.len()), (456, 1343));
    equal("part", &parts, &table("new.tsv"));
    let compiled = net::pins(&read("build/default.net"), &read("new.tsv"), 262);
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
        ("field_24", "D18.1 D19.1 K1.3 K1.5 K2.3 K2.5 R173.1 R180.1"),
        ("field_ret", "Q10.2 Q11.2 R174.2 R181.2 U79.2 U80.2"),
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
    println!("456 parts including 2 off-board contactors, 262 nets, 1343 pins matched.");
    println!("All 423 prior parts retained. J3.1 returns to filtered line, 104 endpoints added.");
    println!("K1 and K2 break only BR1.2. WINDOW, HOLD and FIRE remain pulled low.");
    println!("No sequencer, field supply or independent current-off detector installed.");
}
