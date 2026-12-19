// Compare both exports with the frozen design and the explicit F and G deltas.
#[path = "../j4fowner/base.rs"]
mod base;
#[path = "../j4fowner/net.rs"]
mod net;
use std::{
    collections::{BTreeMap as Map, BTreeSet as Set},
    fs,
};

fn read(path: &str) -> String {
    fs::read_to_string(path).unwrap()
}
fn check(kind: &str, expected: &Map<String, String>, actual: &Map<String, String>) {
    assert_eq!(expected.len(), actual.len(), "{kind} count");
    for (key, want) in expected {
        assert_eq!(actual.get(key), Some(want), "{kind} {key}");
    }
}
fn table(path: &str) -> Map<String, String> {
    let mut rows = Map::new();
    for line in read(path).lines() {
        let (key, value) = line.split_once('\t').unwrap();
        assert!(
            rows.insert(key.into(), value.into()).is_none(),
            "duplicate {key}"
        );
    }
    rows
}
fn main() {
    let mut expected = base::baseline();
    let mut moved = Set::new();
    for line in include_str!("moves.tsv").lines() {
        let cols: Vec<_> = line.split('\t').collect();
        let [pin, old, new] = cols[..] else {
            panic!("invalid move")
        };
        assert!(moved.insert(pin) && old != new);
        assert_eq!(
            expected.insert(pin.into(), new.into()).as_deref(),
            Some(old)
        );
    }
    assert_eq!(moved.len(), 7);
    let mut parts = Map::new();
    for line in read("old.tsv")
        .lines()
        .chain(include_str!("../j4fowner/parts.tsv").lines())
        .chain(include_str!("parts.tsv").lines())
    {
        let cols: Vec<_> = line.split('\t').collect();
        let [r, mpn, fp, value, ref rest @ ..] = cols[..] else {
            panic!("bad part")
        };
        assert!(parts
            .insert(r.to_owned(), format!("{mpn}\t{fp}\t{value}"))
            .is_none());
        if let Some((labels, nets)) = rest.split_first() {
            assert_eq!(labels.split(',').count(), nets.len());
            for (i, n) in nets.iter().enumerate() {
                assert!(expected
                    .insert(format!("{r}.{}", i + 1), n.to_string())
                    .is_none());
            }
        }
    }
    assert_eq!((parts.len(), expected.len()), (461, 1392));
    check("resolved part", &parts, &table("new.tsv"));
    let xml_parts = parts
        .into_iter()
        .map(|(r, v)| (r, v.rsplit_once('\t').unwrap().0.to_owned()))
        .collect();
    check("KiCad part", &xml_parts, &table("xml-parts.tsv"));
    check(
        "Atopile pin",
        &expected,
        &net::pins(&read("build/default.net"), &read("new.tsv"), 265),
    );
    check("KiCad pin", &expected, &table("xml-pins.tsv"));
    println!("G matches frozen + F + 7 moves + 210 added pins. Both exports agree on 461 components, 265 nets, 1392 endpoints.");
}
