// Candidate J4.1 feedback, SI internally. The existing linear network has
// the same two nodes, but a different source and no s57 timing allocation.
#[allow(dead_code)]
mod rc {
    include!("../margin/step.rs");

    const READ: f64 = 0.002;
    const SERIES: f64 = 2. * 10_000.;
    const OPEN: f64 = f64::INFINITY;
    // High-Z PERMIT driver, U56 Y stuck at VDD. Ignore the controller
    // pull-down and R124 branch for the settled upper bound.
    pub fn permit(log: &str) {
        let v = 3.6;
        let shunt = 2.2e3 * 1.01;
        let injection = 33e-6;
        // 3 V only. Drive is lost while both conductors and C97 are
        // charged. At the hard tie the 2.2k shunt and the stuck-high
        // series path form a Thevenin source. Omit R103 as above.
        println!("3V_tied_load_pF surviving_10k slowest_U59_fall_to_0.89_us");
        for h in [100., 500., 1000., 5000., 10000., 20000.] {
            for count in [2, 1] {
                let mut worst = 0_f64;
                for m in 0..16 {
                    let mut n = network(3., m);
                    let g = 1. / (n.a * f64::from(count) / 2.);
                    n.a = 1. / (g + 1. / shunt);
                    let node = (n.v * g + injection) * n.a;
                    let pin = n.dc(node, -PIN, 0.);
                    let wire = pin + (pin / n.d - PIN) * n.b;
                    // Both nodes initially at 3 V. For the pin,
                    // p(t) = pin + A exp(-s*t) + B exp(-f*t).
                    // The wire voltage follows by KCL at the pin.
                    let c = h * 1e-12;
                    let (ga, gb, gd) = (1. / n.a, 1. / n.b, 1. / n.d);
                    let sum = (ga + gb) / c + (gb + gd) / n.c;
                    let prod = (ga * gb + ga * gd + gb * gd) / (c * n.c);
                    let fast = (sum + (sum * sum - 4. * prod).sqrt()) / 2.;
                    let slow = prod / fast;
                    let a = ((PIN - 3. * gd) / n.c + fast * (3. - pin)) / (fast - slow);
                    let b = 3. - pin - a;
                    let w = |t: f64| {
                        wire + a * (1. + n.b * (gd - slow * n.c)) * (-slow * t).exp()
                            + b * (1. + n.b * (gd - fast * n.c)) * (-fast * t).exp()
                    };
                    assert!((w(0.) - 3.).abs() < 1e-9);
                    let t = edge(READ, |t| w(t) <= 0.89);
                    if m == 14 && count == 1 && h == 20000. {
                        verify(log, "discharge", 100e-6 + t, 5e-9);
                    }
                    worst = worst.max(t);
                }
                println!("3V_tied {h:.0} {count} {:.3}", worst * 1e6);
            }
        }
        println!("high_Z_PERMIT surviving_10k bridge_ohm shunt_ohm permit_V");
        for count in [2, 1] {
            let series = 10e3 * 0.99 * f64::from(count);
            for bridge in [0., 1e3, 47e3] {
                let limit = series + bridge;
                let p = (v / limit + injection) / (1. / limit + 1. / shunt);
                assert!(p <= 0.8);
                println!("high_Z_PERMIT {count} {bridge:.0} {shunt:.0} {p:.6}");
            }
        }
        // Restore nominal R124/R123 and R103. U59 isolates the leg
        // gate resistors from J4.9. Omit R103 only if the command wire opens.
        for r103 in [10e3, OPEN] {
            let g = 1. / r103 + 1. / 1010000.;
            let p = v / (1. + 20e3 * g);
            assert!(p > 0.8);
            println!("open_shunt existing_R103_ohm {r103:.0} nominal_no_injection_V {p:.6}");
        }
        println!(
            "3V6 divided by minimum intact series {:.3} uA, shunt only {:.3} mA",
            v / 19800. * 1e6,
            v / 2178. * 1e3
        );
    }

    fn network(rail: f64, mask: u8) -> Net {
        let tol = |bit: u8| if mask & (1u8 << bit) == 0 { 0.99 } else { 1.01 };
        Net {
            v: rail,
            a: SERIES * tol(0),
            b: 10e3 * tol(1),
            d: 1e6 * tol(2),
            c: if mask & 8 == 0 { 952e-12 } else { 1052e-12 },
        }
    }

    // Constant adverse leakage throughout each edge, both nodes initially
    // settled. PERMIT and/or the candidate output step simultaneously.
    fn response(
        n: Net,
        h: f64,
        bridge: f64,
        connected: bool,
        rise: bool,
        drop: f64,
        low: f64,
    ) -> (f64, f64) {
        let sign = if rise { 1. } else { -1. };
        let ga = if connected { 1. / n.a } else { 0. };
        let gp = 1. / bridge;
        let net = Net {
            a: 1. / (ga + gp),
            ..n
        };
        let pin = |active: bool| {
            // Bridge is to opposing PERMIT for a driven wire, tracking
            // PERMIT when the actual feedback source is disconnected.
            let drive = if active { n.v - drop } else { low };
            let permit = if connected {
                if active {
                    0.
                } else {
                    n.v
                }
            } else if active {
                n.v - drop
            } else {
                0.1
            };
            net.dc((drive * ga + permit * gp) * net.a, PIN * sign, 1e-6 * sign)
        };
        let end = pin(rise);
        let start = if bridge.is_infinite() {
            n.dc(if rise { 0. } else { n.v }, PIN * sign, 1e-6 * sign)
        } else {
            pin(!rise)
        };
        let sample = |t| end + (start - end) * net.residual(t, h, false);
        let valid = |t| {
            if rise {
                sample(t) >= 0.75 * n.v
            } else {
                sample(t) <= 0.25 * n.v
            }
        };
        let crossing = if !valid(READ) || valid(0.) {
            OPEN
        } else {
            edge(READ, valid)
        };
        (sample(READ), crossing)
    }

