// Compare compiler terminals, native schematic XML and post-refill board pads.
use std::{
    collections::{BTreeMap as Map, BTreeSet},
    fs,
};
type Table = Map<String, String>;
fn load(name: &str) -> String {
    fs::read_to_string(name).unwrap()
}
fn table(text: &str) -> Table {
    let mut data = Map::new();
    for line in text.lines() {
        let (k, v) = line.split_once('\t').unwrap();
        assert!(data.insert(k.to_string(), v.to_string()).is_none());
    }
    data
}
fn check(label: &str, expected: &Table, actual: &Table) {
    assert_eq!(actual.len(), expected.len(), "{label} count");
    for (k, v) in expected {
        assert_eq!(actual.get(k), Some(v), "{label} {k}");
    }
}
fn pins(src: &str) -> Table {
    let mut next = "";
    let mut names = BTreeSet::new();
    let mut out = Table::new();
    for row in src.lines().map(str::trim) {
        let cols: Vec<_> = row.split('"').collect();
        if row.starts_with("(net (code ") {
            next = cols[3];
            assert!(names.insert(next));
        }
        if row.starts_with("(node (ref ") {
            assert!(out
                .insert(format!("{}.{}", cols[1], cols[3]), next.to_string())
                .is_none());
        }
    }
    assert_eq!(names.len(), 194);
    assert_eq!(out.len(), 1011);
    out
}
fn main() {
    let root = load("baseline.tsv");
    let expected = pins(&root);
    let parts = table(&load("compiled.tsv"));
    assert_eq!(parts.len(), 351);
    assert_eq!(parts["PS2"], "MPM-30-24\tConverter_ACDC:MPM30_ReviewOnly");
    let schem = table(&load("xml-pins.tsv"));
    check("KiCad pin", &expected, &schem);
    check("KiCad part", &parts, &table(&load("xml-parts.tsv")));
    let mut board = Table::new();
    let mut pads = Table::new();
    let mut pos = Map::new();
    let mut connections = 0;
    let mut special = vec![];
    let dump = load("dump");
    assert!(dump.starts_with("unconnected 0\n"));
    for line in dump.lines() {
        let f: Vec<_> = line.split('\t').collect();
        match f[0] {
            "body" => {
                assert!(board.insert(f[1].to_string(), f[5..].join("\t")).is_none());
                pos.insert(
                    f[1],
                    (f[2].parse::<i64>().unwrap(), f[3].parse::<i64>().unwrap()),
                );
            }
            "pin" => {
                if f[1].starts_with("PS2.") {
                    special.push(line);
                }
                if f[1] == "PS2." {
                    continue;
                }
                if let Some(prior) = pads.insert(f[1].to_string(), f[2].to_string()) {
                    assert_eq!(prior, f[2]);
                }
                connections += 1;
            }
            _ => {}
        }
    }
    assert_eq!(board.len(), 398);
    for (k, v) in &parts {
        assert_eq!(board.get(k), Some(v), "Board part {k}");
    }
    for (k, v) in &expected {
        assert_eq!(pads.get(k), Some(v), "Board pin {k}");
    }
    assert!(pads
        .keys()
        .filter(|k| !expected.contains_key(*k))
        .all(|k| k.starts_with("TP")));
    assert_eq!(pads.len(), expected.len() + 37);
    for (name, x, y) in [
        ("J7", 119., 24.75),
        ("J8", 132., 24.75),
        ("J9", 122., 6.5),
        ("J10", 135., 6.5),
        ("R22", 158., 42.5),
        ("R23", 168., 42.5),
        ("R24", 178., 42.5),
        ("R25", 188., 42.5),
        ("PS2", 146.25, 5.75),
    ] {
        assert_eq!(pos[name], ((x * 1e6) as i64, (y * 1e6) as i64));
    }
    special.sort();
    assert_eq!(special.join("\n"), include_str!("supply.tsv").trim_end());
    println!("351 resolved parts, 194 nets, 1011 terminals matched native XML and board. 398 footprints, {connections} numbered pads, 37 additional test nodes. Zero opens.");
    println!("J7–J10 retain 13 mm link pitch. PS2 has four named pads and an unassigned mechanical reservation.");
}
