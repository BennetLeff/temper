// Compare the harness and placement records with two independent KiCad exports.
use std::{
    collections::{BTreeMap, BTreeSet},
    fs,
};

fn main() {
    let raw = fs::read_to_string("dump").unwrap();
    let mut bodies = BTreeMap::new();
    let mut pads = BTreeMap::new();
    for line in raw.lines() {
        let t: Vec<_> = line.split('\t').collect();
        match t[0] {
            "body" => {
                assert!(bodies.insert(t[1], (t[2], t[3], t[4])).is_none());
            }
            "pin" => {
                if let Some(prev) = pads.insert(t[1], t[2]) {
                    assert_eq!(prev, t[2]);
                }
            }
            _ => (),
        }
    }
    let xml = fs::read_to_string("xml-pins.tsv").unwrap();
    let pins: BTreeMap<_, _> = xml.lines().map(|l| l.split_once('\t').unwrap()).collect();
    let mut seen = BTreeSet::new();
    let placement = fs::read_to_string("bench-place.tsv").unwrap();
    for row in placement.lines() {
        let t: Vec<_> = row.split_whitespace().collect();
        let (x, y, d) = bodies[t[0]];
        let nm = |v: &str| (v.parse::<f64>().unwrap() * 1e6).round() as i64;
        assert_eq!(
            (x.parse().unwrap(), y.parse().unwrap()),
            (nm(t[1]), nm(t[2])),
            "{}",
            t[0]
        );
        assert_eq!(
            (d.parse::<f64>().unwrap() - t[3].parse::<f64>().unwrap()).rem_euclid(360.),
            0.
        );
        assert!(seen.insert(t[0]));
    }
    assert_eq!(seen.len(), 138);
    let mut contacts = BTreeSet::new();
    for row in include_str!("harness.tsv").lines().skip(1) {
        let t: Vec<_> = row.split('\t').collect();
        let [id, net, other, _] = t[..] else { panic!() };
        assert!(contacts.insert(id));
        assert_eq!(pins[id], net);
        if id.starts_with('J') {
            assert_eq!(pads[id], net);
        }
        if other.starts_with('K') {
            assert_eq!(pins[other], net);
        }
    }
    assert_eq!(contacts.len(), 23);
    let header = |n: &str| pins.keys().filter(|id| id.starts_with(n)).count();
    assert_eq!([header("J4."), header("J11."), header("J12.")], [16, 12, 8]);
    assert_eq!(
        [pins["J11.2"], pins["J11.7"], pins["J11.12"]],
        ["selv_gnd"; 3]
    );
    assert_eq!(pins["J12.5"], "field_ret");
    for i in 1..=12 {
        assert!(contacts.contains(format!("J11.{i}").as_str()));
    }
    for i in 1..=8 {
        assert!(contacts.contains(format!("J12.{i}").as_str()));
    }
    assert!(contacts.is_superset(&BTreeSet::from(["K1.2", "J13.1", "J14.1"])));
    assert!((38..=47).all(|i| !bodies.contains_key(format!("TP{i}").as_str())));
    println!("138 exact placements, 22 connector contacts and the off-board series link matched. No TP38–47.");
}
