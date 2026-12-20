// Three independent inputs: the hashed pivot, reviewed delta, and exports from
// both tools. Atopile uses aliases per footprint, so check resolved MPNs too.
#[path = "../j4fowner/net.rs"]
mod net;
use std::{collections::BTreeMap, fs};
type Table = BTreeMap<String, String>;
fn read(name: &str) -> String {
    fs::read_to_string(name).unwrap()
}
fn table(name: &str) -> Table {
    let mut entries = Table::new();
    for line in read(name).lines() {
        let (key, data) = line.split_once('\t').unwrap();
        assert!(
            entries.insert(key.into(), data.into()).is_none(),
            "duplicate {key}"
        );
    }
    entries
}
fn check(label: &str, expected: &Table, actual: &Table) {
    assert_eq!(expected.len(), actual.len(), "{label} count");
    for (key, data) in expected {
        assert_eq!(actual.get(key), Some(data), "{label} {key}");
    }
}
fn main() {
    let mut pins = table("../Temper-Discrete-Study/pins.tsv");
    let mut parts = table("../Temper-Discrete-Study/new.tsv");
    assert_eq!((parts.len(), pins.len()), (397, 1169));
    for row in include_str!("parts.tsv").lines() {
        let v: Vec<_> = row.split('\t').collect();
        assert_eq!(v[4].split(',').count(), v.len() - 5);
        assert!(parts.insert(v[0].into(), v[1..4].join("\t")).is_none());
        for (i, name) in v[5..].iter().enumerate() {
            assert!(pins
                .insert(format!("{}.{}", v[0], i + 1), name.to_string())
                .is_none());
        }
    }
    assert_eq!((parts.len(), pins.len()), (423, 1239));
    let new = read("new.tsv");
    check("resolved", &parts, &table("new.tsv"));
    let compiled = net::pins(&read("build/default.net"), &new, 236);
    check("Atopile pin", &pins, &compiled);
    for v in parts.values_mut() {
        v.truncate(v.rfind('\t').unwrap());
    }
    check("KiCad part", &parts, &table("xml-parts.tsv"));
    let export = table("xml-pins.tsv");
    check("KiCad pin", &pins, &export);
    // Prevent an edit to all three sources from silently adding a grant.
    for (net, nodes) in [
        ("obs_bus_present", "U72.1"),
        ("obs_diag_n", "R165.2 U71.14"),
        ("v15_selv", "F2.1 PS1.4"),
        ("obs_15", "C180.1 F2.2 U70.1"),
        (
            "obs_3v3",
            "C181.1 C182.1 C183.1 C189.1 R165.1 R169.2 U70.3 U71.12 U72.5",
        ),
        ("bridge_feed", "BR1.2"),
        ("bias_feed", "J3.1"),
        ("window", "R151.1 U55.6 U58.6"),
    ] {
        let got: Vec<_> = export
            .iter()
            .filter(|(_, n)| *n == net)
            .map(|(p, _)| p.as_str())
            .collect();
        assert_eq!(got.join(" "), nodes, "boundary {net}");
    }
    let mut out = String::new();
    for (pad, node) in compiled {
        out.push_str(&format!("{pad}\t{node}\n"));
    }
    fs::write("pins.tsv", out).unwrap();
    println!("Atopile and KiCad matched 423 parts, 236 nets and 1239 pins.");
    println!("All 397 prior parts and 1169 endpoints preserved. 26 parts and 70 pins added.");
    println!("BR1.2 and J3.1 open. No observer output drives WINDOW, PERMIT, J4 or either DIS.");
}
