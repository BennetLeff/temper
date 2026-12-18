//! Board-space distances in mm. Clip each trace to the union of digital capsules.
//! The 15 degree metric uses only the straight part with projections that overlap.
use std::{collections::BTreeSet, fs};
#[derive(Clone, Copy, Debug)]
struct P(f64, f64);
impl std::ops::Sub for P {
    type Output = Self;
    fn sub(self, b: Self) -> Self {
        Self(self.0 - b.0, self.1 - b.1)
    }
}
impl P {
    fn dot(self, b: P) -> f64 {
        self.0 * b.0 + self.1 * b.1
    }
    fn cross(self, b: P) -> f64 {
        self.0 * b.1 - self.1 * b.0
    }
    fn len(self) -> f64 {
        self.0.hypot(self.1)
    }
    fn unit(self) -> Self {
        let d = self.len();
        assert!(d > 0.);
        Self(self.0 / d, self.1 / d)
    }
}
#[derive(Debug)]
struct Wire<'a> {
    name: &'a str,
    layer: &'a str,
    a: P,
    b: P,
    r: f64,
}
impl Wire<'_> {
    fn via(&self) -> bool {
        self.layer == "via"
    }
    fn dist(&self, p: P) -> f64 {
        let d = self.b - self.a;
        if (p - self.a).dot(d) <= 0. {
            return (p - self.a).len();
        }
        if (p - self.b).dot(d) >= 0. {
            return (p - self.b).len();
        }
        (p - self.a).cross(d.unit()).abs()
    }
    fn gap(&self, q: &Wire) -> f64 {
        let a = self.b - self.a;
        let b = q.b - q.a;
        let det = a.cross(b);
        if det != 0. {
            let e = q.a - self.a;
            if (0.0..=1.).contains(&(e.cross(b) / det)) && (0.0..=1.).contains(&(e.cross(a) / det))
            {
                return -self.r - q.r;
            }
        }
        self.dist(q.a)
            .min(self.dist(q.b))
            .min(q.dist(self.a))
            .min(q.dist(self.b))
            - self.r
            - q.r
    }
}
type Interval = (f64, f64);
fn band(origin: f64, rate: f64, low: f64, high: f64) -> Interval {
    if rate.abs() < 1e-12 {
        return if (low..=high).contains(&origin) {
            (f64::NEG_INFINITY, f64::INFINITY)
        } else {
            (1., 0.)
        };
    }
    let u = (low - origin) / rate;
    let v = (high - origin) / rate;
    (u.min(v), u.max(v))
}
fn clip(t: &Wire, q: &Wire, gap: f64, near: &mut Vec<Interval>, parallel: &mut Vec<Interval>) {
    let d = t.b - t.a;
    let v = d.unit();
    let r = t.r + q.r + gap;
    let mut add = |a: f64, b: f64, straight: bool| {
        let range = (a.max(0.), b.min(d.len()));
        if range.0 < range.1 {
            near.push(range);
            if straight {
                parallel.push(range)
            }
        }
    };
    for p in [q.a, q.b] {
        let offset = p - t.a;
        let h2 = r * r - offset.cross(v).powi(2);
        if h2 > 0. {
            let x = offset.dot(v);
            add(x - h2.sqrt(), x + h2.sqrt(), false)
        }
        if q.via() {
            return;
        }
    }
    let e = q.b - q.a;
    let w = e.unit();
    let start = t.a - q.a;
    let a = band(start.dot(w), v.dot(w), 0., e.len());
    let b = band(start.cross(w), v.cross(w), -r, r);
    add(
        a.0.max(b.0),
        a.1.min(b.1),
        v.dot(w).abs() >= 15_f64.to_radians().cos(),
    );
}
fn union(mut spans: Vec<Interval>) -> f64 {
    spans.sort_by(|a, b| a.0.total_cmp(&b.0));
    let (mut end, mut total) = (0_f64, 0.);
    for (l, h) in spans {
        total += (h - end.max(l)).max(0.);
        end = end.max(h);
    }
    total
}
fn parse(s: &str) -> Vec<Wire<'_>> {
    s.lines()
        .map(|line| {
            let c: Vec<_> = line.split('\t').collect();
            assert_eq!(c.len(), 9);
            let mm = |i: usize| c[i].parse::<i64>().unwrap() as f64 / 1e6;
            let wire = Wire {
                name: c[0],
                layer: c[1],
                a: P(mm(2), mm(3)),
                b: P(mm(4), mm(5)),
                r: mm(6) / 2.,
            };
            if wire.via() {
                assert_eq!((c[6], c[7]), ("600000", "300000"))
            } else {
                assert!((wire.b - wire.a).len() > 0.)
            }
            wire
        })
        .collect()
}
const SPI: [&str; 16] = [
    "RTD_SCK",
    "RTD_SDI",
    "RTD_SDO",
    "RTD_CS_N",
    "RTD2_CS_N",
    "EXT_ADC_CS_N",
    "RTD_DRDY",
    "RTD2_DRDY",
    "rtd_pan.adc-sclk",
    "rtd_pan.adc-sdi",
    "rtd_pan.adc-sdo",
    "rtd_pan.adc-cs_n",
    "rtd_food.adc-sclk",
    "rtd_food.adc-sdi",
    "rtd_food.adc-sdo",
    "rtd_food.adc-cs_n",
];
const UI: [&str; 14] = [
    "UI_CS_EXP_N",
    "UI_CS_OLED_N",
    "UI_DC",
    "UI_MISO",
    "UI_MOSI",
    "UI_SCK",
    "J7_CS_EXP_N",
    "J7_CS_OLED_N",
    "J7_DC",
    "J7_MISO",
    "J7_MOSI",
    "J7_SCK",
    "I2C_SCL_BOOT",
    "I2C_SDA",
];
fn main() {
    let data = fs::read_to_string("analog.txt").unwrap();
    let analog: BTreeSet<_> = data.lines().collect();
    assert_eq!(analog.len(), 22);
    let mut rows = String::from(
        "board\tanalog_net\tx_mm\ty_mm\tother_net\tx2_mm\ty2_mm\tdrill_gap_mm\tclosest_gnd_mm\n",
    );
    println!("board\tanalog_net\tgroup\ttrace_mm\tclosest_net\tlayer\tclosest_type\tgap_mm\twithin_0.25_mm\twithin_0.50_mm\twithin_1.00_mm\tparallel_0.50_mm");
    for (case, n) in [
        ("reference", 6),
        ("routes", 6),
        ("candidate", 0),
        ("extended", 0),
    ] {
        let input = fs::read_to_string(format!("{case}/geometry.tsv")).unwrap();
        let wires = parse(&input);
        let nets: BTreeSet<_> = wires.iter().map(|o| o.name).collect();
        for name in SPI.iter().chain(&UI).chain(analog.iter()) {
            assert!(nets.contains(name), "missing {name}")
        }
        let vias: Vec<_> = wires.iter().filter(|v| v.via()).collect();
        assert_eq!(vias.len(), 1328);
        let mut violations = 0;
        for v in vias.iter().copied().filter(|v| analog.contains(v.name)) {
            let nearest = vias
                .iter()
                .filter(|q| q.name == "selv_gnd")
                .map(|q| (q.a - v.a).len())
                .fold(f64::INFINITY, f64::min);
            assert!(nearest <= 2.5 + 1e-9, "{} {:?} {nearest}", v.name, v.a);
            for &q in &vias {
                if std::ptr::eq(q, v) {
                    continue;
                }
                let gap = (q.a - v.a).len() - 0.300;
                if gap < 1.2 - 1e-9 {
                    violations += 1
                }
                if gap <= 1.30 + 1e-9 {
                    rows.push_str(&format!(
                        "{case}\t{}\t{:.6}\t{:.6}\t{}\t{:.6}\t{:.6}\t{gap:.6}\t{nearest:.6}\n",
                        v.name, v.a.0, v.a.1, q.name, q.a.0, q.a.1
                    ));
                }
            }
        }
        eprintln!(
            "{case} {} RTD vias, {violations} directed gaps below 1.2 mm",
            vias.iter().filter(|o| analog.contains(o.name)).count()
        );
        assert_eq!(violations, n);
        for &net in &analog {
            for (group, digital) in [("RTD", SPI.as_slice()), ("UI", UI.as_slice())] {
                let q: Vec<_> = wires.iter().filter(|o| digital.contains(&o.name)).collect();
                let mut total = [0.; 4];
                let mut span = 0.;
                let mut best = (f64::INFINITY, "", "", "");
                for t in wires.iter().filter(|t| t.name == net && !t.via()) {
                    span += (t.b - t.a).len();
                    let mut parts: [Vec<Interval>; 3] = Default::default();
                    let mut along = Vec::new();
                    for &x in &q {
                        if x.layer != t.layer && !x.via() {
                            continue;
                        }
                        let gap = t.gap(x);
                        if gap < best.0 {
                            best = (gap, x.name, t.layer, if x.via() { "via" } else { "trace" })
                        }
                        for (i, h) in [0.25, 0.5, 1.].into_iter().enumerate() {
                            if gap <= h {
                                if i == 1 {
                                    clip(t, x, h, &mut parts[i], &mut along)
                                } else {
                                    clip(t, x, h, &mut parts[i], &mut Vec::new())
                                }
                            }
                        }
                    }
                    for (i, s) in parts.into_iter().enumerate() {
                        total[i] += union(s)
                    }
                    total[3] += union(along);
                }
                let [a, b, c, d] = total;
                assert!(a <= b + 1e-9 && b <= c + 1e-9 && d <= b + 1e-9 && c <= span + 1e-9);
                println!("{case}\t{net}\t{group}\t{span:.6}\t{}\t{}\t{}\t{:.6}\t{a:.6}\t{b:.6}\t{c:.6}\t{d:.6}",best.1,best.2,best.3,best.0);
            }
        }
    }
    fs::write("holes.tsv", rows).unwrap();
}
#[cfg(test)]
mod tests {
    use super::*;
    fn sample(a: P, b: P) -> Wire<'static> {
        Wire {
            name: "sample",
            layer: "F.Cu",
            a,
            b,
            r: 0.1,
        }
    }
    #[test]
    fn projection_and_overlap() {
        let t = sample(P(0., 0.), P(10., 0.));
        let q = sample(P(6., 0.4), P(2., 0.4));
        let (mut n, mut p) = (vec![], vec![]);
        for _ in 0..2 {
            clip(&t, &q, 0.3, &mut n, &mut p)
        }
        assert!((union(n) - 4.6).abs() < 1e-9);
        assert!((union(p) - 4.).abs() < 1e-9);
        assert!((t.gap(&q) - 0.2).abs() < 1e-9);
    }
    #[test]
    fn end_and_crossing() {
        let t = sample(P(0., 0.), P(10., 0.));
        let q = sample(P(5., -1.), P(5., 1.));
        let mut v = sample(P(0., 0.), P(0., 0.));
        v.layer = "via";
        let (mut n, mut p) = (vec![], vec![]);
        clip(&t, &q, 0.3, &mut n, &mut p);
        clip(&t, &v, 0.3, &mut n, &mut p);
        assert!((union(n) - 1.5).abs() < 1e-9 && p.is_empty());
        assert!(t.gap(&q) < 0.);
    }
}
