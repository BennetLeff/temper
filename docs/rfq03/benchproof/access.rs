// Audit access at the receiving endpoint, including schematic-to-PCB agreement.
// A pad on an assembled part is not a dedicated test point.
use std::{collections::BTreeMap, fs};
fn main() {
    let placed = fs::read_to_string("placed").unwrap();
    let xml = fs::read_to_string("xml-pins.tsv").unwrap();
    let pins: BTreeMap<_, _> = xml.lines().map(|t| t.split_once('\t').unwrap()).collect();
    let mut pads = BTreeMap::new();
    let mut taps: BTreeMap<&str, Vec<&str>> = BTreeMap::new();
    for row in placed.lines().filter(|r| r.starts_with("P ")) {
        let t: Vec<_> = row.split_whitespace().collect();
        if t[2].starts_with("TP") || t[2].starts_with('J') {
            taps.entry(t[1]).or_default().push(t[2]);
        }
        pads.insert(t[2], t);
    }
    println!("group\tnet\tendpoint\tside\tx_mm\ty_mm\tconnector_or_TP_on_same_net");
    for (group, items) in [
        ("command", "U58.6 U55.6 U73.6 U75.1 U74.6 U76.1"),
        ("latch", "U75.5 U76.5 U54.5 U54.2 U55.4"),
        ("monitor", "U88.6 U79.4 U80.4 U72.1"),
        ("after_10k", "J11.8 J11.9 J11.10 J11.11"),
        ("power", "U57.2 U51.4 U83.4 U84.3 U84.4 U71.12 U71.14"),
        ("bus", "U4.7 U4.6 U71.11 U71.10"),
        ("permit", "U59.2 U56.4 J4.1"),
        ("raw", "U62.1 U63.1 U64.1 U65.1"),
        ("masked", "U1.1 U1.2 U2.1 U2.2"),
        ("disable", "U1.5 U2.5"),
    ] {
        for pin in items.split_whitespace() {
            let t = &pads[pin];
            assert_eq!(pins[pin], t[1]);
            let ports = taps.get(t[1]).map_or("-".into(), |p| p.join(","));
            println!(
                "{group}\t{}\t{pin}\t{}\t{}\t{}\t{ports}",
                t[1], t[3], t[4], t[5]
            );
        }
    }
    for (pin, tp) in [("U1.1", "TP14.1"), ("U1.2", "TP15.1"), ("U2.1", "TP16.1")] {
        assert_eq!(taps[pins[pin]], vec![tp]);
    }
    for pin in ["U2.2", "U1.5", "U2.5", "U71.14", "U71.10", "U71.11"] {
        assert!(!taps.contains_key(pins[pin]));
    }
}
