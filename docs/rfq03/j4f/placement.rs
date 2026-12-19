// Screen the proposed top-side lands against retained outer-layer copper
// before route.rs visits any grid cells. All coordinates read as integer nm.
use std::fs;
#[derive(Clone, Copy, Debug)]
struct Land<'a> {
    pin: (&'a str, &'a str),
    net: &'a str,
    x: f64,
    y: f64,
    rx: f64,
    ry: f64,
    corner: f64,
}
#[derive(Clone, Copy)]
struct Trace<'a> {
    net: &'a str,
    a: (f64, f64),
    b: (f64, f64),
    radius: f64,
}
impl Land<'_> {
    fn gap(&self, t: &Trace) -> f64 {
        // The distance from a point moving on a segment to an axis-aligned
        // rectangle is convex. Evaluate the segment ends and projections of
        // all four corners. Check for an interior crossing by slab clipping.
        let (ax, ay) = (t.a.0 - self.x, t.a.1 - self.y);
        let (dx, dy) = (t.b.0 - t.a.0, t.b.1 - t.a.1);
        let (mut lo, mut hi) = (0f64, 1f64);
        for (x, d, r) in [(ax, dx, self.rx), (ay, dy, self.ry)] {
            if d == 0. {
                if x.abs() > r {
                    hi = -1.;
                }
            } else {
                let u = (-r - x) / d;
                let v = (r - x) / d;
                lo = lo.max(u.min(v));
                hi = hi.min(u.max(v));
            }
        }
        if lo <= hi {
            return -t.radius - self.corner;
        }
        let point = |x: f64, y: f64| {
            (x.abs() - self.rx)
                .max(0.)
                .hypot((y.abs() - self.ry).max(0.))
        };
        let mut best = point(ax, ay).min(point(ax + dx, ay + dy));
        if dx != 0. || dy != 0. {
            for x in [-self.rx, self.rx] {
                for y in [-self.ry, self.ry] {
                    let f = (((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)).clamp(0., 1.);
                    best = best.min((x - ax - f * dx).hypot(y - ay - f * dy));
                }
            }
        }
        best - t.radius - self.corner
    }
}
fn main() {
    let raw = fs::read_to_string("geom").unwrap();
    let mut pads = vec![];
    let mut old = vec![];
    for s in raw.lines() {
        let v: Vec<_> = s.split_whitespace().collect();
        let nm = |i: usize| v[i].parse::<i64>().unwrap() as f64;
        if v[0] == "P" && v[9] == "1" {
            assert_eq!(v[8], "F");
            pads.push(Land {
                pin: (v[2], v[3]),
                net: v[1],
                x: nm(4),
                y: nm(5),
                rx: nm(6) / 2. - nm(10),
                ry: nm(7) / 2. - nm(10),
                corner: nm(10),
            });
        } else if v[0] == "T" && matches!(v[2], "F" | "X") {
            old.push(Trace {
                net: v[1],
                a: (nm(3), nm(4)),
                b: (nm(5), nm(6)),
                radius: nm(7) / 2.,
            });
        }
    }
    assert_eq!(pads.len(), 171);
    let mut minimum = f64::INFINITY;
    let mut pairs = 0;
    for p in &pads {
        for t in &old {
            if p.net == t.net {
                continue;
            }
            let gap = p.gap(t);
            assert!(
                gap >= 200000.,
                "{:?} near {}, gap {} mm",
                p.pin,
                t.net,
                gap / 1e6
            );
            minimum = minimum.min(gap);
            pairs += 1;
        }
    }
    let ground = *pads.iter().find(|p| p.pin == ("C173", "2")).unwrap();
    let via = old
        .iter()
        .find(|t| t.net == "ct_mon" && t.a == (23800000., 154865000.) && t.a == t.b)
        .unwrap();
    let prior = Land {
        x: 23775000.,
        ..ground
    };
    assert_eq!(prior.gap(via), -40000.);
    assert!(ground.gap(via) > 900000.);
    println!("{} proposed pads, {pairs} comparisons to retained tracks and vias. Minimum screened gap {:.6} mm.",pads.len(),minimum/1e6);
    println!(
        "C173.2 to CT_MON via, rounded lands. Before {:.6} mm, after {:.6} mm.",
        prior.gap(via) / 1e6,
        ground.gap(via) / 1e6
    );
}
