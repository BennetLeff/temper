// Compare the plotted custom apertures with U251, then measure from Gerber
// vertices directly. All distances in nm. This reader only accepts these plots.
use std::{collections::BTreeMap, fs};
type Point = (f64, f64);
type Ring = Vec<Point>;
const LAND: Point = (206500000., 49410000.);
const PIVOT: Point = (123000000., 58000000.);
const DEG: f64 = 0.05;
fn parse(raw: &str, custom: bool, equal: bool) -> (Vec<String>, Vec<Ring>) {
    let mut keep = vec![];
    let mut macros = BTreeMap::new();
    let mut tools = BTreeMap::new();
    let mut active = None;
    let mut rings = vec![];
    let mut lines = raw.lines();
    let mut u4 = false;
    while let Some(l) = lines.next() {
        if let Some(name) = l.strip_prefix("%AMFreePoly") {
            assert!(custom);
            let key = name.strip_suffix('*').unwrap().parse::<usize>().unwrap();
            let def = lines.next().unwrap().strip_suffix(",$1*%").unwrap();
            let v: Vec<_> = def.split(',').collect();
            assert_eq!(&v[..2], ["4", "1"]);
            assert_eq!(v.len(), 5 + 2 * v[2].parse::<usize>().unwrap());
            let nm = |t: &str| {
                let d = t.parse::<f64>().unwrap() * 1e6;
                assert!((d - d.round()).abs() < 1e-6);
                d.round()
            };
            let mut pts: Ring = v[3..]
                .chunks_exact(2)
                .map(|a| (nm(a[0]), -nm(a[1])))
                .collect();
            assert_eq!(pts.first(), pts.last());
            pts.pop();
            if pts.first() == pts.last() {
                pts.pop();
            }
            assert!(macros.insert(key, pts).is_none());
            continue;
        }
        if let Some(t) = l.strip_prefix("%ADD") {
            let n = t.find(|c: char| !c.is_ascii_digit()).unwrap();
            let id = t[..n].parse::<usize>().unwrap();
            if id == 46 || custom && (47..=48).contains(&id) {
                if custom {
                    assert_eq!(&t[n..], format!("FreePoly{},0.000000*%", id - 46));
                } else {
                    assert_eq!(&t[n..], "R,0.900000X0.900000*%");
                }
                assert!(tools.insert(id, id - 46).is_none());
                continue;
            }
            keep.push(format!(
                "%ADD{}{}",
                if custom && id > 48 { id - 2 } else { id },
                &t[n..]
            ));
            continue;
        }
        if l.starts_with("%TO.C,") || l == "%TD*%" {
            u4 = l == "%TO.C,U4*%";
        }
        if let Some(t) = l.strip_prefix('D') {
            let id = t.strip_suffix('*').unwrap().parse::<usize>().unwrap();
            active = tools.get(&id).copied();
            if active.is_some() {
                continue;
            }
            keep.push(format!("D{}*", if custom && id > 48 { id - 2 } else { id }));
            continue;
        }
        if let Some(key) = active.filter(|_| l.starts_with('X')) {
            assert!(u4);
            let (a, b) = l[1..]
                .strip_suffix("D03*")
                .unwrap()
                .split_once("Y-")
                .unwrap();
            let (x, y) = (a.parse::<i64>().unwrap(), b.parse::<i64>().unwrap());
            let i = rings.len();
            let row = [2, 0, 1][i % 3];
            let cx = 205100000 + (i / 3) as i64 * 1400000;
            assert_eq!(
                (x, y),
                (
                    cx - if !custom && row == 2 { 4394 } else { 0 },
                    48010000 + row * 1400000
                )
            );
            let mut ring = vec![];
            if custom {
                let poly = &macros[&key];
                let mut want = vec![];
                let (outer, inner) = if !equal {
                    (400, 135)
                } else if row == 1 {
                    (410, 260)
                } else {
                    (305, 95)
                };
                for side in [-1i64, 1] {
                    let wing = if side < 0 { row > 0 } else { row < 2 };
                    let mut add = |dx: i64, dy: i64| want.push((dx * 1000, side * dy * 1000));
                    for sign in [-1, 1] {
                        add(sign * 470, if wing { 495 } else { 405 });
                        if wing {
                            add(sign * outer, 495);
                            add(sign * inner, 405);
                        }
                    }
                }
                let mut actual: Vec<_> = poly.iter().map(|&(a, b)| (a as i64, b as i64)).collect();
                want.sort_by_key(|&(x, y)| if y < 0 { (0, x) } else { (1, -x) });
                let pos = actual
                    .iter()
                    .position(|&p| p == want[0])
                    .expect("wrong contour");
                actual.rotate_left(pos);
                if actual[1] != want[1] {
                    actual[1..].reverse();
                }
                assert_eq!(actual, want, "wrong contour");
                ring = poly
                    .iter()
                    .map(|&(a, b)| (x as f64 + a, y as f64 + b))
                    .collect();
            }
            rings.push(ring);
        } else {
            keep.push(l.to_owned());
        }
    }
    assert_eq!(rings.len(), 9);
    assert_eq!(macros.len(), if custom { 3 } else { 0 });
    assert_eq!(tools.len(), if custom { 3 } else { 1 });
    (keep, rings)
}
fn diff(a: Point, b: Point) -> Point {
    (a.0 - b.0, a.1 - b.1)
}
fn dot(a: Point, b: Point) -> f64 {
    a.0 * b.0 + a.1 * b.1
}
fn len(a: Point) -> f64 {
    a.0.hypot(a.1)
}
fn rotate(p: Point, deg: f64) -> Point {
    let (x, y) = diff(p, PIVOT);
    let (s, c) = deg.to_radians().sin_cos();
    (PIVOT.0 + x * c + y * s, PIVOT.1 - x * s + y * c)
}
fn edges(p: &[Point]) -> impl Iterator<Item = (Point, Point)> + '_ {
    p.iter().copied().zip(p.iter().copied().cycle().skip(1))
}
fn area(p: &[Point]) -> i64 {
    edges(p)
        .map(|(a, b)| a.0 as i64 * b.1 as i64 - a.1 as i64 * b.0 as i64)
        .sum::<i64>()
        .abs()
        / 2
}
fn extent(p: &[Point]) -> [f64; 4] {
    let mut b = [
        f64::INFINITY,
        f64::INFINITY,
        f64::NEG_INFINITY,
        f64::NEG_INFINITY,
    ];
    for &(x, y) in p {
        b = [b[0].min(x), b[1].min(y), b[2].max(x), b[3].max(y)];
    }
    b
}
// Lower bound on distance from a continuously rotating hole center to
// each straight edge. Project both chord endpoints and both edge endpoints
// on a separating axis. The intervening arc bows by at most r*theta²/8.
// A positive bound also rules out entry into a polygon from outside.
fn clearance(p: &[Point], hole: Point) -> (f64, f64) {
    let b = extent(p);
    assert!(hole.0 < b[0] || hole.1 < b[1] || hole.0 > b[2] || hole.1 > b[3]);
    let mut low = f64::INFINITY;
    let mut high = low;
    let step = 2. * DEG / 64.;
    let bow = len(diff(hole, PIVOT)) * step.to_radians().powi(2) / 8.;
    let mut u = rotate(hole, -DEG);
    for k in 1..=64 {
        let v = rotate(hole, -DEG + k as f64 * step);
        let m = ((u.0 + v.0) / 2., (u.1 + v.1) / 2.);
        for (a, b) in edges(p) {
            let d = diff(b, a);
            let delta = |q| {
                let t = (dot(diff(q, a), d) / dot(d, d)).clamp(0., 1.);
                diff(q, (a.0 + t * d.0, a.1 + t * d.1))
            };
            let n = delta(m);
            assert!(len(n) > 0.);
            let separation = dot(diff(u, a), n).min(dot(diff(v, a), n)) - dot(d, n).max(0.);
            low = low.min(separation / len(n) - bow);
            high = high.min(len(delta(u))).min(len(delta(v)));
        }
        u = v;
    }
    (low - 200000., high - 200000.)
}
fn evaluate(rings: &[Ring], art: &str, equal: bool) -> (i64, i64, i64) {
    let mut holes = vec![];
    let mut count = 0;
    for l in art.lines().filter(|l| l.starts_with("ViaDrill\t")) {
        let f: Vec<_> = l.split_whitespace().collect();
        assert_eq!((f[1], f[4]), ("Plated", "300000"));
        let h = (f[2].parse().unwrap(), f[3].parse().unwrap());
        count += 1;
        if len(diff(h, LAND)) < 4000000. {
            holes.push(h);
        }
    }
    assert_eq!(count, 1328);
    // A vertex stays inside 1.95 mm per axis. Any hole center 4 mm
    // or more from the land center is >1 mm from the moved openings.
    let mut total = 0;
    let mut web = f64::INFINITY;
    let mut land = web;
    let mut drill = web;
    println!("index\tarea_nm2\tland_nm\tdrill_nm\tdrill_witness_upper_nm");
    for (i, p) in rings.iter().enumerate() {
        let a = area(p);
        assert_eq!(
            a,
            if equal {
                810000000000
            } else if i % 3 == 2 {
                834300000000
            } else {
                797850000000
            }
        );
        total += a;
        let r = extent(p);
        for prev in &rings[..i] {
            let q = extent(prev);
            web = web.min(
                (r[0] - q[2])
                    .max(q[0] - r[2])
                    .max(0.)
                    .hypot((r[1] - q[3]).max(q[1] - r[3]).max(0.)),
            );
        }
        let mut edge = f64::INFINITY;
        for &v in p {
            let w = diff(v, PIVOT);
            assert!(w.0.abs().min(w.1.abs()) > len(w) * DEG.to_radians());
            for sign in [-1., 1.] {
                let (x, y) = diff(rotate(v, sign * DEG), LAND);
                edge = edge.min(1950000. - 50000. - x.abs().max(y.abs()));
            }
        }
        let mut d = f64::INFINITY;
        let mut upper = d;
        for &h in &holes {
            let (l, u) = clearance(p, h);
            d = d.min(l);
            upper = upper.min(u);
        }
        assert!(upper >= d - 0.001 && upper - d < 1.);
        land = land.min(edge);
        drill = drill.min(d);
        println!(
            "{i}\t{a}\t{}\t{}\t{}",
            edge.floor() as i64 - 1,
            d.floor() as i64 - 1,
            upper.ceil() as i64 + 1
        );
    }
    assert_eq!(total, 7290000000000i64);
    (
        land.floor() as i64 - 1,
        drill.floor() as i64 - 1,
        web as i64,
    )
}
fn read(name: &str) -> String {
    fs::read_to_string(name).unwrap()
}
fn main() {
    let equal = match std::env::args().nth(1).as_deref() {
        Some("equal") => true,
        Some("uniform") => false,
        _ => panic!("profile"),
    };
    let land = read("rim.nm");
    assert_eq!(
        land.lines()
            .filter(|line| line.ends_with("\tU4.41"))
            .collect::<Vec<_>>(),
        ["smd\tselv_gnd\t206500000\t49410000\t3900000\t3900000\t0\tF\tU4.41"]
    );
    let (base, _) = parse(&read("rim.F_Paste.gtp"), false, equal);
    let (actual, rings) = parse(&read("oblong.F_Paste.gtp"), true, equal);
    assert_eq!(base, actual, "unrelated front paste change");
    let (edge, via, web) = evaluate(&rings, &read("rim.art"), equal);
    println!("minimum_nm\t7290000000000\t{edge}\t{via}\tweb={web}");
    assert!(edge >= 20000 && via >= 20000 && web == 410000);
}
