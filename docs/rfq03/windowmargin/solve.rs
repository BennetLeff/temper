// Reuse the land, drill identities and physical rotation from U241.
// Dimensions are integer micrometres. Other distances are nm.
#[allow(dead_code)]
mod base {
    include!("reader.rs");
    #[cfg(test)]
    pub fn reference() -> (i64, i64, i64) {
        let mut g = Grid::load("center");
        g.width = 960000;
        g.height = 843750;
        let (e, v, w) = g.eval();
        (e.floor() as i64 - 1, v.floor() as i64 - 1, w as i64)
    }
    pub fn inputs() -> (Vec<P>, Vec<P>) {
        let g = Grid::load("center");
        (g.centers, g.holes)
    }
    pub fn endpoints(p: P) -> [P; 2] {
        ends(p)
    }
    pub const PARAMETERS: (P, f64, f64, f64) = (LAND, EDGE, SHIFT, R);
}
use std::fs;
type P = (f64, f64);
type Size = (i64, i64);
const A: i64 = 7290000;
const TRIAL: [Size; 9] = [
    (965, 839),
    (966, 837),
    (965, 835),
    (968, 840),
    (969, 838),
    (968, 835),
    (970, 836),
    (971, 836),
    (970, 835),
];
struct Cell {
    p: P,
    holes: Vec<[P; 2]>,
}
fn cells() -> Vec<Cell> {
    let (mut centers, holes) = base::inputs();
    centers.sort_by_key(|&(x, y)| (y as i64, x as i64));
    centers
        .into_iter()
        .enumerate()
        .map(|(i, p)| {
            assert_eq!(
                p,
                (
                    205100000. + (i % 3) as f64 * 1400000.,
                    48010000. + (i / 3) as f64 * 1400000.
                )
            );
            Cell {
                p,
                holes: holes.iter().copied().map(base::endpoints).collect(),
            }
        })
        .collect()
}
impl Cell {
    fn limits(&self, (w, h): Size) -> (f64, f64) {
        let (x, y) = self.p;
        let (land, edge, shift, r) = base::PARAMETERS;
        let (u, v) = (500. * w as f64, 500. * h as f64);
        let mut e = f64::INFINITY;
        for a in [x - u, x + u] {
            for b in [y - v, y + v] {
                for (c, d) in base::endpoints((a, b)) {
                    e = e.min(edge - shift - (c - land.0).abs().max((d - land.1).abs()));
                }
            }
        }
        let mut via = f64::INFINITY;
        let mut witness = f64::INFINITY;
        for &[(a, b), (c, d)] in &self.holes {
            let dx = ((a.min(c) - x).max(x - a.max(c)) - u).max(0.);
            let dy = ((b.min(d) - y).max(y - b.max(d)) - v).max(0.);
            via = via.min(dx.hypot(dy) - r - shift);
            for (cx, cy) in [(a, b), (c, d)] {
                witness = witness.min(
                    ((cx - x).abs() - u)
                        .max(0.)
                        .hypot(((cy - y).abs() - v).max(0.))
                        - r
                        - shift,
                );
            }
        }
        assert!((via - witness).abs() < 1e-4);
        (e, via)
    }
    fn gap(&self, s: Size) -> i64 {
        let (e, v) = self.limits(s);
        e.min(v).floor() as i64 - 1
    }
    // For a fixed width, increasing height can only enlarge the aperture.
    fn frontier(&self, target: i64) -> Vec<Size> {
        let mut h = 1000;
        let mut result = Vec::new();
        for w in 800..=1000 {
            while h >= 800 && self.gap((w, h)) < target {
                h -= 1;
            }
            if h < 800 {
                break;
            }
            result.push((w, h));
        }
        result
    }
}
fn capacity(grid: &[Cell], target: i64) -> (i64, bool) {
    let choices: Vec<_> = grid.iter().map(|c| c.frontier(target)).collect();
    let max: Vec<_> = choices
        .iter()
        .map(|set| set.iter().map(|(w, h)| w * h).max().unwrap())
        .collect();
    let total = max.iter().sum::<i64>();
    if total < A {
        return (total, false);
    }
    let slack = (total - A) as usize;
    let mut reachable = vec![false; slack + 1];
    reachable[0] = true;
    for (options, cap) in choices.iter().zip(max) {
        let mut next = vec![false; slack + 1];
        for &(w, h) in options {
            for j in (800..=h).rev() {
                let loss = (cap - w * j) as usize;
                if loss > slack {
                    break;
                }
                for i in 0..=slack - loss {
                    next[i + loss] |= reachable[i];
                }
            }
        }
        reachable = next;
    }
    (total, reachable[slack])
}
fn predicted(data: &str) -> Vec<String> {
    let mut rows: Vec<_> = data
        .lines()
        .map(|row| {
            let f: Vec<_> = row.split('\t').collect();
            if f[..3] == ["Paste", "F", "U4"] && f[5] == f[6] {
                let i = (f[3].parse::<usize>().unwrap() - 205100000) / 1400000;
                let j = (f[4].parse::<usize>().unwrap() - 48010000) / 1400000;
                let (w, h) = TRIAL[i + 3 * j];
                format!("{}\t{}\t{}\t0", f[..5].join("\t"), w * 1000, h * 1000)
            } else {
                row.to_owned()
            }
        })
        .collect();
    rows.sort();
    rows
}
fn verify(path: &str) {
    let data = fs::read_to_string("center.art").unwrap();
    let measured: Vec<_> = fs::read_to_string(path)
        .unwrap()
        .lines()
        .map(str::to_owned)
        .collect();
    compare(&data, measured);
}
fn compare(data: &str, mut measured: Vec<String>) {
    let rows = predicted(data);
    measured.sort();
    assert_eq!(rows, measured, "unexpected plot differences");
}
fn main() {
    let grid = cells();
    let mut g = i64::MAX;
    let mut web = f64::INFINITY;
    println!("x_nm\ty_nm\twidth_um\theight_um\tarea_um2\tedge_nm\tdrill_nm");
    for (i, (c, (w, h))) in grid.iter().zip(TRIAL).enumerate() {
        let (edge, via) = c.limits((w, h));
        g = g.min(c.gap((w, h)));
        let (x, y) = c.p;
        for (z, (a, b)) in grid[..i].iter().zip(TRIAL) {
            web = web.min(
                ((x - z.p.0).abs() - 500. * (w + a) as f64)
                    .max(0.)
                    .hypot(((y - z.p.1).abs() - 500. * (h + b) as f64).max(0.)),
            );
        }
        println!(
            "{x:.0}\t{y:.0}\t{w}\t{h}\t{}\t{}\t{}",
            w * h,
            edge.floor() as i64 - 1,
            via.floor() as i64 - 1
        );
    }
    assert_eq!(TRIAL.iter().map(|(w, h)| w * h).sum::<i64>(), A);
    assert_eq!((g, web), (7970, 429500.));
    println!("reserve_nm\tmax_area_um2\tcan_preserve_area");
    for v in [g, g + 1, 8200, 8300, 8400, 8500, 9000, 10000, 20000, 25000] {
        let (area, exact) = capacity(&grid, v);
        println!("{v}\t{area}\t{exact}");
    }
    print!("{}", alternatives(&grid));
    if let Some(path) = std::env::args().nth(1) {
        verify(&path);
    }
}

