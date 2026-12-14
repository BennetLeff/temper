// Historical s57 / R8 readback. SI internally. Positive currents leave the node.
#[derive(Clone, Copy)]
struct Net {
    v: f64,
    a: f64, // R146
    b: f64, // R124
    d: f64, // R123
    c: f64, // C97 plus input
}

const RISE: f64 = 2e-3 - 13.6e-6;
const FALL: f64 = 2e-3 - 90.3e-6;
const DROP: f64 = 0.120;
const PIN: f64 = 50e-9;
const IDEAL: Net = Net {
    v: 3.3,
    a: 220e3,
    b: 10e3,
    d: 1e6,
    c: 1e-9,
};

impl Net {
    fn dc(self, drive: f64, pin: f64, wire: f64) -> f64 {
        self.d * (drive - self.a * wire - (self.a + self.b) * pin) / (self.a + self.b + self.d)
    }
    // Fraction of the initial GPIO error remaining. Both nodes start in equilibrium.
    // The derivative at the pin is zero on a step upstream of a finite cable C.
    // Removing the source completely uses the same two poles with ga = 0.
    fn residual(self, t: f64, h: f64, open: bool) -> f64 {
        let ga = if open { 0. } else { 1. / self.a };
        let gb = 1. / self.b;
        let gd = 1. / self.d;
        if h == 0. {
            return (-t * (gd + gb * ga / (gb + ga)) / self.c).exp();
        }
        let trace = (ga + gb) / h + (gb + gd) / self.c;
        let det = (ga * gb + ga * gd + gb * gd) / (h * self.c);
        let fast = (trace + (trace * trace - 4. * det).sqrt()) / 2.;
        let slow = det / fast;
        (fast * (-slow * t).exp() - slow * (-fast * t).exp()) / (fast - slow)
    }
    fn rise(self, t: f64, h: f64, drop: f64, wire: f64) -> f64 {
        self.dc(
            (self.v - drop) * (1. - self.residual(t, h, false)),
            PIN,
            wire,
        )
    }
    fn fall(self, t: f64, h: f64) -> f64 {
        self.dc(
            DROP + (self.v - DROP) * self.residual(t, h, false),
            -PIN,
            0.,
        )
    }
    fn disconnected(self, t: f64, h: f64) -> f64 {
        let open = PIN * self.d;
        open + (self.dc(self.v, -PIN, 0.) - open) * self.residual(t, h, true)
    }
    fn instrument(self, conductance: f64) -> Self {
        Self {
            d: 1. / (1. / self.d + conductance),
            c: self.c + 15e-12,
            ..self
        }
    }
    fn up(self, h: f64) -> f64 {
        edge(0.01, |t| self.rise(t, h, DROP, 0.) >= 0.75 * self.v)
    }
    fn down(self, h: f64) -> f64 {
        edge(0.01, |t| self.fall(t, h) <= 0.25 * self.v)
    }
}
fn edge(mut hi: f64, crossed: impl Fn(f64) -> bool) -> f64 {
    let mut lo = 0.;
    assert!(!crossed(lo) && crossed(hi));
    for _ in 0..64 {
        let mid = (lo + hi) / 2.;
        if crossed(mid) {
            hi = mid;
        } else {
            lo = mid;
        }
    }
    hi
}
fn corners() -> Vec<Net> {
    let mut result = vec![];
    for v in [3.135, 3.3, 3.465] {
        for mask in 0..16 {
            let sign = |bit: i32| if mask & (1 << bit) == 0 { -1. } else { 1. };
            result.push(Net {
                v,
                a: 220e3 * (1. + 0.01 * sign(0)),
                b: 10e3 * (1. + 0.01 * sign(1)),
                d: 1e6 * (1. + 0.01 * sign(2)),
                c: 1e-9 * (1. + 0.05 * sign(3)) + 2e-12,
            });
        }
    }
    result
}
fn main() {
    let pts = corners();
    let min = |f: &dyn Fn(Net) -> f64| pts.iter().copied().map(f).fold(f64::INFINITY, f64::min);
    let max = |f: &dyn Fn(Net) -> f64| -min(&|p| -f(p));
    let high_corner = pts[11]; // high R146/R124/C97, low R123, rail 3.135 V
    let low_corner = pts[4]; // low R146/R124/C97, high R123, rail 3.135 V
    let opened = pts[12]; // low R146/R124, high R123/C97, rail 3.135 V
    let spice = std::fs::read_to_string("spice.log").unwrap();
    for (key, want, tol) in [
        ("up", 100e-6 + high_corner.up(500e-12), 1e-8),
        ("down", 100e-6 + low_corner.down(100e-12), 1e-8),
        ("high", high_corner.rise(RISE, 500e-12, DROP, 0.), 2e-6),
        ("unplugged", opened.disconnected(2e-3, 500e-12), 2e-6),
        (
            "loaded",
            high_corner.instrument(1e-6).rise(RISE, 500e-12, DROP, 0.),
            2e-6,
        ),
        ("low", low_corner.fall(FALL, 100e-12), 2e-6),
    ] {
        let mut found = spice
            .lines()
            .map(|line| line.split_whitespace())
            .filter(|s| s.clone().next() == Some(key));
        let mut values = found.next().unwrap();
        assert_eq!(values.nth(1), Some("="));
        let got = values.next().unwrap().parse::<f64>().unwrap();
        assert!(
            found.next().is_none() && (got - want).abs() <= tol,
            "SPICE {key}: got {got}, expected {want}"
        );
    }
    let nom = IDEAL.dc(3.3, 0., 0.);
    let tau = (IDEAL.a + IDEAL.b) * IDEAL.d / (IDEAL.a + IDEAL.b + IDEAL.d) * IDEAL.c;
    assert!((IDEAL.residual(tau, 0., false) - (-1f64).exp()).abs() < 1e-12);
    assert!((nom - 3.3 / 1.23).abs() < 1e-12);
    println!(
        "Nominal 3.3 V, no losses, no extra C: pin {nom:.6} V, tau {:.3} us",
        tau * 1e6
    );
    let ideal_low = min(&|p| p.dc(1., 0., 0.));
    let ideal_high = max(&|p| p.dc(1., 0., 0.));
    println!("Ideal DC fraction of VDD: {ideal_low:.6}..{ideal_high:.6}");
    println!(
        "{} corners, 120 mV output/path loss and adverse 50 nA pin current",
        pts.len()
    );
    println!("Cable_pF  latest_high_us  latest_low_us  high_spare_mV  low_spare_mV  open_spare_mV");
    for pf in [0., 100., 500., 1000., 1500., 2000., 3000.] {
        let h = pf * 1e-12;
        let up = max(&|p| p.up(h) + 13.6e-6);
        let dn = max(&|p| p.down(h) + 90.3e-6);
        let high = min(&|p| p.rise(RISE, h, DROP, 0.) - 0.75 * p.v);
        let low = min(&|p| 0.25 * p.v - p.fall(FALL, h));
        let open = min(&|p| 0.25 * p.v - p.disconnected(2e-3, h));
        println!(
            "{pf:8.0}  {:14.3}  {:13.3}  {:13.3}  {:12.3}  {:13.3}",
            up * 1e6,
            dn * 1e6,
            high * 1e3,
            low * 1e3,
            open * 1e3
        );
        assert_eq!(up < 2e-3, high > 0.);
        assert_eq!(dn < 2e-3, low > 0.);
    }
    let hmax = min(&|p| edge(20e-9, |h| p.rise(RISE, h, DROP, 0.) <= 0.75 * p.v));
    let omax = min(&|p| edge(20e-9, |h| p.disconnected(2e-3, h) >= 0.25 * p.v));
    println!(
        "First 2 ms high boundary {:.2} pF, disconnected low boundary {:.2} pF",
        hmax * 1e12,
        omax * 1e12
    );
    for pf in [100., 500., 1000.] {
        let h = pf * 1e-12;
        let loss = min(&|p| edge(0.5, |drop| p.rise(RISE, h, drop, 0.) <= 0.75 * p.v));
        let sink = min(&|p| edge(2e-6, |i| p.rise(RISE, h, DROP, i) <= 0.75 * p.v));
        println!("{pf} pF: max loss {:.3} mV, min source at 3.135 V {:.6} V, extra cable sink at 120 mV loss {:.2} nA",1e3*loss,3.135-loss,1e9*sink);
        assert!(
            (loss
                - edge(0.5, |drop| high_corner.rise(RISE, h, drop, 0.)
                    <= 0.75 * high_corner.v))
            .abs()
                < 1e-12
        );
    }
    let loaded = |g| min(&|p| p.instrument(g).rise(RISE, 500e-12, DROP, 0.) - 0.75 * p.v);
    assert!(loaded(1e-6) < 0. && loaded(1e-7) > 0.);
    let gmax = edge(1e-6, |g| loaded(g) <= 0.);
    println!("500 pF plus pin instrument at 15 pF: minimum {:.3} Mohm, 1 Mohm spare {:.3} mV, 10 Mohm spare {:.3} mV",1e-6/gmax,1e3*loaded(1e-6),1e3*loaded(1e-7));
    // A rising pin between VIL and VIH is indeterminate even on a good circuit.
    let at = nom * (1. - IDEAL.residual(200e-6, 0., false));
    assert!(at > 0.25 * IDEAL.v && at < 0.75 * IDEAL.v);
    println!("Nominal pin 200 us after ideal U40 rise: {at:.6} V (undefined digital band)");
    println!("Independent SPICE checks pass within 10 ns and 2 uV.");
}
