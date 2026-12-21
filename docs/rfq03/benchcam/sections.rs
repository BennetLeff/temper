// Local dimensions on single-net positive X2 fill regions only. All coordinates
// are millimetres in the top view. No raster, board transforms or assumed arcs.
type P = (f64, f64);
type Edge = (P, P);
fn regions(file: &str, net: &str, n: usize) -> Vec<Edge> {
    let raw = std::fs::read_to_string(format!("section-{file}")).unwrap();
    for tag in ["%LPD*%", "%FSLAX46Y46*%", "%MOMM*%"] {
        assert!(raw.contains(tag));
    }
    assert!(!raw.contains("%LPC"));
    let mut edges = vec![];
    let mut target = false;
    let mut count = 0;
    let mut lines = raw.lines();
    while let Some(s) = lines.next() {
        if s.starts_with("%TO.N,") {
            target = s == format!("%TO.N,{net}*%");
        }
        if s == "%TD*%" || s == "%TD.N*%" {
            target = false;
        }
        if !target || s != "G36*" {
            continue;
        }
        count += 1;
        let mut start = None;
        let mut prev = None;
        loop {
            let t = lines.next().unwrap();
            if t == "G37*" {
                break;
            }
            if t == "G01*" {
                continue;
            }
            let op = if prev.is_some() { "D01*" } else { "D02*" };
            let (x, y) = t
                .strip_suffix(op)
                .unwrap()
                .strip_prefix('X')
                .unwrap()
                .split_once('Y')
                .unwrap();
            let p = (
                x.parse::<i64>().unwrap() as f64 / 1e6,
                -(y.parse::<i64>().unwrap() as f64) / 1e6,
            );
            if let Some(a) = prev {
                if a != p {
                    edges.push((a, p))
                }
            } else {
                start = Some(p);
            }
            prev = Some(p);
        }
        assert!(start.is_some() && start == prev);
    }
    assert_eq!(count, n);
    edges
}
fn sub(a: P, b: P) -> P {
    (a.0 - b.0, a.1 - b.1)
}
fn dot(a: P, b: P) -> f64 {
    a.0 * b.0 + a.1 * b.1
}
fn at(a: P, d: P, t: f64) -> P {
    (a.0 + d.0 * t, a.1 + d.1 * t)
}
fn dist((a, b): Edge) -> f64 {
    let d = sub(a, b);
    d.0.hypot(d.1)
}
// Half-open crossing count. Coincident return edges of KiCad's polygon
// bridges cancel. Require copper between and air just beyond the two ends.
fn inside(edges: &[Edge], (x, y): P) -> bool {
    edges
        .iter()
        .filter(|&&(a, b)| {
            (a.0 > x) != (b.0 > x) && a.1 + (x - a.0) * (b.1 - a.1) / (b.0 - a.0) > y
        })
        .count()
        % 2
        == 1
}
fn report(net: &str, kind: &str, edges: &[Edge], (a, b): Edge) {
    let d = sub(b, a);
    for i in -1..=101 {
        if i != 0 && i != 100 {
            assert_eq!(
                inside(edges, at(a, d, i as f64 / 100.)),
                (1..100).contains(&i),
                "{net} {kind} {a:?} {b:?} {i}"
            );
        }
    }
    println!(
        "{net}\t{kind}\t{:.6}\t{:.6}\t{:.6}\t{:.6}\t{:.6}",
        a.0,
        a.1,
        b.0,
        b.1,
        dist((a, b))
    );
}
fn vertical(edges: &[Edge], x: f64, lo: f64, hi: f64) -> Edge {
    let mut ys = vec![];
    for &(a, b) in edges {
        if (a.0 > x) != (b.0 > x) {
            let y = a.1 + (x - a.0) * (b.1 - a.1) / (b.0 - a.0);
            if y > lo && y < hi {
                ys.push(y);
            }
        }
    }
    ys.sort_by(f64::total_cmp);
    assert_eq!(ys.len(), 2, "{ys:?}");
    ((x, ys[0]), (x, ys[1]))
}
// Clip two disjoint boundary chains to a local window and minimize distance
// over the continuous line segments. Include endpoint-to-interior projections
// in both directions. This is a window measurement, not a global neck search.
fn gap(edges: &[Edge], x: P, y: P, normal: P, split: f64) -> Edge {
    let mut sides = [vec![], vec![]];
    'edge: for &(a, b) in edges {
        let d = sub(b, a);
        let (mut lo, mut hi) = (0.0_f64, 1.0_f64);
        for (p, v, (l, h)) in [(a.0, d.0, x), (a.1, d.1, y)] {
            if v == 0. {
                if p < l || p > h {
                    continue 'edge;
                }
                continue;
            }
            let (s, t) = ((l - p) / v, (h - p) / v);
            lo = lo.max(s.min(t));
            hi = hi.min(s.max(t));
        }
        if lo >= hi {
            continue;
        }
        let (p, q) = (at(a, d, lo), at(a, d, hi));
        let sign = dot(p, normal) > split;
        assert_eq!(sign, dot(q, normal) > split);
        if p != q {
            sides[usize::from(sign)].push((p, q));
        }
    }
    let mut best = None;
    for &(a, b) in &sides[0] {
        for &(c, d) in &sides[1] {
            for (p, u, v, rev) in [
                (a, c, d, false),
                (b, c, d, false),
                (c, a, b, true),
                (d, a, b, true),
            ] {
                let delta = sub(v, u);
                let q = at(
                    u,
                    delta,
                    (dot(sub(p, u), delta) / dot(delta, delta)).clamp(0., 1.),
                );
                let e = if rev { (q, p) } else { (p, q) };
                if best.is_none_or(|old| dist(e) < dist(old)) {
                    best = Some(e);
                }
            }
        }
    }
    let result = best.unwrap();
    for a in [result.0, result.1] {
        assert!(
            a.0 > x.0 + 0.001 && a.0 < x.1 - 0.001 && a.1 > y.0 + 0.001 && a.1 < y.1 - 0.001,
            "truncated window {a:?}"
        );
    }
    result
}
fn main() {
    println!("net\tsection\tX1_mm\tY1_down_mm\tX2_mm\tY2_down_mm\twidth_mm");
    let hv = regions("In1_Cu.g1", "hv_ret", 2);
    let bus = regions("In2_Cu.g2", "bus_p", 1);
    let upper = gap(&hv, (77., 79.), (34., 35.3), (0., 1.), 34.7);
    report("hv_ret", "In1 upper local minimum", &hv, upper);
    report(
        "hv_ret",
        "In1 lower at upper X1",
        &hv,
        vertical(&hv, upper.0 .0, 35.5, 39.),
    );
    report(
        "hv_ret",
        "In1 upper at X78",
        &hv,
        vertical(&hv, 78., 34., 35.3),
    );
    report(
        "hv_ret",
        "In1 lower at X78",
        &hv,
        vertical(&hv, 78., 35.5, 39.),
    );
    report(
        "bus_p",
        "In2 upper at X78",
        &bus,
        vertical(&bus, 78., 25., 28.),
    );
    report(
        "bus_p",
        "In2 diagonal local minimum",
        &bus,
        gap(&bus, (79.9, 81.7), (32., 34.3), (1., 1.), 114.),
    );
    for (net, file) in [("l_filt", "B_Cu.gbl"), ("n_filt", "F_Cu.gtl")] {
        let edges = regions(file, net, 1);
        for x in [120., 123., 131., 135.] {
            report(net, "between studs", &edges, vertical(&edges, x, 14., 17.));
        }
    }
}
