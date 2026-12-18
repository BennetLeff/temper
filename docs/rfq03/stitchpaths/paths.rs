// All XY coordinates are in mm in the native, Y-down board frame.
use std::{cmp::Reverse, collections::BinaryHeap, env, fs};
#[derive(Clone, Copy, Debug, PartialEq)]
struct P(f64, f64);
impl P {
    fn d(self, p: P) -> f64 {
        (self.0 - p.0).hypot(self.1 - p.1)
    }
    fn towards(self, p: P, r: f64) -> P {
        let t = r / self.d(p);
        P(self.0 + (p.0 - self.0) * t, self.1 + (p.1 - self.1) * t)
    }
    fn dist(self, a: P, b: P) -> f64 {
        if a == b {
            return self.d(a);
        }
        let (dx, dy) = (b.0 - a.0, b.1 - a.1);
        let t = (((self.0 - a.0) * dx + (self.1 - a.1) * dy) / (dx * dx + dy * dy)).clamp(0., 1.);
        self.d(P(a.0 + t * dx, a.1 + t * dy))
    }
}
fn side(a: P, b: P, p: P) -> f64 {
    (b.0 - a.0) * (p.1 - a.1) - (b.1 - a.1) * (p.0 - a.0)
}
fn gap(a: P, b: P, u: P, v: P) -> f64 {
    if side(a, b, u) * side(a, b, v) < 0. && side(u, v, a) * side(u, v, b) < 0. {
        0.
    } else {
        a.dist(u, v)
            .min(b.dist(u, v))
            .min(u.dist(a, b))
            .min(v.dist(a, b))
    }
}
#[derive(Clone)]
struct Plane {
    edges: Vec<(P, P)>,
    holes: Vec<(P, f64)>,
}
fn num(s: &str) -> f64 {
    s.parse().unwrap()
}
fn parse(text: &str, holes: Vec<(P, f64)>) -> Plane {
    let mut edges = Vec::new();
    for ring in text.lines() {
        let pts: Vec<P> = ring
            .split_whitespace()
            .map(|s| {
                let (x, y) = s.split_once(',').unwrap();
                P(num(x) / 1e6, num(y) / 1e6)
            })
            .collect();
        assert!(pts.len() > 2);
        for (&a, &b) in pts.iter().zip(pts.iter().cycle().skip(1)) {
            if a != b {
                edges.push((a, b));
            }
        }
    }
    Plane { edges, holes }
}
fn drills(path: &str, expected: usize) -> Vec<(P, f64)> {
    let mut tools = vec![0.];
    let mut tool = 0;
    let mut holes = vec![];
    for l in fs::read_to_string(path).unwrap().lines() {
        if let Some(t) = l.strip_prefix('T') {
            if let Some((id, size)) = t.split_once('C') {
                assert_eq!(num(id), tools.len() as f64);
                tools.push(num(size) / 2.);
            } else {
                tool = t.parse().unwrap();
            }
        } else if let Some(xy) = l.strip_prefix('X') {
            let (x, y) = xy.split_once("Y-").unwrap();
            assert!(tool > 0);
            holes.push((P(num(x), num(y)), tools[tool]));
        }
    }
    assert_eq!(holes.len(), expected + 60);
    assert_eq!(holes.iter().filter(|q| q.1 == 0.15).count(), expected);
    holes
}
impl Plane {
    fn inside(&self, p: P) -> bool {
        self.edges
            .iter()
            .filter(|&&(a, b)| {
                (a.1 > p.1) != (b.1 > p.1) && p.0 < a.0 + (p.1 - a.1) * (b.0 - a.0) / (b.1 - a.1)
            })
            .count()
            % 2
            == 1
    }
    fn radius(&self, a: P, b: P) -> f64 {
        let g = self
            .edges
            .iter()
            .map(|&(p, q)| gap(a, b, p, q))
            .fold(10., f64::min);
        self.holes
            .iter()
            .map(|&(p, r)| p.dist(a, b) - r)
            .fold(g, f64::min)
            .max(0.)
    }
    fn local(&self, a: P, b: P, margin: f64) -> Plane {
        let in_box = |u: P, v: P, r: f64| {
            u.0.min(v.0) < a.0.max(b.0) + margin + r
                && u.0.max(v.0) > a.0.min(b.0) - margin - r
                && u.1.min(v.1) < a.1.max(b.1) + margin + r
                && u.1.max(v.1) > a.1.min(b.1) - margin - r
        };
        Plane {
            edges: self
                .edges
                .iter()
                .copied()
                .filter(|&(u, v)| in_box(u, v, 0.))
                .collect(),
            holes: self
                .holes
                .iter()
                .copied()
                .filter(|&(p, r)| in_box(p, p, r))
                .collect(),
        }
    }
}
const STEP: f64 = 0.025;
const PAD: f64 = 2.;
const TOL: f64 = 0.000001;
fn detour(plane: &Plane, a: P, b: P, r: f64) -> Option<Vec<P>> {
    let x0 = a.0.min(b.0) - PAD;
    let y0 = a.1.min(b.1) - PAD;
    let nx = ((a.0 - b.0).abs().mul_add(1., 2. * PAD) / STEP).ceil() as usize + 1;
    let ny = (((a.1 - b.1).abs() + 2. * PAD) / STEP).ceil() as usize + 1;
    let pt = |i: usize| P(x0 + STEP * (i % nx) as f64, y0 + STEP * (i / nx) as f64);
    let ix = |x: f64| (((x - x0) / STEP).round() as usize).min(nx - 1);
    let iy = |y: f64| (((y - y0) / STEP).round() as usize).min(ny - 1);
    let mut open = vec![true; nx * ny];
    // A path between adjacent grid nodes lies within half a diagonal of
    // one endpoint. Remove nodes within this extra distance of any boundary.
    for (p, q, d) in plane
        .edges
        .iter()
        .map(|&(p, q)| (p, q, 0.))
        .chain(plane.holes.iter().map(|&(p, d)| (p, p, d)))
    {
        let limit = d + r + STEP / std::f64::consts::SQRT_2 + TOL;
        for j in iy(p.1.min(q.1) - limit)..=iy(p.1.max(q.1) + limit) {
            for i in ix(p.0.min(q.0) - limit)..=ix(p.0.max(q.0) + limit) {
                let k = j * nx + i;
                if open[k] && pt(k).dist(p, q) < limit {
                    open[k] = false;
                }
            }
        }
    }
    let mut heap = BinaryHeap::new();
    let mut dist = vec![usize::MAX; nx * ny];
    let mut prev = dist.clone();
    for j in iy(a.1 - 0.08)..=iy(a.1 + 0.08) {
        for i in ix(a.0 - 0.08)..=ix(a.0 + 0.08) {
            let k = j * nx + i;
            if open[k] && plane.radius(a, pt(k)) > r + TOL {
                dist[k] = (a.d(pt(k)) * 1e6).round() as usize;
                heap.push(Reverse((dist[k], k)));
            }
        }
    }
    let mut last = None;
    while let Some(Reverse((cost, k))) = heap.pop() {
        if dist[k] != cost {
            continue;
        }
        if pt(k).d(b) < 0.08 && plane.radius(pt(k), b) > r + TOL {
            last = Some(k);
            break;
        }
        for j in (k / nx).saturating_sub(1)..=(k / nx + 1).min(ny - 1) {
            for i in (k % nx).saturating_sub(1)..=(k % nx + 1).min(nx - 1) {
                let m = j * nx + i;
                let new = cost
                    + if k % nx == i || k / nx == j {
                        25000
                    } else {
                        35355
                    };
                if open[m] && dist[m] > new {
                    dist[m] = new;
                    prev[m] = k;
                    heap.push(Reverse((new, m)))
                }
            }
        }
    }
    let mut k = last?;
    let mut path = vec![b];
    while k != usize::MAX {
        path.push(pt(k));
        k = prev[k];
    }
    path.push(a);
    path.reverse();
    // Replace staircases only after checking the entire new capsule.
    let mut out = vec![a];
    let mut i = 0;
    while i + 1 < path.len() {
        let mut j = i + 1;
        while j + 1 < path.len() && plane.radius(path[i], path[j + 1]) > r + TOL {
            j += 1;
        }
        assert!(plane.radius(path[i], path[j]) > r + TOL);
        out.push(path[j]);
        i = j;
    }
    Some(out)
}
// Follow each printed clock centerline to the first exit from a circle
// around the via. If a short leg ends at its SMD centre, continue inside
// that pad only, with an explicit rounded-rectangle containment check.
fn contact(text: &str, pads: &str, net: &str, layer: &str, via: P) -> (P, String) {
    let mut prev = None;
    let mut at = via;
    let mut steps = 0;
    loop {
        let mut next = None;
        for line in text.lines() {
            let f: Vec<_> = line.split_whitespace().collect();
            if f[0] != layer || f[1] != net {
                continue;
            }
            let a = P(num(f[3]) / 1e6, num(f[4]) / 1e6);
            let b = P(num(f[5]) / 1e6, num(f[6]) / 1e6);
            if at != a && at != b {
                continue;
            }
            let pt = if at == a { b } else { a };
            if Some(pt) == prev {
                continue;
            }
            assert!(next.replace(pt).is_none());
            assert_eq!(f[2], "150000");
        }
        let Some(q) = next else {
            let p = via.towards(at, 0.65);
            for row in pads.lines() {
                let f: Vec<_> = row.split('\t').collect();
                if f[0] != "smd"
                    || f[1] != net
                    || f[7] != "F"
                    || layer != "F.Cu"
                    || P(num(f[2]) / 1e6, num(f[3]) / 1e6) != at
                {
                    continue;
                }
                let r = num(f[6]) / 1e6;
                let dx = (p.0 - at.0).abs() - num(f[4]) / 2e6 + r;
                let dy = (p.1 - at.1).abs() - num(f[5]) / 2e6 + r;
                assert!(dx.max(0.).hypot(dy.max(0.)) <= r);
                return (p, f[8].to_string());
            }
            panic!("unresolved anchor {net} {layer} {at:?}");
        };
        if via.d(q) >= 0.65 {
            let mut lo = at;
            let mut hi = q;
            for _ in 0..50 {
                let mid = P((lo.0 + hi.0) / 2., (lo.1 + hi.1) / 2.);
                if via.d(mid) < 0.65 {
                    lo = mid
                } else {
                    hi = mid
                }
            }
            assert!((via.d(hi) - 0.65).abs() < 1e-9);
            return (hi, "stroke".into());
        }
        steps += 1;
        assert!(steps < 10);
        prev = Some(at);
        at = q;
    }
}
// Reconsider farther ground barrels only if their two chords can beat
// the two 150 um witness lengths at the nearest selected barrel.
fn alternatives(rows: &str, dir: &str, planes: &[Plane]) -> String {
    let geo = fs::read_to_string(format!("{dir}/balanced/geometry.tsv")).unwrap();
    let ground: Vec<_> = geo
        .lines()
        .filter_map(|line| {
            let f: Vec<_> = line.split_whitespace().collect();
            (f[0] == "selv_gnd" && f[1] == "via").then(|| P(num(f[2]) / 1e6, num(f[3]) / 1e6))
        })
        .collect();
    assert_eq!(ground.len(), 420);
    assert!(ground
        .iter()
        .all(|&p| planes.iter().all(|plane| plane.inside(p))));
    let legs: Vec<Vec<_>> = rows
        .lines()
        .skip(1)
        .map(|l| l.split('\t').collect())
        .filter(|r: &Vec<_>| r[6] != "radial")
        .collect();
    let mut out=String::from("net\tx_mm\ty_mm\tnearest_mm\talt_x_mm\talt_y_mm\talt_distance_mm\toriginal_sum_mm\talt_sum_mm\n");
    for i in 0..20 {
        let left = &legs[i];
        let right = &legs[i + 20];
        assert_eq!(left[..3], right[..3]);
        let p = P(num(left[1]), num(left[2]));
        let old = P(num(left[4]), num(left[5]));
        let orig = num(left[11]) + num(right[11]);
        let anchors = [left, right].map(|f| P(num(f[7]), num(f[8])));
        for &q in &ground {
            if q == old {
                continue;
            }
            assert!(p.d(q) >= p.d(old) - TOL);
            let low: f64 = anchors.iter().map(|a| (a.d(q) - 0.25).abs()).sum();
            if low > orig + 5. * TOL {
                continue;
            }
            let mut value = 0.;
            for (&a, plane) in anchors.iter().zip(planes) {
                let b = q.towards(a, 0.25);
                let crop = plane.local(a, b, PAD + 0.5);
                assert!(plane.inside(a) && plane.inside(b));
                if crop.radius(a, b) > 0.075 + TOL {
                    value += a.d(b)
                } else if let Some(path) = detour(&crop, a, b, 0.075) {
                    for w in path.windows(2) {
                        assert!(plane.radius(w[0], w[1]) > 0.075);
                        value += w[0].d(w[1]);
                    }
                } else {
                    value = f64::INFINITY;
                    break;
                }
            }
            out.push_str(&format!(
                "{}\t{}\t{}\t{:.6}\t{}\t{}\t{:.6}\t{orig:.6}\t{value:.6}\n",
                left[0],
                left[1],
                left[2],
                p.d(old),
                q.0,
                q.1,
                p.d(q)
            ));
        }
    }
    out
}
fn main() {
    let args: Vec<_> = env::args().collect();
    let pads = fs::read_to_string(format!("{}/post/trial.nm", args[1])).unwrap();
    for (name, dir, count) in [("before", &args[1], 1328), ("after", &args[2], 1335)] {
        let holes = drills(&format!("{dir}/balanced/artwork/controller.drl"), count);
        let traces = fs::read_to_string(format!("{dir}/balanced/artwork/all-strokes.txt")).unwrap();
        let mut witnesses = String::from("net\tx_mm\ty_mm\tplane\tentry\tpoints_nm\n");
        let mut rows=String::from("net\tx_mm\ty_mm\tplane\tground_x_mm\tground_y_mm\tentry\tanchor_x_mm\tanchor_y_mm\tchord_mm\twidth_um\tpath150_mm\tpath100_mm\n");
        let mut planes = Vec::new();
        for layer in ["In1", "In4"] {
            let plane = parse(
                &fs::read_to_string(format!("{name}.{layer}")).unwrap(),
                holes.clone(),
            );
            for row in fs::read_to_string(format!("{name}.tsv"))
                .unwrap()
                .lines()
                .skip(1)
            {
                let f: Vec<_> = row.split_whitespace().collect();
                if f[5] != "1" {
                    continue;
                }
                let signal = P(num(f[1]), num(f[2]));
                let stitch = P(num(f[6]), num(f[7]));
                for pt in [signal, stitch] {
                    assert_eq!(
                        holes
                            .iter()
                            .filter(|&&(q, d)| d == 0.15 && pt.d(q) < 0.00071)
                            .count(),
                        1
                    )
                }
                assert!(!plane.inside(signal) && plane.inside(stitch));
                let trace = if layer == "In1" {
                    f[3..5]
                        .iter()
                        .find(|&&s| matches!(s, "F.Cu" | "In2.Cu"))
                        .unwrap()
                } else {
                    f[3..5]
                        .iter()
                        .find(|&&s| matches!(s, "B.Cu" | "In3.Cu"))
                        .unwrap()
                };
                let end = contact(&traces, &pads, f[0], trace, signal);
                for (a, entry) in [(signal.towards(stitch, 0.6), "radial".to_string()), end] {
                    let b = stitch.towards(a, 0.25);
                    let local = plane.local(a, b, PAD + 0.5);
                    let inside = plane.inside(a) && plane.inside(b);
                    let radius = if inside { local.radius(a, b) } else { 0. };
                    let run = |r: f64| {
                        if radius > r + TOL {
                            return Ok((a.d(b), vec![a, b]));
                        }
                        if !inside || local.radius(a, a) <= r + TOL || local.radius(b, b) <= r + TOL
                        {
                            return Err("endpoint");
                        }
                        if let Some(path) = detour(&local, a, b, r) {
                            let len: f64 = path.windows(2).map(|v| v[0].d(v[1])).sum();
                            assert!(len + TOL >= a.d(b));
                            return Ok((len, path));
                        }
                        Err("unresolved")
                    };
                    let width = (2000. * (radius - TOL).max(0.)).floor() as u64;
                    // Recheck the published integer-nanometre vertices against the full
                    // plane and every drilled hole. A grid witness alone is insufficient.
                    let (wide, path) = run(0.075).expect("missing 150 um witness");
                    let vertices: Vec<_> = path
                        .iter()
                        .map(|&P(x, y)| ((x * 1e6).round() as i64, (y * 1e6).round() as i64))
                        .collect();
                    let published: Vec<_> = vertices
                        .iter()
                        .map(|&(x, y)| P(x as f64 / 1e6, y as f64 / 1e6))
                        .collect();
                    assert!(plane.inside(published[0]));
                    for w in published.windows(2) {
                        assert!(plane.radius(w[0], w[1]) > 0.075);
                    }
                    let coords = vertices
                        .iter()
                        .map(|(x, y)| format!("{x},{y}"))
                        .collect::<Vec<_>>()
                        .join(" ");
                    witnesses.push_str(&format!(
                        "{}\t{}\t{}\t{layer}\t{entry}\t{coords}\n",
                        f[0], f[1], f[2]
                    ));

                    let thin = run(0.050).map_or(wide, |(x, _)| x.min(wide));

                    rows.push_str(&format!("{}\t{}\t{}\t{layer}\t{}\t{}\t{entry}\t{:.6}\t{:.6}\t{:.6}\t{width}\t{}\t{}\n",f[0],f[1],f[2],f[6],f[7],a.0,a.1,a.d(b),format_args!("{wide:.6}"),format_args!("{thin:.6}")));
                }
            }
            planes.push(plane);
        }
        if name == "after" {
            fs::write("alternatives.tsv", alternatives(&rows, dir, &planes)).unwrap();
        }
        assert_eq!(rows.lines().count(), 81);
        fs::write(format!("{name}.paths"), rows).unwrap();
        fs::write(format!("{name}.vertices"), witnesses).unwrap();
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn outline() -> Plane {
        parse("0,0 4000000,0 4000000,4000000 0,4000000\n2000000,500000 2100000,500000 2100000,3500000 2000000,3500000",vec![])
    }
    #[test]
    fn convex_endpoints_do_not_prove_visibility() {
        let plane = outline();
        let (p, q) = (P(1.1, 1.2), P(2.9, 2.5));
        assert!(plane.inside(p) && plane.inside(q));
        assert!(!plane.inside(P(2.05, 1.5)));
        assert_eq!(plane.radius(p, q), 0.);
        let path = detour(&plane, p, q, 0.075).unwrap();
        assert!(path.len() > 2);
        assert!(path.windows(2).all(|w| plane.radius(w[0], w[1]) > 0.075));
    }
    #[test]
    fn no_witness_through_sealed_wall() {
        let mut plane = outline();
        plane.edges.push((P(2., 0.), P(2., 4.)));
        assert!(detour(&plane, P(1., 1.), P(3., 2.), 0.075).is_none());
    }
    #[test]
    fn drain_drill_matters_inside_fill() {
        let mut plane = outline();
        let a = P(0.5, 2.);
        let b = P(1.5, 2.);
        assert!(plane.radius(a, b) > 0.45);
        plane.holes.push((P(1., 2.22), 0.15));
        assert!((plane.radius(a, b) - 0.07).abs() < 1e-8);
        assert!(detour(&plane, a, b, 0.075).is_some());
    }
    #[test]
    fn diagonal_and_tangent() {
        let a = P(1.1, 1.3);
        let b = P(2.1, 2.3);
        assert_eq!(gap(a, b, P(1.6, 1.4), P(1.6, 1.9)), 0.);
        assert_eq!(gap(a, b, b, P(2.8, 3.4)), 0.);
        assert!((gap(a, b, P(1.1, 1.6), P(2.1, 2.6)) - 0.3 / 2f64.sqrt()).abs() < 1e-8);
    }
}
