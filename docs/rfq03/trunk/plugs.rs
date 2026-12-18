// R8 component boxes in board-local mm. Extract only vertically above the board.
use std::{collections::BTreeMap, env, fs};
#[derive(Clone, Copy)]
struct Bounds {
    lo: [f64; 3],
    hi: [f64; 3],
}
impl Bounds {
    fn gap(self, b: Self) -> f64 {
        (0..3)
            .map(|i| {
                (self.lo[i] - b.hi[i])
                    .max(b.lo[i] - self.hi[i])
                    .max(0.)
                    .powi(2)
            })
            .sum::<f64>()
            .sqrt()
    }
    fn expand(self, d: f64) -> Self {
        Self {
            lo: self.lo.map(|x| x - d),
            hi: self.hi.map(|x| x + d),
        }
    }
    fn lift(mut self) -> Self {
        self.hi[2] += 30.;
        self
    }
}
fn main() {
    let input = fs::read_to_string(env::args().nth(1).unwrap()).unwrap();
    let mut boxes = BTreeMap::new();
    for line in input.lines().filter(|l| l.starts_with("r8\t")) {
        let f: Vec<_> = line.split('\t').collect();
        let point = |a: [usize; 3]| a.map(|i| f[i].parse::<f64>().unwrap());
        let body = Bounds {
            lo: point([3, 4, 7]),
            hi: point([5, 6, 8]),
        };
        assert!((0..3).all(|i| body.hi[i] > body.lo[i]));
        assert!(boxes.insert(f[1], body).is_none());
    }
    assert_eq!(boxes.len(), 343);
    println!("R8\tobject\tnearest\tgap_mm\tC43_mm\tC44_mm\tmax_extra_to_1mm");
    for (refdes, width) in [
        ("J3", 12.3),
        ("J9", 12.3),
        ("J10", 9.8),
        ("J12", 9.8),
        ("J15", 14.8),
    ] {
        let fixed = boxes[refdes];
        let [x, y] = [0, 1].map(|i| (fixed.lo[i] + fixed.hi[i]) / 2.);
        let top = 1.51 + 9.8;
        let plug = Bounds {
            lo: [x - width / 2., y - 2.85, top - 7.75],
            hi: [x + width / 2., y + 2.85, top],
        };
        assert!((fixed.hi[0] - fixed.lo[0] - width - 0.1).abs() < 0.00001);
        for (label, a) in [
            ("header", fixed),
            ("plug_lift", plug.lift()),
            ("plug_lift_plus_0.5", plug.lift().expand(0.5)),
        ] {
            let (g, n) = boxes
                .iter()
                .filter(|(key, _)| **key != refdes)
                .map(|(k, b)| (a.gap(*b), k))
                .min_by(|a, b| a.partial_cmp(b).unwrap())
                .unwrap();
            let c43 = a.gap(boxes["C43"]);
            let c44 = a.gap(boxes["C44"]);
            if refdes == "J3" {
                if label == "header" {
                    assert!((g - 0.924125).abs() < 1e-6 && g == c43 && c43 == c44);
                } else {
                    assert!(g > 0.);
                }
            }
            // Uniform growth of this one box only. A dash means already below 1 mm.
            let mut allowance = String::from("-");
            if g >= 1. {
                let (mut lo, mut hi) = (0., g);
                for _ in 0..40 {
                    let m = 0.5 * (lo + hi);
                    if boxes
                        .iter()
                        .all(|(key, b)| *key == refdes || a.expand(m).gap(*b) >= 1.)
                    {
                        lo = m;
                    } else {
                        hi = m;
                    }
                }
                allowance = format!("{lo:.6}");
            }
            println!("{refdes}\t{label}\t{n}\t{g:.6}\t{c43:.6}\t{c44:.6}\t{allowance}");
        }
    }
}
