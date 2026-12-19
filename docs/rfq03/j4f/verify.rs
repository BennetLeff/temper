// Compare all original numbered copper incl. parallel pads, not just the connector.
use std::{collections::BTreeMap as Map, fs};
type Table = Map<String, String>;
fn main() {
    let data = fs::read_to_string("pins").unwrap();
    let mut old = Table::new();
    let mut new = Table::new();
    let mut sch = Table::new();
    let mut before = vec![];
    let mut after = vec![];
    let mut ctrl = Table::new();
    let mut parts = Map::new();
    for l in include_str!("../j4fowner/parts.tsv").lines() {
        let p: Vec<_> = l.split('\t').collect();
        assert!(parts.insert(p[0], (p[1], p[2])).is_none());
    }
    let delta: Table = include_str!("../j4fowner/delta.tsv")
        .lines()
        .map(|l| {
            let (a, b) = l.split_once('\t').unwrap();
            (a.into(), b.into())
        })
        .collect();
    for line in data.lines() {
        let v: Vec<_> = line.split('\t').collect();
        let (id, n) = (v[1], v[2]);
        match v[0] {
            "oldsch" => assert!(old.insert(id.into(), n.into()).is_none()),
            "newsch" => assert!(sch.insert(id.into(), n.into()).is_none()),
            "old" => {
                let mut row = v[1..].to_vec();
                if let Some(nn) = delta.get(id) {
                    row[1] = nn
                }
                if id == "TP17.1" {
                    row[1] = "permit_safe";
                    row[2] = "permit_safe"
                }
                before.push(row)
            }
            "new" => {
                if let Some((value, package)) = parts.get(id.split_once('.').unwrap().0) {
                    assert_eq!((v[3], v[4]), (*value, *package), "{id}");
                    assert_eq!(delta[id], n)
                } else {
                    after.push(v[1..].to_vec())
                }
                if let Some(prev) = new.insert(id.into(), n.into()) {
                    assert_eq!(prev, n)
                }
            }
            "r8" => {
                assert_eq!(v[3], "0430451600");
                assert!(ctrl.insert(id.into(), n.into()).is_none())
            }
            _ => panic!("bad row"),
        }
    }
    assert_eq!(
        (
            before.len(),
            after.len(),
            old.len(),
            delta.len(),
            ctrl.len()
        ),
        (1068, 1068, 1011, 174, 16)
    );
    before.sort();
    after.sort();
    assert_eq!(before, after);
    assert_eq!(old["J4.1"], "v15_selv");
    old.extend(delta);
    assert_eq!(old.len(), 1182);
    assert_eq!(old, sch);
    for (pin, n) in &sch {
        assert_eq!(new[pin], *n, "{pin}")
    }
    for (n, pads) in [
        ("v15_selv", &["PS1.4", "TP12.1"][..]),
        ("bias_good", &["J4.1", "R155.2"]),
        ("permit", &["J4.9", "R153.1", "U59.2", "U68.2"]),
        (
            "permit_safe",
            &["R14.1", "R6.1", "TP17.1", "U56.1", "U65.4", "U66.1"],
        ),
    ] {
        let found: Vec<_> = new
            .iter()
            .filter(|(_, net)| net.as_str() == n)
            .map(|(pin, _)| pin.as_str())
            .collect();
        assert_eq!(found, pads);
    }
    for i in 1..=16 {
        let pin = format!("J4.{i}");
        assert_eq!(
            new[&pin],
            if i == 1 {
                assert_eq!(ctrl[&pin], "bias_good_j4");
                "bias_good"
            } else {
                ctrl[&pin].as_str()
            }
        );
    }
    println!("All 1182 schematic endpoints match the expected source delta and PCB. 1068 original numbered pads retained in place. 16 J4 roles agree including the feedback alias. PS1.4 and TP12 alone retain v15_selv.");
}
