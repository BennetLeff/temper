//! Count distinct through drills touching copper pads by exact doubled-nm comparisons.
use std::{collections::BTreeSet, fs};
fn touches(dx: i64, dy: i64, w: i64, h: i64, r: i64, diameter: i64) -> bool {
    assert!(r >= 0 && 2 * r <= w && 2 * r <= h);
    let x = (2 * dx.abs() - w + 2 * r).max(0);
    let y = (2 * dy.abs() - h + 2 * r).max(0);
    x * x + y * y <= (diameter + 2 * r).pow(2)
}
fn main() {
    println!("variant\tvias\ttouch_SMD\tcenter_in_SMD\tfront\tback\ttouch_J11\tnew_pairs_vs_R8\tlost_pairs_vs_R8\tback_lands");
    let mut base = BTreeSet::new();
    for name in ["R8", "U92", "trial"] {
        let s = fs::read_to_string(format!("{name}.nm")).unwrap();
        let mut holes = Vec::new();
        let mut lands = Vec::new();
        for line in s.lines() {
            let c: Vec<_> = line.split('\t').collect();
            let v = |i: usize| c[i].parse::<i64>().unwrap();
            if c[0] == "hole" {
                holes.push((v(2), v(3), c[1]));
            } else {
                lands.push((v(2), v(3), v(4), v(5), v(6), c[0], c[1], c[7], c[8]));
            }
        }
        if name == "trial" {
            let export = fs::read_to_string("export.nm").unwrap();
            let mut points: Vec<(i64, i64)> = export
                .lines()
                .map(|line| {
                    let (x, y) = line.split_once('\t').unwrap();
                    (x.parse().unwrap(), y.parse().unwrap())
                })
                .collect();
            let mut shifted = 0;
            let mut max_delta = 0;
            for &(x, y, _) in &holes {
                let indices: Vec<_> = points
                    .iter()
                    .enumerate()
                    .filter(|(_, p)| (p.0 - x).abs() <= 500 && (p.1 - y).abs() <= 500)
                    .map(|(i, _)| i)
                    .collect();
                assert_eq!(indices.len(), 1);
                let (u, v) = points.swap_remove(indices[0]);
                shifted += usize::from((x, y) != (u, v));
                max_delta = max_delta.max((u - x).abs()).max((v - y).abs());
                for &(a, b, w, h, r, _, _, _, id) in &lands {
                    for d in [0, 300000] {
                        assert_eq!(
                            touches(x - a, y - b, w, h, r, d),
                            touches(u - a, v - b, w, h, r, d),
                            "{x},{y} {id} d={d}"
                        );
                    }
                }
            }
            assert!(points.is_empty());
            eprintln!("Export shifts {shifted} via centers by at most {max_delta} nm per axis.");
        }
        let mut sets: [BTreeSet<_>; 5] = Default::default();
        let mut pairs = BTreeSet::new();
        let mut expected = BTreeSet::new();
        let mut back = BTreeSet::new();
        for &(x, y, net) in &holes {
            for &(a, b, w, h, r, kind, pnet, side, id) in &lands {
                if !touches(x - a, y - b, w, h, r, 300000) {
                    continue;
                }
                assert_eq!(pnet, net, "{id} at {x},{y}");
                if kind == "contact" {
                    sets[4].insert((x, y));
                    continue;
                }
                sets[0].insert((x, y));
                let center = touches(x - a, y - b, w, h, r, 0);
                expected.insert(format!("{x}\t{y}\t{side}\t{id}\t{}", u8::from(center)));
                if center {
                    sets[1].insert((x, y));
                }
                if side == "F" {
                    sets[2].insert((x, y));
                } else {
                    sets[3].insert((x, y));
                    back.insert(id);
                }
                pairs.insert((x, y, side.to_string(), id.to_string()));
            }
        }
        let native = fs::read_to_string(format!("{name}.native")).unwrap();
        let actual: BTreeSet<_> = native.lines().map(str::to_string).collect();
        assert!(
            actual == expected,
            "{name}: {:?}",
            actual.symmetric_difference(&expected).collect::<Vec<_>>()
        );
        if name == "R8" {
            base = pairs.clone();
        }
        let add = pairs.difference(&base).count();
        let lost = base.difference(&pairs).count();
        print!("{name}\t{}", holes.len());
        for set in &sets {
            print!("\t{}", set.len());
        }
        println!(
            "\t{add}\t{lost}\t{}",
            if back.is_empty() {
                "-".to_string()
            } else {
                back.into_iter().collect::<Vec<_>>().join(",")
            }
        );
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn exact_tangency() {
        assert!(touches(600000, 0, 900000, 950000, 225000, 300000));
        assert!(!touches(600001, 0, 900000, 950000, 225000, 300000));
        assert!(!touches(450000, 475000, 900000, 950000, 225000, 0));
    }
}
