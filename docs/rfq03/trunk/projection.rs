// Project the stored board copper onto XY. No credit for vertical separation.
use std::{collections::BTreeMap, fs};
type P = [f64; 2];
#[derive(Clone, Copy)]
struct Edge<'a> {
    a: P,
    b: P,
    layer: &'a str,
    part: &'a str,
    net: &'a str,
}
impl Edge<'_> {
    fn outer(&self) -> bool {
        matches!(self.layer, "F.Cu" | "B.Cu")
    }
    fn nearest(&self, [x, y]: P) -> P {
        let [u, v] = self.a;
        let (dx, dy) = (self.b[0] - u, self.b[1] - v);
        let q = dx * dx + dy * dy;
        if q == 0. {
            return self.a;
        }
        let t = (((x - u) * dx + (y - v) * dy) / q).clamp(0., 1.);
        [u + t * dx, v + t * dy]
    }
    fn gap(&self, other: &Self) -> (f64, P, P) {
        // No intersection possible. Each segment is on its board's side of the gap.
        [
            (self.a, other.nearest(self.a)),
            (self.b, other.nearest(self.b)),
            (self.nearest(other.a), other.a),
            (self.nearest(other.b), other.b),
        ]
        .map(|(p, q)| ((p[0] - q[0]).hypot(p[1] - q[1]), p, q))
        .into_iter()
        .min_by(|x, y| x.0.total_cmp(&y.0))
        .unwrap()
    }
}
fn read(input: &str) -> [Vec<Edge<'_>>; 2] {
    let mut sides = [Vec::new(), Vec::new()];
    for row in input.lines() {
        let mut f = row.split('\t');
        let id = match f.next().unwrap() {
            "R8" => 0,
            "U61" => 1,
            _ => panic!(),
        };
        let [layer, part, net] = [(); 3].map(|_| f.next().unwrap());
        let mut pts: Vec<P> = f
            .map(|s| {
                let (x, y) = s.split_once(',').unwrap();
                [x, y].map(|v| v.parse::<i64>().unwrap() as f64 / 1e6)
            })
            .collect();
        assert!(pts.len() >= 3);
        pts.push(pts[0]);
        for w in pts.windows(2) {
            let (mut a, mut b) = (w[0], w[1]);
            if b[0] < a[0] {
                std::mem::swap(&mut a, &mut b)
            }
            if b[0] < 0. {
                continue;
            }
            if a[0] < 0. {
                a = [0., a[1] - a[0] * (b[1] - a[1]) / (b[0] - a[0])]
            }
            // World +Y at the back. Keep boundary-crossing edges intact in Y.
            if id == 0 {
                if a[1].max(b[1]) < 76. {
                    continue;
                }
                assert!(a[1].max(b[1]) <= 90.);
            } else {
                if a[1].min(b[1]) > 120. {
                    continue;
                }
                assert!(a[1].min(b[1]) >= 96.);
            }
            if a != b {
                sides[id].push(Edge {
                    a,
                    b,
                    layer,
                    part,
                    net,
                });
            }
        }
    }
    sides
}
fn main() {
    let input = fs::read_to_string("copper.in").unwrap();
    let [r8, u61] = read(&input);
    for (refdes, n) in [("J3", 4), ("J12", 3), ("J15", 5)] {
        for i in 1..=n {
            let pad = format!("{refdes}.{i}");
            assert!(r8.iter().any(|e| e.part == pad && e.outer()));
        }
    }
    let mut rows = BTreeMap::new();
    for x in &r8 {
        let extended = matches!(x.part.split('.').next(), Some("J3" | "J12" | "J15"));
        let limit = if extended { 30. } else { 20. };
        for y in &u61 {
            // All J3/J12/J15 pad outlines are within the R8 strip.
            // U61 points beyond 120 are at least 30 mm from them.
            // For other comparisons the R8 cutoff limits the bound to 20.
            if y.a[0] - x.b[0] >= limit || x.a[0] - y.b[0] >= limit {
                continue;
            }
            let (d, p, q) = x.gap(y);
            if d >= limit {
                continue;
            }
            let mut keep = |key: String| {
                let entry = rows.entry(key).or_insert((f64::INFINITY, String::new()));
                if d < entry.0 - 1e-9 {
                    *entry = (
                        d,
                        format!(
                            "{:.5}\t{}\t{}\t{}\t{:.5}\t{:.5}\t{}\t{}\t{}\t{:.5}\t{:.5}",
                            d,
                            x.layer,
                            x.part,
                            x.net,
                            p[0],
                            p[1],
                            y.layer,
                            y.part,
                            y.net,
                            q[0],
                            q[1]
                        ),
                    );
                }
            };
            if d < 20. {
                keep(format!("power_net_{}", y.net));
                if x.outer() && y.outer() {
                    keep("both_outer".into());
                }
            }
            if x.part.starts_with('J') {
                keep(x.part.split('.').next().unwrap().into());
            }
        }
    }
    assert!((rows["both_outer"].0 > 8.) && rows["power_net_v3v3"].0 < 8.);
    println!("case\tprojected_mm\tR8_layer\tfeature\tnet\tX\tY\tU61_layer\tfeature\tnet\tX\tY");
    for (k, (_, s)) in rows {
        println!("{k}\t{s}");
    }
}
#[test]
fn interior_and_clipping() {
    let [r,p]=read("R8\tF.Cu\tJ3.1\tA\t-10000000,89000000\t10000000,89000000\t0,83000000\nU61\tB.Cu\tpour\tB\t3000000,96000000\t3000000,99000000\t5000000,97000000");
    assert_eq!(r[0].a, [0., 89.]);
    assert_eq!(r[0].gap(&p[0]), (7., [3., 89.], [3., 96.]));
    assert_eq!(p[0].gap(&r[0]).0, 7.);
}
