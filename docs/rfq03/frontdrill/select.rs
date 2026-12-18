// All source records are integer nm. Computation below uses mm.
use std::{env, fs};
type P = (f64, f64);
fn diff(a: P, b: P) -> P {
    (a.0 - b.0, a.1 - b.1)
}
fn length(p: P) -> f64 {
    p.0.hypot(p.1)
}
fn gap(p: P, a: P, b: P) -> f64 {
    let (x, y) = diff(b, a);
    let (u, v) = diff(p, a);
    if a == b {
        return length((u, v));
    }
    let t = ((u * x + v * y) / (x * x + y * y)).clamp(0., 1.);
    length((u - t * x, v - t * y))
}
fn parse(s: &str) -> f64 {
    s.parse::<i64>().unwrap() as f64 / 1e6
}
fn point(r: &[&str], i: usize) -> P {
    (parse(r[i]), parse(r[i + 1]))
}
fn main() {
    let src = env::args().nth(1).unwrap();
    let load = |f: &str| fs::read_to_string(format!("{src}/{f}")).unwrap();
    let file = load("balanced/geometry.tsv");
    let native = load("post/trial.native");
    let pads = load("post/trial.nm");
    let rows = |s: &str| s.split('\t').count();
    let lines: Vec<_> = file
        .lines()
        .map(|l| {
            assert_eq!(rows(l), 9);
            l.split('\t').collect::<Vec<_>>()
        })
        .collect();
    let lands: Vec<_> = pads
        .lines()
        .filter(|l| !l.starts_with("hole\t"))
        .map(|l| l.split('\t').collect::<Vec<_>>())
        .collect();
    assert_eq!((lines.len(), native.lines().count()), (7022, 193));
    let thermal = |name: &str| include_str!("thermal.txt").lines().any(|n| n == name);
    let margin = |a: &str, b: &str| {
        if thermal(a) || thermal(b) {
            0.201
        } else {
            0.151
        }
    };
    let mut selected = vec![];
    for raw in native.lines() {
        let f: Vec<_> = raw.split('\t').collect();
        let p = point(&f, 0);
        let via = lines
            .iter()
            .find(|r| r[1] == "via" && point(r, 2) == p)
            .unwrap();
        let net = via[0];
        if via[8] != "0" || net == "v3v3" || net == "selv_gnd" {
            continue;
        }
        let mut joins = vec![];
        for r in &lines {
            if r[1] == "via" {
                continue;
            }
            let (a, b) = (point(r, 2), point(r, 4));
            if a == p || b == p {
                assert_eq!(r[0], net);
                joins.push((r[1], if a == p { b } else { a }, parse(r[6]), r[8]));
            }
        }
        joins.sort_by_key(|q| q.0 != "F.Cu");
        if joins.len() != 2
            || joins[0].0 != "F.Cu"
            || joins[1].0 == "F.Cu"
            || joins.iter().any(|q| q.3 != "0")
        {
            continue;
        }
        let (_, a, w, _) = joins[0];
        let (_, b, _, _) = joins[1];
        let (dx, dy) = diff(b, p);
        if dx != 0. && dy != 0. && (dx.abs() - dy.abs()).abs() > 1e-8 {
            continue;
        }
        let l = length((dx, dy));
        let norm = dx.abs().max(dy.abs());
        for tick in 1..=12 {
            let t = tick as f64 / 10. / norm;
            let round = |x: f64| (x * 1e6).round() / 1e6;
            let q = (round(p.0 + t * dx), round(p.1 + t * dy));
            if t >= 1. || length(diff(q, b)) < 0.3 || length(diff(q, p)) > 1.201 {
                break;
            }
            if length(diff(q, a)) > 1.6 || gap(q, p, a) < 0.15 {
                continue;
            }
            if selected
                .iter()
                .any(|&(c, d)| length(diff(q, c)) < 3. || length(diff(q, d)) < 3.)
            {
                continue;
            }
            // Retain the two-arm no-reversal guard at both stationary endpoints.
            let reverses = |(layer, end): (&str, P)| {
                let mut others = lines
                    .iter()
                    .filter(|r| r[0] == net && r[1] == layer)
                    .filter_map(|r| {
                        let (x, y) = (point(r, 2), point(r, 4));
                        if x == end {
                            Some(y)
                        } else if y == end {
                            Some(x)
                        } else {
                            None
                        }
                    })
                    .filter(|x| *x != p);
                if let Some(other) = others.next() {
                    let (u, v) = diff(q, end);
                    let (x, y) = diff(other, end);
                    return others.next().is_none() && u * x + v * y > 0.;
                }
                false
            };
            if reverses(("F.Cu", a)) || reverses((joins[1].0, b)) {
                continue;
            }
            let mut reserve = f64::INFINITY;
            for r in &lands {
                let (x, y) = diff(q, point(r, 2));
                let rad = parse(r[6]);
                let u = (x.abs() - parse(r[4]) / 2. + rad).max(0.);
                let v = (y.abs() - parse(r[5]) / 2. + rad).max(0.);
                let dist = u.hypot(v) - rad;
                reserve = reserve.min(dist - 0.15);
                if dist
                    < if r[1] == net {
                        0.310
                    } else {
                        0.48f64.max(0.30 + margin(net, r[1]))
                    }
                {
                    reserve = -1.;
                    break;
                }
            }
            if reserve < 0.16 {
                continue;
            }
            let mut ok = true;
            for r in &lines {
                let (u, v) = (point(r, 2), point(r, 4));
                let width = parse(r[6]);
                if r[1] == "via" && u != p && length(diff(u, q)) < 0.825 {
                    ok = false;
                    break;
                }
                if r[0] == net {
                    continue;
                }
                if gap(q, u, v) < 0.47f64.max(0.30 + margin(net, r[0])) + width / 2. {
                    ok = false;
                    break;
                }
                if r[1] == "F.Cu" || r[1] == "via" {
                    let d = gap(a, u, v)
                        .min(gap(q, u, v))
                        .min(gap(u, a, q))
                        .min(gap(v, a, q));
                    if d < margin(net, r[0]) + (w + width) / 2. {
                        ok = false;
                        break;
                    }
                }
            }
            if !ok {
                continue;
            }
            let delta = length(diff(q, a)) + length(diff(q, b)) - length(diff(p, a)) - l;
            assert!(delta < 1e-8);
            println!(
                "{}\t{net}\t{}\t{}\t{:.0}\t{:.0}\t{reserve:.6}\t{delta:.6}\t{}",
                f[3],
                f[0],
                f[1],
                q.0 * 1e6,
                q.1 * 1e6,
                joins[1].0
            );
            selected.push((p, q));
            break;
        }
    }
}
