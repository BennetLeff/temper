//! Independent planar mask screen for the twenty J3 and protection lands.
use std::{env, fs, path::Path};
#[derive(Debug, Clone, Copy)]
struct Land {
    x: f64,
    y: f64,
    w: f64,
    h: f64,
    r: f64,
}
impl Land {
    fn gap(self, b: Self) -> f64 {
        let r = self.r + b.r;
        let dx = (self.x - b.x).abs() - (self.w + b.w) / 2. + r;
        let dy = (self.y - b.y).abs() - (self.h + b.h) / 2. + r;
        dx.max(0.).hypot(dy.max(0.)) + dx.max(dy).min(0.) - r
    }
}
fn file(dir: &Path, name: &str) -> String {
    fs::read_to_string(dir.join(name)).unwrap()
}
fn main() {
    let arg = env::args_os().nth(1).unwrap();
    let dir = Path::new(&arg);
    let raw = file(dir, "lands.tsv");
    let pads: Vec<_> = raw
        .lines()
        .skip(1)
        .map(|row| {
            let (name, values) = row.split_once('\t').unwrap();
            let [x, y, w, h, r]: [f64; 5] = values
                .split('\t')
                .map(|s| s.parse().unwrap())
                .collect::<Vec<_>>()
                .try_into()
                .unwrap();
            assert!(x.is_finite() && y.is_finite() && r > 0. && w >= 2. * r && h >= 2. * r);
            (name, Land { x, y, w, h, r })
        })
        .collect();
    assert_eq!(pads.len(), 20);
    let results = file(dir, "projection.tsv");
    let mut seen = [0; 6];
    let mut misses = [[0; 3]; 6];
    let cases = ["original", "narrow", "pour", "moved", "offset", "final"];
    println!("part\tnearest_pair\tmask_gap_mm\tless_2x0.15_mm\tother_SMD_gap_mm\treturn_drill_to_own_land_mm");
    for row in results.lines().skip(1) {
        let col: Vec<_> = row.split('\t').collect();
        let i = cases.iter().position(|s| s == &col[0]).unwrap();
        seen[i] += 1;
        let val = |j: usize| col[j].parse::<f64>().unwrap();
        for j in 0..3 {
            let v = val(7 + j);
            assert!(v.is_finite() && v >= 0.);
            if v > 0. {
                misses[i][j] += 1;
            }
        }
        if i != 5 {
            continue;
        }
        assert!(val(5) <= 3. && val(6) <= 3.);
        let part = col[1];
        let mut pin = (f64::INFINITY, "", "");
        let mut smd = f64::INFINITY;
        let mut hole = None;
        for &(id, a) in &pads {
            if id.split_once('.').unwrap().0 != part {
                continue;
            }
            if id.ends_with(".2") {
                let drill = Land {
                    x: val(2),
                    y: val(3),
                    w: 0.3,
                    h: 0.3,
                    r: 0.15,
                };
                hole = Some(a.gap(drill));
            }
            for &(other, b) in &pads {
                if other.split_once('.').unwrap().0 == part {
                    continue;
                }
                let d = a.gap(b);
                if other.starts_with("J3.") {
                    if d < pin.0 {
                        pin = (d, id, other);
                    }
                } else {
                    smd = smd.min(d);
                }
            }
        }
        assert!(pin.0 > 0. && pin.0.is_finite() && smd > 0. && smd.is_finite());
        println!(
            "{part}\t{}-{}\t{:.6}\t{:.6}\t{smd:.6}\t{:.6}",
            pin.1,
            pin.2,
            pin.0,
            pin.0 - 0.30,
            hole.unwrap()
        );
    }
    assert_eq!(seen, [8; 6]);
    assert_eq!(
        misses,
        [
            [8, 8, 8],
            [7, 8, 8],
            [0, 4, 4],
            [8, 8, 8],
            [0, 1, 4],
            [0, 0, 4]
        ]
    );
}
#[cfg(test)]
mod tests {
    use super::*;
    const A: Land = Land {
        x: 0.,
        y: 0.,
        w: 2.,
        h: 1.,
        r: 0.2,
    };
    #[test]
    fn parallel() {
        assert!((A.gap(Land { y: 1.4, ..A }) - 0.4).abs() < 1e-12);
        assert!(A.gap(Land { x: 1.9, ..A }) < 0.);
    }
    #[test]
    fn corner() {
        let b = Land { x: 1.9, y: 1., ..A };
        assert!((A.gap(b) - 0.1).abs() < 1e-12);
        assert_eq!(A.gap(b), b.gap(A));
    }
    #[test]
    fn round_hole() {
        let b = Land {
            x: 1.15,
            y: 0.,
            w: 0.3,
            h: 0.3,
            r: 0.15,
        };
        assert!(A.gap(b).abs() < 1e-12);
    }
}
