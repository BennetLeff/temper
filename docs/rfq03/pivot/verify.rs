// Independent endpoint contract over the original owner export and nine named moves.
// Parts come from resolved attributes. Atopile aliases libsource MPNs by package.
mod logic;
#[path = "../j4fowner/net.rs"]
mod net;
use std::{collections::BTreeMap, fmt::Write, fs};
type Map = BTreeMap<String, String>;
fn read(file: &str) -> String {
    fs::read_to_string(file).unwrap()
}
fn table(file: &str) -> Map {
    let mut out = Map::new();
    for row in read(file).lines() {
        let (k, v) = row.split_once('\t').unwrap();
        assert!(
            out.insert(k.to_owned(), v.to_owned()).is_none(),
            "duplicate {k}"
        );
    }
    out
}
fn check(name: &str, expected: &Map, got: &Map) {
    assert_eq!(expected.len(), got.len(), "{name} count");
    for (k, v) in expected {
        assert_eq!(got.get(k), Some(v), "{name} {k}");
    }
}
fn main() {
    let mut pins = net::pins(&read("native-21/frozen/default.net"), &read("old.tsv"), 194);
    let mut parts = table("old.tsv");
    assert_eq!((parts.len(), pins.len()), (351, 1011));
    for line in include_str!("moves.tsv").lines() {
        let v: Vec<_> = line.split_whitespace().collect();
        assert_eq!(v.len(), 5);
        assert_ne!(v[1], v[2]);
        assert_eq!(pins.insert(v[0].into(), v[2].into()).as_deref(), Some(v[1]));
    }
    assert_eq!(include_str!("moves.tsv").lines().count(), 9);
    for row in include_str!("parts.tsv").lines() {
        let v: Vec<_> = row.split('\t').collect();
        assert_eq!(v[4].split(',').count(), v.len() - 5);
        assert!(parts.insert(v[0].to_owned(), v[1..4].join("\t")).is_none());
        for (i, n) in v[5..].iter().enumerate() {
            assert!(pins
                .insert(format!("{}.{}", v[0], i + 1), n.to_string())
                .is_none());
        }
    }
    assert_eq!((parts.len(), pins.len()), (397, 1169));
    check("resolved", &parts, &table("new.tsv"));
    let xml = table("xml-parts.tsv");
    for v in parts.values_mut() {
        v.truncate(v.rfind('\t').unwrap())
    }
    check("KiCad parts", &parts, &xml);
    let compiled = net::pins(&read("build/default.net"), &read("new.tsv"), 221);
    check("Atopile pin", &pins, &compiled);
    let actual = table("xml-pins.tsv");
    check("KiCad pin", &pins, &actual);
    let mut export = String::new();
    for (r, n) in compiled {
        writeln!(export, "{r}\t{n}").unwrap()
    }
    fs::write("pins.tsv", export).unwrap();
    println!("Atopile and KiCad matched 397 parts, 221 nets and 1169 pins. Nine moved, 158 added.");
    logic::run(&actual, &xml);
}
