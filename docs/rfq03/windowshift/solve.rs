// Dimensions and center shifts are in whole µm. Core coordinates are nm.
#[derive(Clone, Copy, Debug)]
struct OptionXY {
    w: i64,
    h: i64,
    dx: i64,
    dy: i64,
    gap: i64,
}
impl OptionXY {
    fn area(self) -> i64 {
        self.w * self.h
    }
}
const MAX_SHIFT: i64 = 250;
fn caps_nm(p: P, reserve: i64) -> Size {
    let x = (p.0 - 123000000.).abs() / 1000.;
    let y = (p.1 - 58000000.).abs() / 1000.;
    let (s, c) = 0.05f64.to_radians().sin_cos();
    assert!(x.max(y) < 85000. && 85000. * s + 86000. * (1. - c) + 250. < 400.);
    // Add an outward nm. The opposing via or land gives a necessary
    // inequality on w/2 + |dx| even before using the other axis.
    let limit = |a: f64, b: f64| {
        (2000. * (500. - b * s + (a + 750.) * (1. - c)) - 2. * reserve as f64).ceil() as i64 + 1
    };
    (limit(x, y), limit(y, x))
}
fn cap(p: P, t: i64) -> Size {
    let (x, y) = caps_nm(p, t);
    (x / 1000, y / 1000)
}
fn choices(c: &Cell, target: i64, slack: i64) -> Vec<OptionXY> {
    let (maxw, maxh) = cap(c.p, target);
    assert!(maxw <= 1000 && maxh <= 1000);
    let mut out = Vec::new();
    for w in (800..=maxw).rev() {
        for h in (800..=maxh).rev() {
            if maxw * maxh - w * h > slack {
                break;
            }
            let mut best = None;
            let u = MAX_SHIFT.min((maxw - w) / 2);
            let v = MAX_SHIFT.min((maxh - h) / 2);
            for dx in -u..=u {
                for dy in -v..=v {
                    let moved = Cell {
                        p: (c.p.0 + 1000. * dx as f64, c.p.1 + 1000. * dy as f64),
                        holes: c.holes.clone(),
                    };
                    let gap = moved.gap((w, h));
                    let q = OptionXY { w, h, dx, dy, gap };
                    let score = |q: OptionXY| (-(q.dx.abs() + q.dy.abs()), q.gap);
                    if gap >= target && best.map_or(true, |old| score(q) > score(old)) {
                        best = Some(q);
                    }
                }
            }
            if let Some(q) = best {
                out.push(q);
            }
        }
    }
    out
}
fn solve(grid: &[Cell], t: i64) -> Option<Vec<OptionXY>> {
    let bound = grid
        .iter()
        .map(|c| {
            let (x, y) = cap(c.p, t);
            x * y
        })
        .sum::<i64>();
    let slack = bound - A;
    let continuous = grid
        .iter()
        .map(|c| {
            let (x, y) = caps_nm(c.p, t);
            x * y
        })
        .sum::<i64>();
    print!("{t}\t{continuous}\t{bound}\t");
    if slack < 0 {
        println!("-\tfalse");
        return None;
    }
    let sets: Vec<_> = grid.iter().map(|c| choices(c, t, slack)).collect();
    let maxima: Vec<_> = sets
        .iter()
        .map(|set| set.iter().map(|q| q.area()).max().unwrap_or(0))
        .collect();
    let upper = maxima.iter().sum::<i64>();
    print!("{upper}\t");
    if upper < A {
        println!("false");
        return None;
    }
    let extra = (upper - A) as usize;
    let mut prev = vec![None; extra + 1];
    prev[0] = Some(Vec::<OptionXY>::new());
    for (set, top) in sets.iter().zip(maxima) {
        let mut next = vec![None; extra + 1];
        for q in set {
            let d = (top - q.area()) as usize;
            if d > extra {
                continue;
            }
            for j in 0..=extra - d {
                if let Some(before) = &prev[j] {
                    if next[j + d].is_none() {
                        let mut v = before.clone();
                        v.push(*q);
                        next[j + d] = Some(v);
                    }
                }
            }
        }
        prev = next;
    }
    println!("{}", prev[extra].is_some());
    prev[extra].take()
}
// The area exclusion uses the four nominal cardinal neighbors, not
// just a count of nearby drills. Confirm every required 700 µm offset.
fn validate() {
    let (centers, holes) = base::inputs();
    for (x, y) in centers {
        for (dx, dy) in [(0., 700000.), (0., -700000.), (700000., 0.), (-700000., 0.)] {
            let p = (x + dx, y + dy);
            if (p.0 - 206500000.).abs().max((p.1 - 49410000.).abs()) < 1950000. {
                assert!(holes.contains(&p));
            }
        }
    }
}
fn main() {
    let grid = cells();
    validate();
    println!(
        "reserve_nm\tcontinuous_cap_nm2\tinteger_cap_um2\tretained_cap_um2\texact_area_possible"
    );
    for t in [
        7970, 7971, 8000, 8100, 8200, 8300, 8500, 8650, 8660, 9000, 10000, 20000, 25000,
    ] {
        let sol = solve(&grid, t);
        assert_eq!(sol.is_some(), t == 7970);
        if let Some(rows) = sol {
            assert_eq!(rows.len(), 9);
            for (row, (w, h)) in rows.iter().zip(TRIAL) {
                assert_eq!((row.w, row.h, row.dx, row.dy), (w, h, 0, 0));
                assert!(row.gap >= t);
            }
            assert_eq!(rows.iter().map(|r| r.area()).sum::<i64>(), A);
        }
    }
    if let Some(path) = std::env::args().nth(1) {
        verify(&path);
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn reference_geometry() {
        assert_eq!(base::reference(), (3613, 4031, 440000));
        validate();
    }
    #[test]
    fn test_cap_at_boundary() {
        for c in cells() {
            let (x, y) = c.p;
            for dx in [-250_i64, -75, -50, -10, -1, 0, 1, 10, 50, 75, 250] {
                for dy in [-250_i64, -75, -50, -10, -1, 0, 1, 10, 50, 75, 250] {
                    let m = Cell {
                        p: (x + 1000. * dx as f64, y + 1000. * dy as f64),
                        holes: c.holes.clone(),
                    };
                    for (w, h) in [
                        (800, 800),
                        (1000, 1000),
                        (800, 1000),
                        (1000, 800),
                        (965, 839),
                    ] {
                        let g = m.gap((w, h));
                        if g < 0 {
                            continue;
                        }
                        let (a, b) = cap((x, y), g);
                        assert!(w + 2 * dx.abs() <= a && h + 2 * dy.abs() <= b);
                    }
                }
            }
        }
    }
    #[test]
    fn found_options_match_brute_force() {
        let target = 7971;
        for c in cells() {
            let (x, y) = c.p;
            let (mw, mh) = cap(c.p, target);
            let selected = choices(&c, target, 13000);
            for w in mw - 3..=mw + 1 {
                for h in mh - 3..=mh + 1 {
                    let mut possible = false;
                    for dx in -5..=5 {
                        for dy in -5..=5 {
                            let m = Cell {
                                p: (x + 1000. * dx as f64, y + 1000. * dy as f64),
                                holes: c.holes.clone(),
                            };
                            possible |= m.gap((w, h)) >= target;
                        }
                    }
                    assert_eq!(possible, selected.iter().any(|q| (q.w, q.h) == (w, h)));
                }
            }
        }
    }
    #[test]
    fn threshold() {
        let g = cells();
        assert!(solve(&g, 7970).is_some());
        assert!(solve(&g, 7971).is_none());
        assert!(
            g.iter()
                .map(|c| {
                    let (x, y) = caps_nm(c.p, 10000);
                    x * y
                })
                .sum::<i64>()
                < 1000000 * A
        );
    }
    #[test]
    #[should_panic]
    fn wrong_grid() {
        verify("center.art");
    }
    #[test]
    #[should_panic]
    fn reject_shifted_witness() {
        let data = fs::read_to_string("center.art").unwrap();
        let mut art = predicted(&data);
        let row = art
            .iter_mut()
            .find(|r| r.starts_with("Paste\tF\tU4\t205100000\t48010000"))
            .unwrap();
        *row = row.replace("205100000", "205101000");
        compare(&data, art);
    }
}
