// SI units. Two capacitor nodes, positive current leaving each node.
// Static and time-varying checks target the new interface only.
use std::fs;

#[derive(Copy, Clone)]
struct Circuit {
    v: f64,
    up: f64,
    b: f64,
    d: f64,
    c: f64,
    h: f64,
    sink: f64,
    bridge: f64,
}
#[derive(Copy, Clone)]
struct State {
    wire: f64,
    pin: f64,
}
impl Circuit {
    // Closed-form matrix exponential for constant sources. All source
    // and conductance changes occur at a segment boundary.
    fn step(self, initial: State, t: f64, on: bool, permit: f64, stress: f64) -> State {
        let up = 1. / self.up;
        let sh = if on { 1. / self.sink } else { 0. };
        let leak = 1. / self.bridge;
        let gb = 1. / self.b;
        let gd = 1. / self.d;
        let a = up + leak + sh + gb;
        let d = gb + gd;
        let det = a * d - gb * gb;
        let iw =
            (self.v - 0.120 * stress.max(0.)) * up + permit * leak + 0.100 * (-stress).max(0.) * sh
                - 1e-6 * stress;
        let ip = -50e-9 * stress;
        let w = (iw * d + ip * gb) / det;
        let p = (ip * a + iw * gb) / det;
        let sum = a / self.h + d / self.c;
        let prod = det / (self.h * self.c);
        let fast = 0.5 * (sum + (sum * sum - 4. * prod).sqrt());
        let slow = prod / fast;
        let value = |dc: f64, x: f64, dx: f64| {
            let u = (dx + fast * x) / (fast - slow);
            dc + u * (-slow * t).exp() + (x - u) * (-fast * t).exp()
        };
        let x = initial.wire - w;
        let y = initial.pin - p;
        State {
            wire: value(w, x, (gb * y - a * x) / self.h),
            pin: value(p, y, (gb * x - d * y) / self.c),
        }
    }
    fn bound(self, low: bool) -> f64 {
        // Conservative rail envelope, including adverse initial charge,
        // sink offset and leakage. Sampled logic has no assigned midband.
        let start = if low { self.v + 0.05 } else { 0. };
        let passed = |t: f64| {
            let pin = self
                .step(
                    State {
                        wire: start,
                        pin: start,
                    },
                    t,
                    low,
                    if low { self.v } else { self.v - 0.12 },
                    if low { -1. } else { 1. },
                )
                .pin;
            if low {
                pin <= self.v * 0.25
            } else {
                pin >= self.v * 0.75
            }
        };
        let (mut lo, mut hi) = (0., 0.01);
        if !passed(hi) {
            return f64::INFINITY;
        }
        for _ in 0..55 {
            let mid = (lo + hi) * 0.5;
            if passed(mid) {
                hi = mid
            } else {
                lo = mid
            }
        }
        hi * 1e6
    }
}
fn grid() {
    // Deliberately include 3 and 5 nF as cable stress controls.
    println!("wire_pF\tbridge_ohm\tcases\trise_us\tfall_us\twithin_180_50_us");
    for h in [100., 500., 1000., 2000., 3000., 5000.] {
        for bridge in [1e12, 47000., 39000.] {
            let (mut high, mut low) = (0_f64, 0_f64);
            let mut n = 0;
            for v in [3.135, 3.3, 3.465] {
                for m in 0..64 {
                    let sign = |i: i32| if m & (1 << i) == 0 { -1. } else { 1. };
                    let r = |i| 1. + 0.01 * sign(i);
                    let a = Circuit {
                        v,
                        up: 30e3 * r(0),
                        b: 10e3 * r(1),
                        d: 1e6 * r(2),
                        c: 1e-9 * (1. + 0.05 * sign(3)) + 2e-12,
                        h: h * 1e-12,
                        sink: 2200. * r(4) + if sign(5) > 0. { 50. } else { 0. },
                        bridge,
                    };
                    high = high.max(a.bound(false));
                    low = low.max(a.bound(true));
                    n += 1;
                }
            }
            let ok = high <= 180. && low <= 50.;
            if h <= 2000. {
                assert!(ok);
            }
            if h == 5000. && bridge == 1e12 {
                assert!(!ok);
            }
            println!("{h}\t{bridge}\t{n}\t{high:.6}\t{low:.6}\t{ok}");
        }
    }
}
fn cross() {
    let common = Circuit {
        v: 3.3,
        up: 30000.,
        b: 10000.,
        d: 1e6,
        c: 1.002e-9,
        h: 2e-9,
        sink: 2220.,
        bridge: 1e12,
    };
    let mut nets = [common; 5];
    for a in &mut nets[1..4] {
        a.bridge = 47000.;
    }
    nets[4].bridge = 0.1;
    let mut state = [State { wire: 0., pin: 0. }; 5];
    for (idx, a) in nets.iter().enumerate() {
        state[idx] = a.step(state[idx], 0.1, idx != 3, 0., 0.);
    }
    let mut out = String::from("us\tintact\tbridge47k\tlost47k\topen47k\tshorted\n");
    let mut seen = 0;
    let mut last = 0.;
    let mut max = 0_f64;
    for line in fs::read_to_string("traces.dat").unwrap().lines().skip(1) {
        let row: Vec<f64> = line
            .split_whitespace()
            .map(|x| x.parse().unwrap())
            .collect();
        assert_eq!(row.len(), 7);
        let t = row[0] * 1e6;
        if t < 99.999 || seen > 200 || (t - 100. - 10. * seen as f64).abs() > 0.101 {
            continue;
        }
        // ngspice resolves 1 ns ramps. Advance through every actual
        // half-amplitude switching point before comparing the sample.
        let mut x = last;
        for end in [
            100.0005, 150.0005, 500.0005, 700.0005, 1660.0005, 1860.0005, t,
        ] {
            if end <= x || end > t {
                continue;
            }
            let mid = 0.5 * (end + x);
            let drive = mid < 150.0005
                || (500.0005..700.0005).contains(&mid)
                || (1660.0005..1860.0005).contains(&mid);
            for (i, net) in nets.iter().enumerate() {
                let on = match i {
                    0 | 1 => drive,
                    3 => false,
                    _ => true,
                };
                state[i] = net.step(
                    state[i],
                    (end - x) * 1e-6,
                    on,
                    if mid >= 100.0005 { 3.3 } else { 0. },
                    0.,
                );
            }
            x = end;
        }
        last = t;
        assert!((row[6] - 3.6 * 4747. / (29700. + 4747.)).abs() < 1e-7);
        out.push_str(&(seen * 10).to_string());
        for i in 0..5 {
            let diff = (row[i + 1] - state[i].pin).abs();
            assert!(diff < 0.001, "at {t} column {i} delta {diff}");
            max = max.max(diff);
            out.push_str(&format!("\t{:.6}", row[i + 1]));
        }
        out.push('\n');
        seen += 1;
    }
    assert_eq!(seen, 201);
    eprintln!("1005 samples, largest SPICE residual {:.3} uV", max * 1e6);
    fs::write("signals.tsv", out).unwrap();
}
fn main() {
    stress();
    grid();
    cross();
}

// Independent static load upper bounds. No credit for the old R103
// or gate loads when checking the high-impedance driver fault.
fn stress() {
    let v = 3.6;
    for (pu, down, pass) in [(2, 2, true), (2, 1, true), (1, 2, true), (1, 1, false)] {
        let p = 15000. * 0.99 * f64::from(pu);
        let d = 4700. * 1.01 / f64::from(down);
        let tied = v * d / (p + d);
        assert_eq!(tied <= 0.8, pass);
        println!("pull_sections {pu} shunts {down} wire_V {tied:.6} within_0.8 {pass}");
    }
    let load = v * (2. / 4653. + 1. / 9900. + 2. / 99000.);
    let collision = load + v / 2178.;
    println!(
        "nominal PERMIT load bound {:.6} mA, with hard feedback short and sink on {:.6} mA",
        1e3 * load,
        1e3 * collision
    );
    println!(
        "isolated sink at forced 15 V, current bound {:.6} mA, resistor bound {:.6} mW",
        15000. / 2178.,
        225000. / 2178.
    );
}
