// DBV0005A, TI drawing 4214839/K (2024-08), SLVS165O pp. 31–33.
// All coordinates are integer micrometres unless explicitly named otherwise.
use std::{f64::consts::PI, fs};

// X points radially out from package centre, Y along a row of pins.
#[derive(Clone, Copy)]
struct Pad {
    inner: i64,
    outer: i64,
    half: i64,
    r: i64,
}

const TI: Pad = Pad {
    inner: (2600 - 1100) / 2,
    outer: (2600 + 1100) / 2,
    half: 600 / 2,
    r: 50,
};
const TIP: (i64, i64) = (2600 / 2, 3000 / 2); // conditional on centred total span
const LENGTH: (i64, i64) = (300, 600); // projection to gauge plane, not wetted length
const WIDTH: (i64, i64) = (300, 500);

fn read_quote() -> Pad {
    let contacts = fs::read_to_string("contacts.tsv").unwrap();
    let mut pins = contacts.lines().filter(|v| v.starts_with("U21\t"));
    let mut common = None;
    for (i, (side, row)) in [(-1, -1), (-1, 0), (-1, 1), (1, 1), (1, -1)]
        .iter()
        .enumerate()
    {
        let a: Vec<_> = pins.next().unwrap().split('\t').collect();
        assert_eq!(a.len(), 8);
        assert_eq!(a[1].parse::<usize>().unwrap(), i + 1);
        let n = |ix: usize| a[ix].parse::<i64>().unwrap();
        let cx = side * (n(4) - 48_000_000);
        let (w, h) = (n(6), n(7));
        assert_eq!(n(5), 50_500_000 + row * 950_000, "pin pitch");
        assert_eq!(
            common.get_or_insert((cx, w, h)),
            &(cx, w, h),
            "land symmetry"
        );
    }
    assert!(pins.next().is_none());
    let (cx, w, h) = common.unwrap();
    // U171 checks D12 with this radius and all five flashes on all three plots.
    assert_eq!((cx, w, h), (1_137_500, 1_325_000, 600_000), "quoted D12");
    Pad {
        inner: (2 * cx - w) / 2000,
        outer: (2 * cx + w) / 2000,
        half: h / 2000,
        r: h / 4000,
    }
}

impl Pad {
    // Erosion by a Euclidean disk keeps the straight-edge endpoints in place.
    fn inset(self, d: i64) -> Self {
        assert!((0..=self.r).contains(&d));
        Self {
            inner: self.inner + d,
            outer: self.outer - d,
            half: self.half - d,
            r: self.r - d,
        }
    }

    fn area(self) -> f64 {
        ((self.outer - self.inner) * 2 * self.half) as f64 - (4. - PI) * (self.r * self.r) as f64
    }

    // Full lead projection in a centred package, before the stress offsets.
    fn contains(self, x: i64, y: i64) -> bool {
        let dx = (self.inner + self.r - x)
            .max(x - (self.outer - self.r))
            .max(0);
        let dy = (y.abs() - (self.half - self.r)).max(0);
        dx * dx + dy * dy <= self.r * self.r
    }

    // Use only the full-height rectangular portion inside the rounded ends.
    // Bound interval intersections for any independent X,Y errors on the axes.
    fn lower(self, dx: i64, dy: i64) -> (i64, i64) {
        let (lo, hi) = (self.inner + self.r, self.outer - self.r);
        let min_x = [
            hi - lo,
            LENGTH.0,
            TIP.0 - dx - lo,
            hi - (TIP.1 + dx - LENGTH.0),
        ];
        let min_y = [2 * self.half, WIDTH.0, self.half + WIDTH.0 / 2 - dy];
        (
            (*min_x.iter().min().unwrap()).max(0),
            (*min_y.iter().min().unwrap()).max(0),
        )
    }
}

fn main() {
    let q = read_quote();
    let limit = (0..=q.r)
        .rev()
        .find(|&d| q.inset(d).area() >= TI.area())
        .unwrap();
    assert_eq!(limit, 33);
    assert!(q.inset(limit + 1).area() < TI.area());
    // The full centred envelope first touches the straight sides at 50 µm.
    for x in [TIP.0 - LENGTH.1 - 50, TIP.1 + 50] {
        assert!(q.contains(x, WIDTH.1 / 2 + 50));
        assert!(!q.contains(x, WIDTH.1 / 2 + 51));
    }
    println!("Pattern\tInset_um\tWidth_um\tHeight_um\tRadius_um\tToe_um\tGauge_um\tSide_um\tArea_mm2\tVs_TI_pct\tMin_X_um\tMin_Y_um\tMin_overlap_mm2");
    for (name, base, d) in [
        ("TI", TI, 0),
        ("RFQ", q, 0),
        ("Trial", q, limit),
        ("Trial", q, limit + 1),
        ("Trial", q, 50),
        ("Trial", q, 75),
    ] {
        let p = base.inset(d);
        // The table adds the entire radial aperture motion to both axis limits.
        let (x, y) = p.lower(100 + d, 150 + d);
        println!(
            "{name}\t{d}\t{}\t{}\t{}\t{}\t{}\t{}\t{:.6}\t{:.4}\t{x}\t{y}\t{:.6}",
            p.outer - p.inner,
            2 * p.half,
            p.r,
            p.outer - TIP.1,
            TIP.0 - LENGTH.1 - p.inner,
            p.half - WIDTH.1 / 2,
            p.area() / 1e6,
            100. * (p.area() / TI.area() - 1.),
            (x * y) as f64 / 1e6
        );
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn intersect(a: i64, b: i64, c: i64, d: i64) -> i64 {
        (b.min(d) - a.max(c)).max(0)
    }

    #[test]
    fn compare_to_direct_interval_intersections() {
        // Minima of the clipped piecewise-linear intervals occur at corners.
        for (base, d) in [
            (TI, 0),
            (read_quote(), 0),
            (read_quote(), 33),
            (read_quote(), 34),
            (read_quote(), 50),
            (read_quote(), 75),
        ] {
            let p = base.inset(d);
            for (dx, dy) in [(100 + d, 150 + d), (0, 0), (151, 275), (1500, 1500)] {
                let mut x = i64::MAX;
                let mut y = i64::MAX;
                for tip in [TIP.0, TIP.1] {
                    for length in [LENGTH.0, LENGTH.1] {
                        for off in [-dx, dx] {
                            x = x.min(intersect(
                                p.inner + p.r,
                                p.outer - p.r,
                                tip - length + off,
                                tip + off,
                            ));
                        }
                    }
                }
                for width in [WIDTH.0, WIDTH.1] {
                    for off in [-dy, dy] {
                        y = y.min(intersect(-p.half, p.half, off - width / 2, off + width / 2));
                    }
                }
                assert_eq!(p.lower(dx, dy), (x, y));
            }
        }
    }

    #[test]
    fn rounded_corners_and_registration() {
        let q = read_quote();
        // A box-only test accepts this point at the upper right corner.
        assert!(!q.contains(q.outer - 10, q.half - 10));
        for d in [0, 33, 34, 50, 75] {
            let p = q.inset(d);
            assert!(q.contains(p.outer + d, 0));
            assert!(!q.contains(p.outer + d + 1, 0));
            assert!(q.contains(p.inner - d, 0));
            assert!(!q.contains(p.inner - d - 1, 0));
            assert!(q.contains(1137, p.half + d));
            assert!(!q.contains(1137, p.half + d + 1));
        }
    }
}
