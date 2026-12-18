// Reuse the KiCad inverse rotation, shape and interval geometry from U349.
include!("geometry.rs");
struct Limit {
    marks: Vec<Hole>,
    r: i64,
}
impl Limit {
    fn new(marks: &[Point], r: i64) -> Self {
        Self {
            marks: marks.iter().map(|&p| Hole::new(p, Vec::new())).collect(),
            r,
        }
    }
    fn valid(&self, p: Pose) -> bool {
        let cs = rotation(p.a);
        self.marks.iter().all(|h| {
            let (x, y) = h.location(cs);
            let x = x - (h.at.0 + p.x) as f64;
            let y = y - (h.at.1 + p.y) as f64;
            x * x + y * y <= (self.r as f64 - if p.a == 0 { 0. } else { ERR }).powi(2)
        })
    }
    fn possible(&self, b: Box3) -> bool {
        let cs = rotation(b.center().a);
        let da = ((b.hi.a - b.lo.a + 1) / 2) as f64;
        let sep = |v: f64, lo: i64, hi: i64, s: f64| {
            ((v - hi as f64).max(lo as f64 - v) - s * da).max(0.)
        };
        self.marks.iter().all(|h| {
            let (x, y) = h.location(cs);
            let x = sep(x - h.at.0 as f64, b.lo.x, b.hi.x, h.sx);
            let y = sep(y - h.at.1 as f64, b.lo.y, b.hi.y, h.sy);
            x * x + y * y <= (self.r as f64 + ERR).powi(2)
        })
    }
}
struct Search {
    limits: Limit,
    peak: [usize; 2],
    witness: [Pose; 2],
    unresolved: [usize; 2],
    cells: usize,
}
impl Search {
    fn update(&mut self, g: &[&Hole], p: Pose) {
        if !self.limits.valid(p) {
            return;
        }
        let c = rotation(p.a);
        let mut count = [0, 0];
        for h in g {
            if h.touches(p, c) {
                count[0] += 1;
                count[1] += usize::from(!h.nominal);
            }
        }
        for (i, hits) in count.into_iter().enumerate() {
            if hits > self.peak[i] {
                self.peak[i] = hits;
                self.witness[i] = p;
            }
        }
    }
    fn visit(&mut self, g: &[&Hole], b: Box3) {
        self.cells += 1;
        if !self.limits.possible(b) {
            return;
        }
        let cs = rotation(b.center().a);
        let items: Vec<_> = g.iter().copied().filter(|h| h.possible(b, cs)).collect();
        let potential = [items.len(), items.iter().filter(|h| !h.nominal).count()];
        let done = |peak: [usize; 2]| potential[0] <= peak[0] && potential[1] <= peak[1];
        if done(self.peak) {
            return;
        }
        self.update(&items, b.center());
        self.update(&items, b.near());
        if done(self.peak) {
            return;
        }
        if let Some(kids) = b.split() {
            for k in kids {
                self.visit(&items, k)
            }
        } else {
            for (i, n) in potential.into_iter().enumerate() {
                self.unresolved[i] = self.unresolved[i].max(n)
            }
        }
    }
    fn solve(g: &[Hole], marks: &[Point], r: i64) -> Self {
        let mut s = Self {
            limits: Limit::new(marks, r),
            peak: [0, 0],
            witness: [Pose { x: 0, y: 0, a: 0 }; 2],
            unresolved: [0, 0],
            cells: 0,
        };
        let items: Vec<_> = g.iter().collect();
        for i in -5..=5 {
            for j in -5..=5 {
                s.update(
                    &items,
                    Pose {
                        x: i * r / 5,
                        y: j * r / 5,
                        a: 0,
                    },
                )
            }
        }
        // A mark residual bounds the global translation by its radius plus arc travel.
        let d = s
            .limits
            .marks
            .iter()
            .map(|h| (h.dx.hypot(h.dy) * 0.05f64.to_radians()).ceil() as i64 + 1 + r)
            .min()
            .unwrap();
        s.visit(
            &items,
            Box3 {
                lo: Pose {
                    x: -d,
                    y: -d,
                    a: -MAX,
                },
                hi: Pose { x: d, y: d, a: MAX },
            },
        );
        s
    }
}
fn main() {
    let mut masks = vec![];
    let mut holes = BTreeSet::new();
    let mut marks = vec![];
    for line in fs::read_to_string("rim.art").unwrap().lines() {
        let row: Vec<_> = line.split('\t').collect();
        match row[..] {
            ["Mask", side, id, _, _, _, _, _] => {
                let m = shape(&row, 3);
                if id.starts_with("FID") {
                    assert_eq!(
                        (side, m.w, m.h, m.r),
                        ("F", 2_000_000, 2_000_000, 1_000_000)
                    );
                    marks.push((id.to_owned(), m.at));
                }
                masks.push((side == "F", m));
            }
            ["ViaDrill", "Plated", x, y, "300000"] => {
                assert!(holes.insert((x.parse::<i64>().unwrap(), y.parse::<i64>().unwrap())))
            }
            ["ComponentDrill", ..] | ["Paste", ..] => (),
            _ => panic!(),
        }
    }
    assert_eq!((marks.len(), masks.len(), holes.len()), (3, 1129, 1328));
    marks.sort();
    let native = fs::read_to_string("rim.nm").unwrap();
    for (id, p) in &marks {
        let line = native
            .lines()
            .find(|v| v.ends_with(&format!("\t{id}.")))
            .unwrap();
        let v: Vec<_> = line.split('\t').collect();
        let m = shape(&v, 2);
        assert_eq!((m.w, m.h, m.r), (1_000_000, 1_000_000, 500_000));
        assert!(near(*p, m.at), "off-center native fiducial");
        assert_eq!(m.at, *p, "off-center native fiducial");
    }
    let f: Vec<_> = marks.iter().map(|x| x.1).collect();
    assert_eq!(
        marks.iter().map(|(id, _)| id.as_str()).collect::<Vec<_>>(),
        ["FID1", "FID2", "FID3"]
    );
    // A rigid displacement at a hole differs from a mark residual by at
    // most the arc length over their separation. Bound the filter globally.
    assert!(holes.iter().all(|p| f.iter().chain([&PIVOT]).all(|q| {
        let d = ((p.0 - q.0) as f64).hypot((p.1 - q.1) as f64);
        d * 0.05_f64.to_radians() + 60_000. + ERR < 300_000.
    })));
    let mut angles = String::from("pair\tseparation_mm\tradius_nm\tangle_bound_deg\n");
    for (i, j) in [(0, 1), (0, 2), (1, 2)] {
        let d = ((f[i].0 - f[j].0) as f64).hypot((f[i].1 - f[j].1) as f64);
        for r in [25000, 50000, 60000] {
            let angle = 2. * (r as f64 / d).asin().to_degrees();
            if (i, j) != (0, 1) {
                assert!(angle < 0.05)
            }
            angles += &format!("{}{}\t{:.6}\t{r}\t{:.9}\n", i + 1, j + 1, d / 1e6, angle)
        }
    }
    fs::write("angles.tsv", angles).unwrap();
    println!("face\tmarks\tlimit_nm\tgoal\ttotal\tadded\tlost\tangle_udeg\tu_nm\tv_nm\tcenter_dx_nm\tcenter_dy_nm\tfid1_nm\tfid2_nm\tfid3_nm");
    for side in [true, false] {
        let mut group = vec![];
        for &at in &holes {
            let local: Vec<_> = masks
                .iter()
                .filter(|(flag, m)| *flag == side && m.expanded(300_000).touches(at, 300_000))
                .map(|a| a.1)
                .collect();
            if !local.is_empty() {
                group.push(Hole::new(at, local))
            }
        }
        let nominal = group.iter().filter(|h| h.nominal).count();
        assert_eq!(nominal, if side { 166 } else { 0 });
        // Compare the simultaneous-datum condition with the independent U349 control.
        let face = if side { "F" } else { "B" };
        for (id, p) in [
            ("123", &f[..]),
            ("13", &[f[0], f[2]][..]),
            ("12", &f[..2]),
            ("23", &f[1..]),
            ("center", &[PIVOT][..]),
        ] {
            for r in [25000, 50000, 60000] {
                let s = Search::solve(&group, p, r);
                if side && id == "center" && r == 50000 {
                    assert_eq!(s.peak, [234, 73])
                }
                if side && id == "123" && r == 50000 {
                    assert_eq!(s.peak, [172, 6])
                }
                if side && id == "12" && r == 50000 {
                    let missing = Limit::new(&f, r);
                    assert!(!missing.valid(s.witness[0]));
                    assert!(s.peak[0] > 234);
                }
                for i in 0..2 {
                    assert!(s.peak[i] >= s.unresolved[i]);
                    let w = s.witness[i];
                    assert!(s.limits.valid(w));
                    let (total, added) = count(&group, w);
                    assert_eq!(s.peak[i], [total, added][i]);
                    let (res, x, y) = report(&f, w);
                    let objective = ["total", "added"][i];
                    println!("{face}\t{id}\t{r}\t{objective}\t{total}\t{added}\t{}\t{}\t{}\t{}\t{x:.3}\t{y:.3}\t{:.3}\t{:.3}\t{:.3}",nominal+added-total,w.a,w.x,w.y,res[0],res[1],res[2]);
                }
            }
        }
        if side {
            // Threshold bisection relies on nesting of the residual disks.
            let mut bounds = String::from(
                "marks\ttarget\tlow_nm\tlow_total\thigh_nm\thigh_total\twitness_udeg\tu_nm\tv_nm\n",
            );
            for target in [173, 180, 185] {
                let step = 50;
                let (mut lo, mut hi) = (50000 / step, 60000 / step);
                while hi - lo > 1 {
                    let mid = (lo + hi) / 2;
                    let s = Search::solve(&group, &f, mid * step);
                    if s.peak[0] >= target {
                        hi = mid
                    } else if s.unresolved[0] < target {
                        lo = mid
                    } else {
                        // An undecided leaf gets a wider bracket. Require both
                        // flanking results to be conclusive below.
                        lo = mid - 1;
                        hi = mid + 1;
                        break;
                    }
                }
                let l = Search::solve(&group, &f, lo * step);
                let h = Search::solve(&group, &f, hi * step);
                assert!(l.peak[0] < target && h.peak[0] >= target);
                assert!(l.unresolved[0] <= l.peak[0] && h.unresolved[0] <= h.peak[0]);
                let w = h.witness[0];
                assert_eq!(h.peak[0], count(&group, w).0);
                bounds += &format!(
                    "123\t{target}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\n",
                    lo * step,
                    l.peak[0],
                    hi * step,
                    h.peak[0],
                    w.a,
                    w.x,
                    w.y
                );
            }
            fs::write("thresholds.tsv", bounds).unwrap();
        }
    }
}
fn count(group: &[Hole], w: Pose) -> (usize, usize) {
    let cs = rotation(w.a);
    group
        .iter()
        .filter(|h| h.touches(w, cs))
        .fold((0, 0), |(n, m), h| (n + 1, m + usize::from(!h.nominal)))
}
// Forward-transform artwork features, then compare the measured residual
// magnitude against inverse-frame evaluation. Coordinates use board y down.
fn report(marks: &[Point], w: Pose) -> (Vec<f64>, f64, f64) {
    let (c, s) = rotation(w.a);
    let (u, v) = (w.x as f64, w.y as f64);
    let (x, y) = (u * c + v * s, v * c - u * s);
    let residuals = marks
        .iter()
        .map(|&p| {
            let (a, b) = ((p.0 - PIVOT.0) as f64, (p.1 - PIVOT.1) as f64);
            let distance = (c * a + s * b + x - a).hypot(c * b - s * a + y - b);
            let (rx, ry) = inverse(a, b, w.a as f64 * 1e-6);
            assert!((distance - (rx - a - u).hypot(ry - b - v)).abs() < ERR);
            distance
        })
        .collect();
    (residuals, x, y)
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn opposite_marks_reject_center_only_rotation() {
        let w = Pose {
            x: 0,
            y: 0,
            a: 50000,
        };
        let mark = (PIVOT.0 + 100_000_000, PIVOT.1);
        assert!(Limit::new(&[PIVOT], 50000).valid(w));
        let edge = Limit::new(&[mark], 50000);
        assert!(!edge.valid(w));
        assert!(!edge.possible(Box3 { lo: w, hi: w }));
    }
    #[test]
    fn active_disk_edge() {
        let limits = Limit::new(&[PIVOT], 50000);
        let p = Pose {
            x: 30000,
            y: -40000,
            a: 0,
        };
        assert!(limits.valid(p));
        assert!(!limits.valid(Pose { x: 30001, ..p }));
        assert!(limits.possible(Box3 {
            lo: p,
            hi: Pose { x: 30001, ..p }
        }));
    }
    #[test]
    fn asymmetric_signed_forward() {
        let mark = (PIVOT.0 + 10_000_000, PIVOT.1 + 4_000_000);
        let p = Pose {
            x: 0,
            y: 0,
            a: 45_000_000,
        };
        let (x, y) = inverse(9.899495, -4.242641, 45.);
        assert!((x - 10.).abs() < 1e-6 && (y - 4.).abs() < 1e-6);
        let d = report(&[mark], p).0[0];
        assert!((d - 100505.0_f64.hypot(8242641.)).abs() < 1.);
    }
    #[test]
    fn deletion_of_right_datum() {
        let marks = [
            (25_450_000, 25_450_000),
            (34_450_000, 90_450_000),
            (211_950_000, 89_950_000),
        ];
        let p = Pose {
            x: 8267,
            y: 117829,
            a: -48905,
        };
        assert!(Limit::new(&marks[..2], 50000).valid(p));
        assert!(!Limit::new(&marks, 50000).valid(p));
        let (d, dx, dy) = report(&marks, p);
        assert!(d[2] > 194690.0 && dx > 8100.0 && dy > 117800.);
    }
}
