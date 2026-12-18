fn mm(x: &str) -> f64 {
    x.parse::<i64>().unwrap() as f64 / 1e6
}
fn at(row: &[&str], i: usize) -> P {
    P(mm(row[i]), mm(row[i + 1]))
}
fn margin(a: &str, b: &str) -> f64 {
    if include_str!("thermal.txt")
        .lines()
        .any(|s| s == a || s == b)
    {
        0.201
    } else {
        0.151
    }
}
fn end(t: &Wire, p: P) -> Option<P> {
    if (t.a - p).len() == 0. {
        Some(t.b)
    } else if (t.b - p).len() == 0. {
        Some(t.a)
    } else {
        None
    }
}
fn shifted<'a>(t: &Wire<'a>, q: P, p: P) -> Wire<'a> {
    Wire {
        name: t.name,
        layer: t.layer,
        a: q,
        b: if t.via() { q } else { end(t, p).unwrap() },
        r: t.r,
    }
}
struct Land<'a> {
    net: &'a str,
    c: P,
    u: f64,
    v: f64,
    r: f64,
    layer: &'a str,
}
impl Land<'_> {
    fn dist(&self, q: P) -> f64 {
        let P(x, y) = q - self.c;
        (x.abs() - self.u).max(0.).hypot((y.abs() - self.v).max(0.)) - self.r
    }
    fn gap(&self, w: &Wire) -> f64 {
        let mut d = self.dist(w.a).min(self.dist(w.b)) - w.r;
        if (self.c - w.b).len().min((self.c - w.a).len())
            > self.u + self.v + self.r + (w.a - w.b).len() + 1.
        {
            return d;
        }
        for s in [-1., 1.] {
            let a = P(self.c.0 + s * self.u, self.c.1 + s * self.v);
            for b in [P(self.c.0 - s * self.u, a.1), P(a.0, self.c.1 - s * self.v)] {
                d = d.min(w.gap(&Wire {
                    name: self.net,
                    layer: self.layer,
                    a,
                    b,
                    r: self.r,
                }));
            }
        }
        d
    }
}
fn possible(w: &Wire, l: &Wire) -> bool {
    w.via() || l.via() || w.layer == l.layer
}
fn metrics<'a>(t: &Wire, peers: &[&Wire<'a>]) -> BTreeMap<&'a str, [f64; 4]> {
    let mut m = BTreeMap::<&str, Metric>::new();
    for &u in peers {
        if t.name != u.name && possible(t, u) && t.gap(u) <= 0.50000001 {
            m.entry(u.name).or_default().add(t, u);
        }
    }
    m.into_iter().map(|(n, v)| (n, v.result())).collect()
}
fn main() {
    let data = fs::read_to_string("balanced/geometry.tsv").unwrap();
    let wires = parse(&data);
    let locked: Vec<_> = data
        .lines()
        .map(|l| l.split('\t').last().unwrap() != "0")
        .collect();
    let native = fs::read_to_string("post/trial.native").unwrap();
    let analog = fs::read_to_string("analog.txt").unwrap();
    let pads = fs::read_to_string("post/trial.nm").unwrap();
    let lands: Vec<_> = pads
        .lines()
        .filter(|l| !l.starts_with("hole\t"))
        .map(|l| {
            let f: Vec<_> = l.split('\t').collect();
            let r = mm(f[6]);
            Land {
                net: f[1],
                c: at(&f, 2),
                u: mm(f[4]) / 2. - r,
                v: mm(f[5]) / 2. - r,
                r,
                layer: if f[7] == "F" {
                    "F.Cu"
                } else {
                    assert_eq!(f[7], "B");
                    "B.Cu"
                },
            }
        })
        .collect();
    let mut selected = vec![];
    let retained = include_str!("retained.tsv");
    print!("{retained}");
    for row in retained.lines() {
        let f: Vec<_> = row.split('\t').collect();
        selected.push((at(&f, 2), at(&f, 4)));
    }
    for row in native.lines() {
        let f: Vec<_> = row.split('\t').collect();
        let p = at(&f, 0);
        let mut group: Vec<_> = wires
            .iter()
            .enumerate()
            .filter(|(_, w)| end(w, p).is_some())
            .collect();
        if group.len() != 3 || group.iter().any(|(i, _)| locked[*i]) {
            continue;
        }
        group.sort_by_key(|(_, t)| {
            if t.via() {
                0
            } else if t.layer == "F.Cu" {
                1
            } else {
                2
            }
        });
        let [v, front, back] = [group[0].1, group[1].1, group[2].1];
        if !v.via() || front.layer != "F.Cu" || back.layer == "F.Cu" || back.via() {
            continue;
        }
        let net = v.name;
        assert!(group.iter().all(|(_, t)| t.name == net));
        if matches!(net, "selv_gnd" | "v3v3" | "RIM_SENSE")
            || analog.lines().any(|n| n == net)
            || SPI.contains(&net)
            || UI.contains(&net)
        {
            continue;
        }
        let a = end(front, p).unwrap();
        let b = end(back, p).unwrap();
        let adjacent = |t: &Wire, e: P| {
            let mut next = wires
                .iter()
                .filter(|o| o.name == net && o.layer == t.layer)
                .filter_map(|o| end(o, e))
                .filter(|&u| (u - p).len() > 0.);
            let one = next.next();
            if next.next().is_none() {
                one
            } else {
                None
            }
        };
        let left = adjacent(front, a);
        let right = adjacent(back, b);
        let near: Vec<_> = wires
            .iter()
            .filter(|w| group.iter().any(|(_, t)| t.gap(w) < 2.01))
            .collect();
        let pads: Vec<_> = lands
            .iter()
            .filter(|l| l.dist(p) < 1.9 || l.gap(front) < 2. || l.gap(back) < 2.)
            .collect();
        let old = [
            metrics(v, &near),
            metrics(front, &near),
            metrics(back, &near),
        ];
        let mut best = None;
        for i in -24..=24 {
            'scan: for j in -24..=24 {
                let q = P(
                    (p.0 * 1e6 + i as f64 * 50000.).round() / 1e6,
                    (p.1 * 1e6 + j as f64 * 50000.).round() / 1e6,
                );
                let d = (q - p).len();
                if d < 0.149999
                    || d > 1.201
                    || (q - b).len() < 0.3
                    || (q - a).len() > 1.6
                    || front.dist(q) < 0.15
                {
                    continue;
                }
                let growth = (q - a).len() + (q - b).len() - (p - a).len() - (p - b).len();
                if growth > 0.25 + 1e-9 {
                    continue;
                }
                if left.is_some_and(|u| (q - a).dot(u - a) > 1e-10)
                    || right.is_some_and(|u| (q - b).dot(u - b) > 1e-10)
                {
                    continue;
                }
                if selected
                    .iter()
                    .any(|&(c, r)| (q - c).len() < 3. || (q - r).len() < 3.)
                {
                    continue;
                }
                let mut reserve = f64::INFINITY;
                for l in &pads {
                    let dist = l.dist(q);
                    if dist
                        < if l.net == net {
                            0.31
                        } else {
                            0.48_f64.max(0.3 + margin(net, l.net))
                        }
                    {
                        continue 'scan;
                    }
                    reserve = reserve.min(dist - 0.15);
                }
                let mut score = growth.max(0.) + d * 0.08 + (0.25 - reserve).max(0.) * 0.15;
                if best.is_some_and(|(s, _, _, _)| score >= s) {
                    continue;
                }
                let trial = [shifted(v, q, p), shifted(front, q, p), shifted(back, q, p)];
                for (k, t) in trial.iter().enumerate() {
                    for &u in &near {
                        if k == 0 && u.via() && (u.a - p).len() > 0. && (u.a - q).len() < 0.825 {
                            continue 'scan;
                        }
                        if t.name == u.name || !possible(t, u) {
                            continue;
                        }
                        let gap = t.gap(u);
                        let required = margin(net, u.name).max(if k == 0 { 0.17 } else { 0. });
                        if gap < required {
                            continue 'scan;
                        }
                        if gap < 0.5 - 1e-9 && gap + 1e-9 < old[k].get(u.name).map_or(0.5, |r| r[0])
                        {
                            continue 'scan;
                        }
                    }
                    if k > 0
                        && pads.iter().any(|l| {
                            l.net != net && l.layer == t.layer && l.gap(t) < margin(net, l.net)
                        })
                    {
                        continue 'scan;
                    }
                    for (peer, r) in metrics(t, &near) {
                        let m = old[k].get(peer).copied().unwrap_or([0.5, 0., 0., 0.]);
                        if r[2] > m[2] + 1e-9 {
                            continue 'scan;
                        }
                        score += (r[1] - m[1]).max(0.) + (r[3] - m[3]).max(0.);
                    }
                }
                if best.is_none_or(|(s, _, _, _)| score < s) {
                    best = Some((score, q, reserve, growth));
                }
            }
        }
        if let Some((_, q, r, g)) = best {
            println!(
                "{}\t{net}\t{}\t{}\t{:.0}\t{:.0}\t{r:.6}\t{g:.6}\t{}",
                f[3],
                f[0],
                f[1],
                q.0 * 1e6,
                q.1 * 1e6,
                back.layer
            );
            selected.push((p, q));
        }
    }
}

