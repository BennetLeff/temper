// Periodic upper solution for the U566 grid. No GPIO or device access.
#[allow(dead_code)]
mod model {
    include!("../edgewire/simulate.rs");

    // The contact stays closed, PERMIT stays at the supply, and adverse
    // leakage is injected at both nodes. Times are in seconds.
    fn peak(c: Circuit, gap: f64) -> (f64, f64, f64, f64) {
        let v = c.v;
        let (g, d, s) = (1. / c.b, 1. / c.d, 1. / c.sink);
        let x = g + 1. / c.up + 1. / c.bridge + s;
        let y = g + d;
        let det = x * y - g * g;
        let current = v / c.up + v / c.bridge + 0.1 * s + 1e-6;
        let dc = (g * current + x * 50e-9) / det;
        // At either upper voltage face, the derivative points inward.
        assert!((v - 0.1) * s > 1e-6 && v * d > 50e-9);
        let end = |p: f64| {
            let clamp_dc = (v * g + 50e-9) / y;
            clamp_dc + (p - clamp_dc) * (-2e-6 * y / c.c).exp()
        };
        let released = |p: f64, t: f64| {
            c.step(
                State {
                    wire: v,
                    pin: end(p),
                },
                t,
                true,
                v,
                -1.,
            )
            .pin
        };
        let intercept = released(0., gap);
        let gain = (released(v, gap) - intercept) / v;
        assert!((0.0..1.0).contains(&gain));
        let start = intercept / (1. - gain) + 1e-8;
        let charged = State {
            wire: v + 0.05,
            pin: v + 0.05,
        };
        let initial = c.step(charged, 100e-6, true, v, -1.);
        assert!(initial.wire < v && initial.pin < start);
        let p = end(start);
        assert!(dc < start && start < p && p < v && released(start, gap) < start);

        // After release there is a unique peak. Validate the stationary
        // point against the existing independent state transition.
        let sum = x / c.h + y / c.c;
        let fast = (sum + (sum * sum - 4. * det / (c.h * c.c)).sqrt()) / 2.;
        let slow = det / (c.h * c.c * fast);
        let initial_slope = (v * g + 50e-9 - y * p) / c.c;
        let a = (initial_slope + fast * (p - dc)) / (fast - slow);
        let b = p - dc - a;
        assert!(initial_slope > 0. && a > 0. && b < 0.);
        let at = (-b * fast / (a * slow)).ln() / (fast - slow);
        assert!(at > 0. && at < gap);
        let highest = dc + a * (-slow * at).exp() + b * (-fast * at).exp();
        assert!((highest - released(start, at)).abs() < 1e-9);
        // With spacing >= 20 us the next tick after any HIGH lands in the
        // post-peak part of this pulse and strictly before the next one.
        assert!(at < 8e-6);
        let last = released(start, 8e-6) / v;
        assert!(last < 0.58);
        (highest / v, start / v, at * 1e6, last)
    }

    pub fn sweep() {
        for spacing in [40., 30., 20.] {
            let mut worst = 0.;
            let mut tick = 0_f64;
            let mut entry = 0.;
            let mut label = String::new();
            let mut n = 0;
            for pf in [0., 15., 50., 100.] {
                for probe in [f64::INFINITY, 10e6, 1e6] {
                    for line in 1..=40 {
                        for v in [3., 3.135, 3.3, 3.465, 3.6] {
                            for pu in [4., 5.] {
                                for bridge in [1e12, 47000., 39000.] {
                                    for m in 0..64 {
                                        let sign =
                                            |bit| if m & (1i32 << bit) == 0 { -1. } else { 1. };
                                        let tol = |bit| 1. + 0.01 * sign(bit);
                                        let c = Circuit {
                                            v,
                                            up: 3240. * pu * tol(0),
                                            b: 1e4 * tol(1),
                                            d: 1. / (1. / (1e6 * tol(2)) + 1. / probe),
                                            c: (1002. + 50. * sign(3) + pf) * 1e-12,
                                            h: line as f64 * 100e-12,
                                            sink: 1960. * tol(4)
                                                + if m & 32 == 0 { 0. } else { 50. },
                                            bridge,
                                        };
                                        let (ratio, pre, at, last) = peak(c, (spacing - 2.) * 1e-6);
                                        tick = tick.max(last);
                                        if ratio > worst {
                                            worst = ratio;
                                            label=format!("{pf}/{probe}/{}/{v}/{pu}/{bridge}/{m} at {at:.6} us",line*100);
                                        }
                                        if pre > entry {
                                            entry = pre;
                                        }
                                        n += 1;
                                    }
                                }
                            }
                        }
                    }
                }
            }
            assert_eq!(n, 921600);
            assert_eq!(worst < 0.60, spacing >= 30.);
            println!("After 10 us at {spacing} us spacing: at most {tick:.8} rail");
            println!("{spacing} us spacing, {n} corners, peak {worst:.8} rail, pre-pulse {entry:.8} rail, {label}");
        }
    }
}
fn main() {
    model::sweep()
}