    fn cases() -> impl Iterator<Item = Net> {
        [3., 3.135, 3.3, 3.465, 3.6]
            .into_iter()
            .flat_map(|v| (0..16).map(move |m| network(v, m)))
    }

    pub fn sweep() {
        println!("driven drop_V low_V bridge_ohm cases high_pass low_pass min_high_margin_mV min_low_margin_mV latest_passing_rise_us latest_passing_fall_us");
        let loads = [100., 500., 1000., 2000., 3000., 5000., 10000., 20000.];
        for (drop, low, bridge) in [
            (0.12, 0.1, OPEN),
            (0.30, 0.1, OPEN),
            (0.15, 0.1, OPEN),
            (0.60, 0.4, OPEN),
            (0.70, 0.1, OPEN),
            (0.85, 0.1, OPEN),
            (0.12, 0.1, 47e3),
            (0.12, 0.1, 1e3),
        ] {
            let mut ok = [0; 2];
            let mut worst = [OPEN; 2];
            let mut times = [0_f64; 2];
            let mut count = 0;
            for n in cases() {
                for h in loads {
                    count += 1;
                    for (i, rise) in [true, false].into_iter().enumerate() {
                        let (p, t) = response(n, h * 1e-12, bridge, true, rise, drop, low);
                        let margin = if rise { p - 0.75 * n.v } else { 0.25 * n.v - p };
                        worst[i] = worst[i].min(margin);
                        if t.is_finite() {
                            ok[i] += 1;
                            times[i] = times[i].max(t);
                        }
                    }
                }
            }
            assert_eq!(count, 640);
            if drop <= 0.60 && bridge == OPEN {
                assert_eq!(ok, [count, count]);
            }
            if drop == 0.85 {
                assert!(ok[0] < count);
            }
            if bridge <= 47e3 {
                assert_eq!(ok, [0, 0]);
            }
            println!(
                "driven {drop:.2} {low:.2} {bridge:.0} {count} {} {} {:.3} {:.3} {:.3} {:.3}",
                ok[0],
                ok[1],
                worst[0] * 1e3,
                worst[1] * 1e3,
                times[0] * 1e6,
                times[1] * 1e6
            );
        }
        println!("open load_pF cases low undefined high largest_V latest_low_us");
        for h in loads {
            let mut bins = [0; 3];
            let mut max = 0_f64;
            let mut delay = 0_f64;
            for n in cases() {
                // Open at the source after a sustained HIGH, pin current
                // injects 50 nA, no external line leakage in this test.
                let pin = |t| n.disconnected(t, h * 1e-12);
                let p = pin(READ);
                max = max.max(p);
                bins[if p <= 0.25 * n.v {
                    0
                } else if p >= 0.75 * n.v {
                    2
                } else {
                    1
                }] += 1;
                delay = delay.max(edge(0.1, |t| pin(t) <= 0.25 * n.v));
            }
            if h == 100. {
                assert_eq!(bins[0], 80);
            }
            if h >= 10000. {
                assert_eq!(bins[2], 80);
            }
            println!(
                "open {h:.0} 80 {} {} {} {max:.6} {:.3}",
                bins[0],
                bins[1],
                bins[2],
                delay * 1e6
            );
        }
        println!("open_with_permit_bridge bridge_ohm cases both_levels_imitated");
        for bridge in [47e3, 100e3, 220e3, 470e3] {
            let mut imitation = 0;
            for n in cases().filter(|n| n.a < SERIES) {
                for h in loads {
                    if [true, false].into_iter().all(|rise| {
                        response(n, h * 1e-12, bridge, false, rise, 0.12, 0.1)
                            .1
                            .is_finite()
                    }) {
                        imitation += 1;
                    }
                }
            }
            if bridge == 47e3 {
                assert_eq!(imitation, 320);
            }
            if bridge == 470e3 {
                assert_eq!(imitation, 0);
            }
            println!("open_with_permit_bridge {bridge:.0} 320 {imitation}");
        }
    }

    fn verify(log: &str, key: &str, expected: f64, tol: f64) {
        let mut measured = log.lines().filter_map(|s| {
            let (name, value) = s.split_once('=')?;
            (name.trim() == key).then(|| value.trim().parse::<f64>().unwrap())
        });
        let got = measured.next().unwrap();
        assert!(measured.next().is_none());
        assert!(
            (got - expected).abs() < tol,
            "SPICE {key}: {got} vs {expected}"
        );
    }
    pub fn compare(log: &str) {
        let n = network(3., 15);
        let (p, t) = response(n, 20e-9, OPEN, true, true, 0.30, 0.1);
        let (q, u) = response(n, 20e-9, 100e3, true, false, 0.12, 0.1);
        let (b, _) = response(n, 5e-9, 47e3, false, true, 0.12, 0.1);
        for (key, expected, tol) in [
            ("rise", t + 100e-6, 2e-9),
            ("fall", u + 100e-6, 2e-9),
            ("high", p, 5e-6),
            ("low", q, 5e-6),
            ("floating", n.disconnected(READ, 5e-9), 5e-6),
            ("falsehigh", b, 5e-6),
        ] {
            verify(log, key, expected, tol);
        }
        println!("ngspice agreement: 2 crossings within 2 ns and 4 pin voltages within 5 uV");
    }
}
fn main() {
    let log = std::fs::read_to_string("spice.log").unwrap();
    rc::compare(&log);
    rc::sweep();
    rc::permit(&log);
}