fn alternatives(grid: &[Cell]) -> String {
    let mut t = String::from(
        "reserve_nm\tgrid\tx_nm\ty_nm\twidth_um\theight_um\tarea_um2\tland_nm\tdrill_nm\n",
    );
    for target in [10000, 20000, 25000] {
        let fronts: Vec<_> = grid.iter().map(|c| c.frontier(target)).collect();
        let mut sum = 0;
        let mut common = Vec::new();
        for (f, c) in fronts.iter().zip(grid) {
            let &(w, h) = f.iter().max_by_key(|(w, h)| w * h).unwrap();
            let (x, y) = c.p;
            let (e, v) = c.limits((w, h));
            sum += w * h;
            t.push_str(&format!(
                "{target}\tindividual\t{x:.0}\t{y:.0}\t{w}\t{h}\t{}\t{}\t{}\n",
                w * h,
                e.floor() as i64 - 1,
                v.floor() as i64 - 1
            ));
        }
        assert_eq!(capacity(grid, target), (sum, false));
        for i in 0..fronts.iter().map(|f| f.len()).min().unwrap() {
            let h = fronts.iter().map(|f| f[i].1).min().unwrap();
            let w = i as i64 + 800;
            assert!(fronts.iter().all(|f| f[i].0 == w));
            common.push((w, h));
        }
        let (w, h) = common.into_iter().max_by_key(|(w, h)| w * h).unwrap();
        let gap = grid
            .iter()
            .map(|c| c.limits((w, h)))
            .fold((f64::INFINITY, f64::INFINITY), |(a, b), (e, v)| {
                (a.min(e), b.min(v))
            });
        assert!(gap.0.min(gap.1).floor() as i64 - 1 >= target);
        t.push_str(&format!(
            "{target}\tcommon\tall\tall\t{w}\t{h}\t{}\t{}\t{}\n",
            9 * w * h,
            gap.0.floor() as i64 - 1,
            gap.1.floor() as i64 - 1
        ));
    }
    t
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn u243_baseline() {
        let cells = cells();
        // An exact even-nm U243 probe via the pinned reference routine.
        assert_eq!(base::reference(), (3613, 4031, 440000));
        assert!(cells.iter().map(|c| c.gap((960, 844))).min() == Some(3488));
    }
    #[test]
    fn strict_threshold() {
        let g = cells();
        assert_eq!(capacity(&g, 7970), (7293881, true));
        assert_eq!(capacity(&g, 7971), (7293043, false));
        assert_eq!(g[4].gap((969, 838)), 7970);
    }
    #[test]
    fn check_frontier() {
        for c in cells() {
            let f = c.frontier(10000);
            // Full comparison to independent brute force for every integer width.
            for w in 800..=1000 {
                let brute = (800..=1000).rev().find(|&h| c.gap((w, h)) >= 10000);
                assert_eq!(brute, f.iter().find(|p| p.0 == w).map(|p| p.1));
            }
        }
    }
    #[test]
    #[should_panic]
    fn reject_unedited() {
        verify("center.art");
    }
    #[test]
    #[should_panic]
    fn reject_extra() {
        let rows = fs::read_to_string("center.art").unwrap();
        let mut expected = predicted(&rows);
        expected.push("extra".to_string());
        compare(&rows, expected);
    }
}
