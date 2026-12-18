//! Integer nm. A common displacement moves the paste, never the drills.
use std::{collections::BTreeSet, fs};
type XY = (i64, i64);
const ORIGIN: XY = (206500000, 49410000);
const RAD: i64 = 150000;
const LIMIT: i64 = 200000;
const HALF: i64 = 1950000;
fn norm((x, y): XY) -> i64 {
    x * x + y * y
}

#[derive(Debug)]
struct Array {
    centers: Vec<XY>,
    half: i64,
    holes: Vec<XY>,
}
impl Array {
    fn parse(text: &str, width: i64, skew: i64) -> Self {
        let mut centers = Vec::new();
        let mut holes = Vec::new();
        let mut vias = 0;
        for line in text.lines() {
            let row: Vec<_> = line.split_whitespace().collect();
            let num = |i: usize| row[i].parse::<i64>().unwrap();
            if row[..3] == ["Paste", "F", "U4"] && num(5) == num(6) {
                assert_eq!((num(5), num(7)), (width, 0));
                centers.push((num(3) - ORIGIN.0, num(4) - ORIGIN.1));
            } else if row[0] == "ViaDrill" {
                assert_eq!(num(4), 2 * RAD);
                vias += 1;
                let v = (num(2) - ORIGIN.0, num(3) - ORIGIN.1);
                if v.0.abs().max(v.1.abs()) <= HALF + RAD + LIMIT {
                    holes.push(v);
                }
            }
        }
        assert_eq!(vias, 1328);
        centers.sort();
        holes.sort();
        let mut check = Vec::new();
        let mut thermal = Vec::new();
        for y in [-1400000, 0, 1400000] {
            for x in [-1400000, 0, 1400000] {
                check.push((x - if y == 1400000 { skew } else { 0 }, y));
            }
            for mid in [-700000, 700000] {
                thermal.extend([(mid, y), (y, mid)]);
            }
        }
        check.sort();
        thermal.sort();
        assert_eq!(centers, check);
        assert_eq!(holes, thermal);
        Self {
            centers,
            holes,
            half: width / 2,
        }
    }
    fn count(&self, (a, b): XY) -> usize {
        self.holes
            .iter()
            .filter(|&&(x, y)| {
                self.centers.iter().any(|&(u, v)| {
                    norm((
                        ((x - u - a).abs() - self.half).max(0),
                        ((y - v - b).abs() - self.half).max(0),
                    )) <= RAD * RAD
                })
            })
            .count()
    }
    // For each reachable pair one coordinate stays inside the square
    // throughout the disk. The other must cross an axial threshold. A
    // smallest-norm witness has each coordinate zero or at a threshold.
    fn candidates(&self) -> Vec<XY> {
        let mut xs = BTreeSet::from([0]);
        let mut ys = BTreeSet::from([0]);
        for &(x, y) in &self.holes {
            for &(u, v) in &self.centers {
                let (dx, dy) = (x - u, y - v);
                let bound = self.half + RAD;
                if dx.abs().max(dy.abs()) > bound + LIMIT {
                    continue;
                }
                let threshold = |d: i64| {
                    assert!(d.abs() > bound);
                    d - d.signum() * bound
                };
                if dx.abs() + LIMIT <= self.half {
                    ys.insert(threshold(dy));
                } else {
                    assert!(dy.abs() + LIMIT <= self.half);
                    xs.insert(threshold(dx));
                }
            }
        }
        let mut choices = Vec::new();
        for x in xs {
            for &y in &ys {
                if norm((x, y)) <= LIMIT * LIMIT {
                    choices.push((x, y));
                }
            }
        }
        choices
    }
    fn witness(&self, n: usize) -> XY {
        self.candidates()
            .into_iter()
            .filter(|&p| self.count(p) >= n)
            .min_by_key(|&p| norm(p))
            .unwrap()
    }
    fn edge(&self) -> i64 {
        HALF - self.half
            - self
                .centers
                .iter()
                .map(|&(x, y)| x.abs().max(y.abs()))
                .max()
                .unwrap()
    }
    // An upper bound for point travel under +/- 0.050 degrees about (123,58).
    // Arc length dominates chord. Round up and reserve an additional nm.
    fn travel(&self) -> i64 {
        let mut r2 = 0;
        for &(x, y) in &self.centers {
            let p = (
                (ORIGIN.0 + x - 123000000).abs() + self.half,
                (ORIGIN.1 + y - 58000000).abs() + self.half,
            );
            r2 = r2.max(norm(p));
        }
        ((r2 as f64).sqrt() * 0.050f64.to_radians()).ceil() as i64 + 1 + 50000
    }
}
fn main() {
    println!("trial\tarea_mm2\tpercent_land\tedge_nm\tdrill_nm\ttravel_nm\tjoint_lower_nm\tcommon_radius_nm\tmax_contacts\tdx_nm\tdy_nm");
    for (trial, width, skew) in [
        ("rim", 900000, 4394),
        ("center", 900000, 0),
        ("narrow", 840000, 0),
    ] {
        let a = Array::parse(
            &fs::read_to_string(format!("{trial}.art")).unwrap(),
            width,
            skew,
        );
        let gap = norm(a.witness(1)).isqrt();
        assert_eq!(gap, 550000 - a.half - skew);
        assert_eq!(a.edge(), gap);
        let area = 9. * (width as f64 / 1e6).powi(2);
        let coverage = area / 15.21 * 100.;
        let travel = a.travel();
        for radius in [
            95605, 95606, 99999, 100000, 125000, 129999, 130000, 140000, 150000, 180000, 183847,
            183848, 200000,
        ] {
            let n = a
                .candidates()
                .iter()
                .filter(|&&p| norm(p) <= radius * radius)
                .map(|&p| a.count(p))
                .max()
                .unwrap();
            let (x, y) = a.witness(n);
            println!("{trial}\t{area:.6}\t{coverage:.6}\t{}\t{gap}\t{travel}\t{}\t{radius}\t{n}\t{x}\t{y}",a.edge(),gap-travel);
        }
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    fn read() -> String {
        fs::read_to_string("rim.art").unwrap()
    }
    #[test]
    fn tangency_and_direction() {
        let a = Array::parse(&read(), 900000, 4394);
        assert_eq!(a.count((-95605, 0)), 0);
        assert_eq!(a.count((-95606, 0)), 2);
        assert_eq!(a.count((95606, 0)), 0);
        assert_eq!(a.count((-100000, 0)), 6);
        assert_eq!(a.count((-100000, 100000)), 12);
    }
    #[test]
    #[should_panic]
    fn shifted_window() {
        Array::parse(&read().replacen("205095606", "205095607", 1), 900000, 4394);
    }
    #[test]
    #[should_panic]
    fn moved_hole() {
        Array::parse(
            &read().replace(
                "ViaDrill\tPlated\t205100000\t48710000",
                "ViaDrill\tPlated\t205100001\t48710000",
            ),
            900000,
            4394,
        );
    }
    #[test]
    fn narrow_boundary() {
        let a = Array::parse(&fs::read_to_string("narrow.art").unwrap(), 840000, 0);
        assert_eq!(norm(a.witness(12)), 2 * 130000i64.pow(2));
        assert!(a.travel() < 130000);
    }
}
