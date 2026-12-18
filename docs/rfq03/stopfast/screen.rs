// Offline regression only. Use the unchanged decoder and veto machine.
mod prior {
    include!("../stopchannel/trial.rs");
    pub fn control() {
        main();
        assert_eq!(decode(0.741865 - 0.02, 0.258135 + 0.02), Released);
    }
    pub fn check(a: f64, b: f64, index: usize) {
        assert_eq!(decode(a, b), [Released, Pressed, Open, Short][index]);
    }
    pub fn pulse(a: f64, b: f64, miss: bool) {
        let decoded = decode(a - 0.02, b + 0.02);
        let mut guard = live();
        guard.event(decoded, true);
        assert_eq!(guard.token(), miss);
        guard.event(Released, true);
        assert_eq!(guard.token(), miss);
    }
}
use std::fs;
fn parallel(r: f64, s: f64) -> f64 {
    r * s / (r + s)
}
#[derive(Clone, Copy)]
struct Pair {
    up: f64,
    down: f64,
    end: f64,
    code: f64,
    lead: f64,
    closed: f64,
    opened: f64,
}
impl Pair {
    fn line(self, mode: usize) -> f64 {
        match mode {
            0 => self.lead + self.end + parallel(self.code, self.closed),
            1 => self.lead + self.end + parallel(self.code, self.opened),
            2 => f64::INFINITY,
            3 => self.lead,
            _ => unreachable!(),
        }
    }
    fn settled(self, mode: usize) -> [f64; 2] {
        let total = self.up + self.down + self.line(mode);
        [1. - self.up / total, self.down / total]
    }
    // Exact solution for the two independent capacitances in nF, time in ns.
    fn step(self, ca: f64, cb: f64, ns: f64) -> [f64; 2] {
        let [a, b] = self.settled(0);
        let [target_a, target_b] = self.settled(1);
        let g = 1. / self.line(1);
        let k = (a - b) * (1. / self.line(0) - g);
        let u = (g + 1. / self.up) / ca;
        let v = (g + 1. / self.down) / cb;
        let disc = ((u - v).powi(2) + 4. * g * g / (ca * cb)).sqrt();
        let slow = -(u + v - disc) / 2.;
        let fast = -(u + v + disc) / 2.;
        let node = |start: f64, target: f64, slope: f64| {
            let d = start - target;
            let c = (slope - fast * d) / disc;
            target + c * (slow * ns).exp() + (d - c) * (fast * ns).exp()
        };
        [node(a, target_a, k / ca), node(b, target_b, -k / cb)]
    }
}
const REF: Pair = Pair {
    up: 300.,
    down: 300.,
    end: 300.,
    code: 910.,
    lead: 0.,
    closed: 0.001,
    opened: 100000.,
};
fn compare() {
    let log = fs::read_to_string("fast.log").unwrap();
    let read = |key: &str| {
        let mut lines = log
            .lines()
            .filter(|l| l.split_whitespace().next() == Some(key));
        let value = lines
            .next()
            .unwrap()
            .split_whitespace()
            .nth(2)
            .unwrap()
            .parse::<f64>()
            .unwrap();
        assert!(lines.next().is_none());
        value
    };
    for (name, pair, ca, cb, miss) in [
        ("n", REF, 10., 10., false),
        (
            "a",
            Pair {
                up: 303.,
                down: 297.,
                end: 297.,
                code: 900.9,
                ..REF
            },
            10.,
            0.5,
            false,
        ),
        (
            "b",
            Pair {
                up: 297.,
                down: 303.,
                end: 297.,
                code: 900.9,
                ..REF
            },
            0.5,
            10.,
            false,
        ),
        ("x", REF, 30., 30., true),
    ] {
        let [a, b] = pair.step(ca, cb, 4000.);
        for (suffix, calc) in [("a", a), ("b", b)] {
            let key = format!("{name}_{suffix}");
            assert!((read(&key) - 3.3 * calc).abs() < 0.00002, "voltage {key}");
        }
        prior::pulse(a, b, miss);
        println!(
            "{name} {ca}/{cb} nF, 4 us extrema or endpoint {a:.6} {b:.6} of rail, hidden={miss}"
        );
    }
    for k in ["nom_a", "nom_b"] {
        let ns = (read(k) - 5e-6) * 1e9;
        let [a, b] = REF.step(10., 10., ns);
        assert!(
            (a - 0.76).abs() < 0.00001 && (b - 0.24).abs() < 0.00001,
            "crossing {k}"
        );
        println!("{k} crossing {ns:.2} ns");
    }
}
// An opening must persist through the full assumed nonideal delay chain.
// No partial-pulse integration or post-release charge tail is credited.
fn completion(cross: f64, comparator_ns: f64) -> f64 {
    let after_logic = cross.ceil() + comparator_ns + 150.;
    let qualified = after_logic + 250.;
    qualified + 100.
}
fn envelope() -> f64 {
    // For A (and symmetrically 1-B), keep B >= 0.10 for the entire opening.
    let min_line = 297. + parallel(900.9, 100000.);
    let max_line = 303. + 919.1 + 20.;
    assert!(0.40 / 303. > 0.50 / min_line);
    assert!(0.50 / max_line > 0.10 / 297.);
    let start = 2. * 297. / (303. + 2. * 297.);
    let floor = (min_line + 303. * 0.10) / (min_line + 303.);
    let tau = parallel(min_line, 303.) * 10.;
    let t = tau * ((floor - start) / (floor - 0.76)).ln();
    let complete = completion(t, 500.);
    assert!(complete < 4000. && t < 2404.);
    assert!(completion(t, 1100.) > 4000. && completion(t * 1.25, 500.) > 4000.);
    println!("Bound {t:.6} ns, completion {complete} ns, reserve {} ns. 12.5 nF or 1100 ns comparator loses the proof.",4000.-complete);
    t
}
fn sweep(bound: f64) {
    let mut dc = [[1., 0., 1., 0.]; 4];
    let mut min = 1_f64;
    for mask in 0..128 {
        let pick = |n: u32, a: f64, b: f64| if mask & (1 << n) == 0 { a } else { b };
        let pair = Pair {
            up: pick(0, 297., 303.),
            down: pick(1, 297., 303.),
            end: pick(2, 297., 303.),
            code: pick(3, 900.9, 919.1),
            lead: pick(4, 0., 20.),
            closed: pick(5, 0., 10.),
            opened: pick(6, 100000., 1e20),
        };
        for (i, limits) in dc.iter_mut().enumerate() {
            let [a, b] = pair.settled(i);
            for da in [-0.02, 0.02] {
                for db in [-0.02, 0.02] {
                    prior::check(a + da, b + db, i);
                    let [l, h, u, v]: [f64; 4] = *limits;
                    *limits = [l.min(a + da), h.max(a + da), u.min(b + db), v.max(b + db)];
                }
            }
        }
        for ca in [0.5, 10.] {
            for cb in [0.5, 10.] {
                let [a, b] = pair.step(ca, cb, bound);
                min = min.min(a).min(1. - b);
                assert!(a > 0.76 && b < 0.24);
                prior::pulse(a, b, false);
            }
        }
    }
    for (i, [l, h, u, v]) in dc.iter().enumerate() {
        println!("DC class {i}: A {l:.6}..{h:.6}, B {u:.6}..{v:.6}");
    }
    println!("2048 DC combinations. 512 transient corners at bound, smallest A or 1-B {min:.6}.");
}
fn main() {
    prior::control();
    compare();
    sweep(envelope());
}
