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
    assert_eq!(moved.len(), 8);
    #[cfg(j4h)]
    let additions = include_str!("../j4h/parts.tsv");
    #[cfg(not(j4h))]
    let additions = "";
    let mut design = Map::new();
    for row in include_str!("parts.tsv").lines().chain(additions.lines()) {
        assert!(design
            .insert(row.split_once('\t').unwrap().0, row)
            .is_none());
    }
    #[cfg(j4i)]
    {
        design.remove("C223").unwrap();
        let mut revised = Set::new();
        for row in include_str!("../j4i/parts.tsv").lines() {
            let id = row.split_once('\t').unwrap().0;
            assert!(revised.insert(id));
            design.insert(id, row);
        }
    }
    let mut parts = Map::new();
    for line in read("old.tsv")
        .lines()
        .chain(include_str!("../j4fowner/parts.tsv").lines())
        .chain(design.values().copied())
    {
        let cols: Vec<_> = line.split('\t').collect();
        let [r, mpn, fp, value, ref rest @ ..] = cols[..] else {
            panic!("bad part")
        };
        if cfg!(j4h) && matches!(r, "TP101" | "TP102" | "TP103") {
            continue;
        }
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
    #[cfg(j4h)]
    assert_eq!(
        expected
            .insert("U80.5".into(), "h_mask_ready".into())
            .as_deref(),
        Some("g_pass")
    );
    let (counts, nets) = if cfg!(j4i) {
        ((655, 2134), 389)
    } else if cfg!(j4h) {
        ((608, 1947), 357)
    } else {
        ((473, 1438), 273)
    };
    assert_eq!((parts.len(), expected.len()), counts);
    check("resolved part", &parts, &table("new.tsv"));
    let xml_parts = parts
        .into_iter()
        .map(|(r, v)| (r, v.rsplit_once('\t').unwrap().0.to_owned()))
        .collect();
    check("KiCad part", &xml_parts, &table("xml-parts.tsv"));
    check(
        "Atopile pin",
        &expected,
        &net::pins(&read("build/default.net"), &read("new.tsv"), nets),
    );
    #[cfg(j4h)]
    {
        // KiCad replaces single-pin aliases by explicit no-connect names.
        let mut n = 0;
        for row in design.values().copied() {
            let c: Vec<_> = row.split('\t').collect();
            for (idx, label) in c[4].split(',').enumerate() {
                let name = c[5 + idx];
                if (name.starts_with("h_") || name.starts_with("i_"))
                    && ["_nc", "_float", "_spent", "_nc_a"]
                        .iter()
                        .any(|x| name.ends_with(x))
                {
                    let p = idx + 1;
                    let pin = if label == "Q_N" { "~{Q}" } else { label };
                    let actual = format!("unconnected-({}-{}-Pad{})", c[0], pin, p);
                    assert_eq!(
                        expected.insert(format!("{}.{p}", c[0]), actual).as_deref(),
                        Some(name)
                    );
                    n += 1;
                }
            }
        }
        assert_eq!(n, if cfg!(j4i) { 22 } else { 14 });
    }
    check("KiCad pin", &expected, &table("xml-pins.tsv"));
    if cfg!(j4i) {
        println!(
            "I matched 655 parts, 389 nets, 2134 endpoints and 22 explicit NC pins. C223 removed."
        );
    } else if cfg!(j4h) {
        println!("H matched 608 parts, 357 nets, 1947 endpoints and 14 explicit NC pins. TP101-103 removed.");
    } else {
        println!("G matches frozen + F + 8 moves + 256 added pins. Both exports agree on 473 components, 273 nets, 1438 endpoints.");
    }
}
