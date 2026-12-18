//! Excellon drill-edge to SMD copper separation. All dimensions in nm.
use std::{
    collections::{BTreeMap, BTreeSet},
    fs,
};
type Point = (i64, i64);
struct Land<'a> {
    id: &'a str,
    net: &'a str,
    face: &'a str,
    at: Point,
    size: Point,
    radius: i64,
}
impl Land<'_> {
    // Integer squared distances for decisions, floating point for display only.
    fn gap(&self, (x, y): Point) -> (i64, i64) {
        let r = 2 * self.radius;
        assert!(r >= 0 && r <= self.size.0.min(self.size.1));
        let dx = (2 * (x - self.at.0).abs() - self.size.0 + r).max(0);
        let dy = (2 * (y - self.at.1).abs() - self.size.1 + r).max(0);
        (dx * dx + dy * dy, r + 300000)
    }
}

fn main() {
    let mut control = BTreeSet::new();
    let mut old_holes = BTreeMap::new();
    println!("board\tnet\tx_nm\ty_nm\tface\tland\tpad_net\tgap_mm\tclass");
    for (name, dir) in [
        ("revised", "prior-holes"),
        ("refined", "hole-check"),
        ("complete", "last-holes"),
    ] {
        let data = fs::read_to_string(format!("{dir}/trial.nm")).unwrap();
        let mut pads = Vec::new();
        let mut points = BTreeMap::new();
        let export = fs::read_to_string(format!("{dir}/export.nm")).unwrap();
        for s in export.lines() {
            let (x, y) = s.split_once('\t').unwrap();
            assert!(points
                .insert((x.parse::<i64>().unwrap(), y.parse::<i64>().unwrap()), "")
                .is_none());
        }
        for line in data.lines() {
            let p: Vec<_> = line.split('\t').collect();
            let n = |i: usize| p[i].parse::<i64>().unwrap();
            let at = (n(2), n(3));
            match p[0] {
                "smd" => pads.push(Land {
                    id: p[8],
                    net: p[1],
                    face: p[7],
                    at,
                    size: (n(4), n(5)),
                    radius: n(6),
                }),
                "hole" => {
                    let mut hits = points
                        .iter_mut()
                        .filter(|((x, y), _)| (at.0 - x).abs() <= 500 && (at.1 - y).abs() <= 500);
                    let (_, net) = hits.next().unwrap();
                    assert!(hits.next().is_none() && net.is_empty());
                    *net = p[1];
                }
                "contact" => (),
                _ => panic!(),
            }
        }
        assert_eq!((points.len(), pads.len()), (1328, 999));
        let mut contacts = 0;
        let mut close = BTreeSet::new();
        let mut full = BTreeMap::new();
        for (&(x, y), &net) in &points {
            assert!(!net.is_empty());
            full.insert((x, y), net.to_owned());
            for land in &pads {
                let (d, r) = land.gap((x, y));
                let category = if d <= r * r {
                    contacts += 1;
                    assert_eq!(land.net, net);
                    continue;
                } else if d <= (r + 100000).pow(2) {
                    "through_50um"
                } else if d <= (r + 200000).pow(2) {
                    "through_100um"
                } else if land.id == "U50.7" && (x, y) == (106180000, 40970000) {
                    "relocated"
                } else {
                    continue;
                };
                if category != "relocated" {
                    assert!(close.insert((x, y, land.id.to_owned(), d, r)));
                }
                let gap = ((d as f64).sqrt() - r as f64) / 2e6;
                println!(
                    "{name}\t{net}\t{x}\t{y}\t{}\t{}\t{}\t{gap:.9}\t{category}",
                    land.face, land.id, land.net
                );
            }
        }
        eprintln!(
            "{name} {contacts} contacts and {} other pairs within 100 um",
            close.len()
        );
        if name == "revised" {
            control = close;
            old_holes = full;
        } else {
            assert_eq!(close, control);
            assert_eq!(old_holes, full);
        }
        if name != "complete" {
            let changes = fs::read_to_string(if name == "revised" {
                "edits.tsv"
            } else {
                "path.tsv"
            })
            .unwrap();
            let mut count = 0;
            for line in changes.lines().filter(|line| line.starts_with("move\t")) {
                let p: Vec<_> = line.split('\t').collect();
                let n = |i: usize| p[i].parse::<i64>().unwrap();
                let net = old_holes.remove(&(n(3), n(4))).unwrap();
                assert_eq!(net, p[1]);
                assert!(old_holes.insert((n(5), n(6)), net).is_none());
                count += 1;
            }
            assert_eq!(count, if name == "revised" { 5 } else { 1 });
        }
    }
}

#[test]
fn tangency_and_corner() {
    let p = Land {
        id: "A",
        net: "A",
        face: "F",
        at: (0, 0),
        size: (1900000, 400000),
        radius: 100000,
    };
    let (d, r) = p.gap((-1100000, 0));
    assert_eq!(d, r * r);
    assert_eq!(p.gap((1000000, -300000)), (r * r, r));
    assert!(p.gap((1000001, 300000)).0 > r * r);
    assert!(p.gap((0, 0)).0 < r * r);
}
