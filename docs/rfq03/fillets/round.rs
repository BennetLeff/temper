// The U274 Gerber reader provides the actual (non-repeated) vertices in nm.
use std::f64::consts::PI;

fn load() -> Vec<Ring> {
    let (reference, _) = parse(&read("rim.F_Paste.gtp"), false, true);
    let (actual, rings) = parse(&read("oblong.F_Paste.gtp"), true, true);
    assert_eq!(reference, actual);
    assert_eq!(
        read("rim.nm")
            .lines()
            .filter(|l| l.ends_with("\tU4.41"))
            .collect::<Vec<_>>(),
        ["smd\tselv_gnd\t206500000\t49410000\t3900000\t3900000\t0\tF\tU4.41"]
    );
    rings
}

fn cross(a: Point, b: Point) -> f64 {
    a.0 * b.1 - a.1 * b.0
}
fn unit(d: Point) -> Point {
    let l = len(d);
    assert!(l > 0.);
    (d.0 / l, d.1 / l)
}
fn step(p: Point, d: Point, t: f64) -> Point {
    (p.0 + t * d.0, p.1 + t * d.1)
}
#[derive(Clone, Copy)]
struct Bend {
    first: Point,
    last: Point,
    half: f64,
}
impl Bend {
    fn setback(self) -> f64 {
        self.half.tan().abs()
    }
    fn excess(self) -> f64 {
        self.setback() - self.half.abs()
    }
    fn inward(self) -> bool {
        self.half < 0.
    }
}
fn bends(p: &[Point]) -> Vec<Bend> {
    let winding = edges(p).map(|(a, b)| cross(a, b)).sum::<f64>().signum();
    let n = p.len();
    let mut out = Vec::new();
    for i in 0..n {
        let a = unit(diff(p[i], p[(i + n - 1) % n]));
        let b = unit(diff(p[(i + 1) % n], p[i]));
        let half = winding * cross(a, b).atan2(dot(a, b)) / 2.;
        assert!(half.abs() <= PI / 4. + 1e-12 && half.abs() > 0.);
        out.push(Bend {
            first: (-a.0, -a.1),
            last: b,
            half,
        });
    }
    assert!((out.iter().map(|v| v.half).sum::<f64>() - PI).abs() < 1e-10);
    out
}
// At the limiting common radius two adjacent arcs consume an entire flat.
fn limit(p: &[Point], b: &[Bend]) -> (f64, f64) {
    edges(p)
        .enumerate()
        .map(|(i, (a, c))| {
            let l = len(diff(a, c));
            (l / (b[i].setback() + b[(i + 1) % p.len()].setback()), l)
        })
        .min_by(|x, y| x.0.total_cmp(&y.0))
        .unwrap()
}

struct Model {
    open: f64,
    perimeter: f64,
    smallest: f64,
    outer: f64,
    inner: f64,
    envelope: Ring,
}
fn model(p: &[Point], radius: f64) -> Model {
    let b = bends(p);
    assert!(
        radius >= 0. && radius <= limit(p, &b).0,
        "overlapping tangencies"
    );
    let mut envelope = vec![];
    let mut outer = 0.;
    let mut inner = 0.;
    let mut perimeter = 0.;
    let mut smallest = f64::INFINITY;
    for (i, (a, c)) in edges(p).enumerate() {
        let v = b[i];
        let straight = len(diff(a, c)) - radius * (v.setback() + b[(i + 1) % p.len()].setback());
        smallest = smallest.min(straight);
        perimeter += straight + 2. * radius * v.half.abs();
        let delta = radius * radius * v.excess();
        if v.inward() && radius > 0. {
            inner += delta;
            // Filling each re-entrant tangent triangle is conservative for
            // every smaller radius. Convex corners only remove aperture.
            envelope.push(step(a, v.first, radius * v.setback()));
            envelope.push(step(a, v.last, radius * v.setback()));
        } else {
            outer += delta;
            envelope.push(a);
        }
    }
    Model {
        open: area(p) as f64 - outer + inner,
        perimeter,
        smallest,
        outer,
        inner,
        envelope,
    }
}
fn safety(rings: &[Ring], r: f64) -> (i64, i64, i64) {
    let mut holes = vec![];
    let mut n = 0;
    for line in read("rim.art")
        .lines()
        .filter(|l| l.starts_with("ViaDrill\t"))
    {
        let f: Vec<_> = line.split_whitespace().collect();
        assert_eq!((f[1], f[4]), ("Plated", "300000"));
        let h = (f[2].parse().unwrap(), f[3].parse().unwrap());
        n += 1;
        if len(diff(h, LAND)) < 4000000. {
            holes.push(h);
        }
    }
    assert_eq!(n, 1328);
    let mut land = f64::INFINITY;
    let mut drill = land;
    let mut web = land;
    for (i, p) in rings.iter().enumerate() {
        let shape = model(p, r).envelope;
        assert_eq!(extent(p), extent(&shape));
        let b = extent(&shape);
        for q in &rings[..i] {
            let a = extent(q);
            web = web.min(
                (a[0] - b[2])
                    .max(b[0] - a[2])
                    .max(0.)
                    .hypot((a[1] - b[3]).max(b[1] - a[3]).max(0.)),
            );
        }
        // Convex hull is unchanged by filling the tangent triangles.
        for &v in p {
            let w = diff(v, PIVOT);
            assert!(w.0.abs().min(w.1.abs()) > len(w) * DEG.to_radians());
            for a in [-DEG, DEG] {
                let (x, y) = diff(rotate(v, a), LAND);
                land = land.min(1950000. - 50000. - x.abs().max(y.abs()));
            }
        }
        for &h in &holes {
            drill = drill.min(clearance(&shape, h).0);
        }
    }
    (
        land.floor() as i64 - 1,
        drill.floor() as i64 - 1,
        web as i64,
    )
}