#[cfg(test)]
mod extra {
    use super::*;
    fn w<'a>(name: &'a str, a: P, b: P) -> Wire<'a> {
        Wire {
            name,
            layer: "F.Cu",
            a,
            b,
            r: 0.075,
        }
    }
    #[test]
    fn pad_crossing() {
        let l = Land {
            net: "a",
            c: P(0., 0.),
            layer: "F.Cu",
            r: 0.1,
            u: 0.7,
            v: 0.1,
        };
        assert!(l.gap(&w("b", P(0., -1.), P(0., 1.))) < 0.);
        assert!((l.gap(&w("b", P(-1., 0.5), P(1., 0.5))) - 0.225).abs() < 1e-9);
    }
    #[test]
    fn crossed_and_parallel() {
        let t = w("a", P(0., 0.), P(3., 0.));
        let other = w("b", P(1., -2.), P(1., 2.));
        assert!(t.gap(&other) < 0.);
        let close = w("b", P(1., 0.5), P(4., 0.5));
        let spans = metrics(&t, &[&close]);
        assert!((spans["b"][2] - 2.).abs() < 1e-9);
    }
    #[test]
    fn thermal() {
        for (a, b) in [
            ("COIL_HOT", "bay_node"),
            ("bay_node", "COIL_HOT"),
            ("HS_REF", "v3v3"),
        ] {
            assert_eq!(margin(a, b), 0.201);
        }
        assert_eq!(margin("COIL_HOT_OTHER", "bay_node"), 0.151);
    }
    #[test]
    fn stationary_end() {
        let p = P(1., 3.);
        let q = P(1.2, 3.2);
        let b = P(1.6, 3.6);
        for t in [w("a", p, b), w("a", b, p)] {
            let u = shifted(&t, q, p);
            assert_eq!((u.b - b).len(), 0.);
            assert_eq!((u.a - q).len(), 0.);
        }
    }
}
