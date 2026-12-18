mod outline;
include!("polygon.rs");
mod marks {
    type Point = (i64, i64);
    include!("motion.rs");
    pub fn allowance(p: (f64, f64)) -> f64 {
        assert!(horizontal((p.0 as i64, p.1 as i64)));
        let ((x, y), (u, v)) = (FRONT[0], FRONT[2]);
        let span = ((u - x) as f64).hypot((v - y) as f64);
        assert_eq!((R, DRILL), (50000, 300000));
        (R as f64 * (1. + 2. * (p.0 - u as f64).hypot(p.1 - v as f64) / span)).ceil() + 1.
    }
}
// X movement <= 50 um by U416. For Y allow the entire radial bound.
// Project all four box corners and both edge endpoints onto each axis.
// Any positive separation bounds the Euclidean distance from below.
fn box_gap(h: Point, a: Point, b: Point, ry: f64) -> i64 {
    let mut best = 0;
    let d = diff(b, a);
    for x in [-50000., 50000.] {
        for y in [-ry, ry] {
            let m = (h.0 + x, h.1 + y);
            let t = (dot(diff(m, a), d) / dot(d, d)).clamp(0., 1.);
            let n = diff(m, (a.0 + t * d.0, a.1 + t * d.1));
            let gap =
                (dot(diff(h, a), n) - dot(d, n).max(0.) - 50000. * n.0.abs() - ry * n.1.abs())
                    / len(n);
            best = best.max(gap.floor() as i64 - 1);
        }
    }
    // Integer horizontal separating axis is exact for a vertical wall.
    best.max(((a.0.min(b.0) - h.0).max(h.0 - a.0.max(b.0))) as i64 - 50000) - 150000
}
fn inspect(rings: &[Ring], holes: &[Point], new: bool) {
    let mut web = f64::INFINITY;
    let mut best = [i64::MAX; 5];
    let mut hits = std::collections::BTreeSet::new();
    let wall = if new { 39000 } else { 30000 };
    for (i, poly) in rings.iter().enumerate() {
        assert_eq!(area(poly), 810_000_000_000);
        let [l, t, r, b] = extent(poly);
        for prev in &rings[..i] {
            let q = extent(prev);
            web = web.min(
                (l - q[2])
                    .max(q[0] - r)
                    .max(0.)
                    .hypot((t - q[3]).max(q[1] - b).max(0.)),
            );
        }
        let mut minimum = [i64::MAX; 5];
        let mut upper = f64::INFINITY;
        for &(x, y) in poly {
            // No extremum inside the interval for either coordinate.
            let w = diff((x, y), PIVOT);
            assert!(w.0.abs().min(w.1.abs()) > len(w) * DEG.to_radians());
            for angle in [-DEG, DEG] {
                let p = diff(rotate((x, y), angle), LAND);
                minimum[0] = minimum[0].min(1900000 - p.0.abs().max(p.1.abs()).ceil() as i64 - 1);
            }
            let (u, v) = diff((x, y), LAND);
            minimum[2] = minimum[2]
                .min(1950000 - (u.abs() + 50000.).max(v.abs() + marks::allowance((x, y))) as i64);
        }
        for &h in holes {
            let (low, hi) = clearance(poly, h);
            minimum[1] = minimum[1].min(low.floor() as i64 - 1);
            upper = upper.min(hi);
            let ry = marks::allowance(h);
            for (a, b) in edges(poly) {
                minimum[3] = minimum[3].min(box_gap(h, a, b, ry));
                minimum[4] = minimum[4].min(len(diff(a, b)).floor() as i64);
                // Attain the limiting bound by pure translation to either side.
                if a.0 == b.0
                    && (h.0 - a.0).abs() == (200000 + wall) as f64
                    && (a.1 - h.1) * (b.1 - h.1) <= 0.
                {
                    hits.insert((h.0 as i64, h.1 as i64, (h.0 - a.0) as i64));
                }
            }
        }
        assert!(upper - (minimum[1] as f64) < 3.);
        for j in 0..5 {
            best[j] = best[j].min(minimum[j]);
        }
        println!(
            "{}\t{i}\t810000000000\t{}\t{}\t{}\t{}\t{}",
            if new { "trial" } else { "prior" },
            minimum[0],
            minimum[1],
            minimum[2],
            minimum[3],
            minimum[4]
        );
    }
    eprintln!("{best:?} {web} witnesses {}", hits.len());
    assert_eq!(web, 410000.);
    assert_eq!(hits.len(), 12);
    assert_eq!(best[3], wall);
    assert!(best[2] >= wall && best[4] >= 60000);
    assert!(best[0].min(best[1]) >= if new { 28000 } else { 20000 });
}
fn main() {
    let read = |file| fs::read_to_string(file).unwrap();
    let (prior, p) = parse(&read("old.gtp"), true, true);
    let (new, q) = parse(&read("new.gtp").replace(",\n", ","), true, false);
    assert_eq!(prior, new, "unrelated front paste change");
    let drills = read("art/controller-PTH.drl");
    assert_eq!(drills.lines().filter(|s| *s == "T1C0.300").count(), 1);
    let mut holes = vec![];
    let mut n = 0;
    for line in drills
        .lines()
        .skip_while(|s| *s != "T1")
        .skip(1)
        .take_while(|s| !s.starts_with('T'))
    {
        let (x, y) = line.strip_prefix('X').unwrap().split_once("Y-").unwrap();
        let nm = |v: &str| (v.parse::<f64>().unwrap() * 1e6).round();
        let h = (nm(x), nm(y));
        if len(diff(h, LAND)) < 4000000. {
            holes.push(h);
        }
        n += 1;
    }
    assert_eq!((n, holes.len()), (1335, 14));
    println!("profile\tindex\tarea_nm2\tcenter_land_nm\tcenter_drill_nm\tmarks_land_nm\tmarks_drill_nm\tshortest_edge_nm");
    inspect(&p, &holes, false);
    inspect(&q, &holes, true);
}