fn main() {
    let rings = load();
    let radius_limit = rings
        .iter()
        .map(|p| limit(p, &bends(p)).0)
        .fold(f64::INFINITY, f64::min);
    let rmax = radius_limit.floor();
    let base = safety(&rings, 0.);
    println!("row\tminimum_flat_nm\tmax_common_radius_nm\tlimiting_span_nm");
    for (i, p) in rings[..3].iter().enumerate() {
        let b = bends(p);
        for span in [0, 10000, 20000, 25000, 30000, 40000, 50000, 60000] {
            let (r, edge) = edges(p)
                .enumerate()
                .map(|(k, (a, c))| {
                    let l = len(diff(a, c));
                    (
                        (l - span as f64) / (b[k].setback() + b[(k + 1) % p.len()].setback()),
                        l,
                    )
                })
                .min_by(|a, b| a.0.total_cmp(&b.0))
                .unwrap();
            let max = r.floor();
            assert!(model(p, max).smallest >= span as f64);
            assert!(max + 1. > limit(p, &b).0 || model(p, max + 1.).smallest < span as f64);
            println!("{}\t{span}\t{max}\t{edge}", ["bottom", "top", "middle"][i]);
        }
    }
    println!("radius_cap_nm\tminimum_open_mm2\tmaximum_open_mm2\tminimum_area_ratio_150um");
    for r in [0., 10000., 25000., 40000., rmax] {
        let mut min_open = f64::INFINITY;
        let mut max_open: f64 = 0.;
        let mut min_ratio = f64::INFINITY;
        for p in &rings {
            let v = model(p, r);
            min_open = min_open.min(area(p) as f64 - v.outer);
            max_open = max_open.max(area(p) as f64 + v.inner);
            min_ratio =
                min_ratio.min((area(p) as f64 - v.outer) / (model(p, 0.).perimeter * 150000.));
        }
        println!(
            "{r}\t{:.9}\t{:.9}\t{:.6}",
            (min_open / 1000.).floor() / 1e9,
            (max_open / 1000.).ceil() / 1e9,
            (min_ratio * 1e6).floor() / 1e6
        );
    }
    assert_eq!(base, (20497, 20906, 410000));
    let (land, via, web) = safety(&rings, rmax);
    println!("land_nm\tdrill_nm\tweb_nm\tlast_radius_nm\tfirst_rejected_nm");
    println!("{land}\t{via}\t{web}\t{rmax}\t{}", rmax + 1.);
    assert!(land >= 20000 && via >= 20000 && web == 410000);
    println!("row\tradius_nm\tconvex_loss_mm2\tconcave_gain_mm2\tarea_mm2\tperimeter_mm\tshortest_flat_nm\tarea_ratio_100um\tarea_ratio_120um\tarea_ratio_150um");
    for r in [0., 10000., 20000., 25000., 30000., 40000., 45000., rmax] {
        for (i, p) in rings[..3].iter().enumerate() {
            let v = model(p, r);
            assert_eq!(area(p), 810000000000);
            for other in [i + 3, i + 6] {
                let w = model(&rings[other], r);
                assert_eq!(
                    (v.open, v.perimeter, v.smallest),
                    (w.open, w.perimeter, w.smallest)
                );
            }
            let ratio = |t: f64| v.open / (v.perimeter * t * 1000.);
            println!(
                "{}\t{r}\t{:.9}\t{:.9}\t{:.9}\t{:.9}\t{}\t{:.6}\t{:.6}\t{:.6}",
                ["bottom", "top", "middle"][i],
                v.outer / 1e12,
                v.inner / 1e12,
                v.open / 1e12,
                v.perimeter / 1e6,
                v.smallest.floor(),
                ratio(100.),
                ratio(120.),
                ratio(150.)
            );
        }
    }
    println!("radius_nm\tarea_mm2\tchange_percent\tideal_volume_100um_mm3\tideal_volume_120um_mm3\tideal_volume_150um_mm3");
    for r in [0., 10000., 20000., 25000., 30000., 40000., 45000., rmax] {
        let a = rings.iter().map(|p| model(p, r).open).sum::<f64>() / 1e12;
        println!(
            "{r}\t{a:.9}\t{:.6}\t{:.9}\t{:.9}\t{:.9}",
            100. * (a / 7.29 - 1.),
            a * 0.1,
            a * 0.12,
            a * 0.15
        );
    }
    println!("outward_nm\tland_bound_nm\tdrill_bound_nm\tweb_bound_nm");
    for e in [0, 497, 498, 1000, 5000, 5001, 10000, 20000, 20497] {
        println!("{e}\t{}\t{}\t{}", land - e, via - e, web - 2 * e);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn close(a: f64, b: f64) {
        assert!((a - b).abs() < 1e-9 * a.abs().max(1.));
    }
    #[test]
    fn square_as_disk() {
        let a = [(0., 0.), (100., 0.), (100., 100.), (0., 100.)];
        let circle = model(&a, 50.);
        close(circle.open, 2500. * PI);
        close(circle.perimeter, 100. * PI);
        close(circle.inner, 0.);
        close(limit(&a, &bends(&a)).0, 50.);
    }
    #[test]
    fn inward_corner_adds_opening() {
        let p = [
            (0., 0.),
            (200., 0.),
            (200., 100.),
            (100., 100.),
            (100., 200.),
            (0., 200.),
        ];
        let m = model(&p, 10.);
        let q = 100. * (1. - PI / 4.);
        close(m.inner, q);
        close(m.outer, 5. * q);
        close(m.open, 30000. - 4. * q);
        close(m.perimeter, 800. - 60. * (2. - PI / 2.));
    }
    #[test]
    fn winding_and_paired_slopes() {
        for mut p in load() {
            let v = model(&p, 25000.);
            p.reverse();
            let w = model(&p, 25000.);
            close(v.open, w.open);
            close(v.inner, w.inner);
            close(v.perimeter, w.perimeter);
            close(v.open, 810000000000. - (4. - PI) * 25000f64.powi(2));
            assert!(v.inner > 0.);
        }
    }
    #[test]
    fn actual_flat_limits() {
        let p = load();
        for (i, r) in p.iter().enumerate() {
            let (max, span) = limit(r, &bends(r));
            if i % 3 == 2 {
                assert_eq!(span, 60000.);
                assert_eq!(max.floor(), 46985.);
            } else {
                assert_eq!(span, 165000.);
                assert!(max > 136000.);
            }
            assert!(model(r, 46985.).smallest > 0.);
        }
    }
    #[test]
    #[should_panic(expected = "overlapping tangencies")]
    fn reject_one_more_nm() {
        model(&load()[2], 46986.);
    }
    #[test]
    fn drill_check_includes_added_material() {
        let p = load();
        assert_eq!(safety(&p, 46985.), (20497, 20906, 410000));
        for poly in p {
            let v = model(&poly, 46985.);
            assert!(v.envelope.len() > poly.len());
            assert_eq!(extent(&poly), extent(&v.envelope));
        }
    }
    #[test]
    #[should_panic(expected = "wrong contour")]
    fn reject_modified_slope() {
        let raw = read("oblong.F_Paste.gtp").replace("0.260000", "0.259000");
        parse(&raw, true, true);
    }
}
