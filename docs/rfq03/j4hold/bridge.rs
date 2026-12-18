// Historical s57/R8 only. Use the existing two-pole solution and component grid.
#[allow(dead_code)]
mod model {
    include!("../margin/step.rs");
    const START: f64 = 2e-3;

    impl Net {
        // A finite bridge from PERMIT to the wire and R146 from U40 to the
        // wire form a Thevenin source. No change to either NAND input.
        fn bridge(self, r: f64) -> (Net, f64) {
            let fraction = self.a / (self.a + r);
            (
                Net {
                    a: r * fraction,
                    ..self
                },
                fraction,
            )
        }
        // Lower envelope with U40 low, PERMIT stepped to VDD-120mV, sink
        // current and both sources initially at zero (settled).
        fn masked(self, r: f64, h: f64, t: f64) -> f64 {
            let (p, fraction) = self.bridge(r);
            p.dc(
                (p.v - DROP) * fraction * (1. - p.residual(t, h, false)),
                PIN,
                0.,
            )
        }
        // Fast healthy edge after an assumed 2 ms idle. Superpose a down
        // step to 120 mV and a return to VDD. Include the residual charge.
        fn fast(self, h: f64, t: f64) -> f64 {
            let remain = self.residual(t, h, false) - self.residual(t + FALL, h, false);
            self.dc(self.v - (self.v - DROP) * remain, -PIN, 0.)
        }
    }

    fn check_spice(s: &str, key: &str, expect: f64, tol: f64) {
        let mut rows = s
            .lines()
            .filter(|line| line.split_whitespace().next() == Some(key));
        let row: Vec<_> = rows.next().unwrap().split_whitespace().collect();
        assert_eq!(row[1], "=");
        let value: f64 = row[2].parse().unwrap();
        assert!(
            rows.next().is_none() && (value - expect).abs() <= tol,
            "SPICE {key}"
        );
    }

    pub fn run() {
        let points = corners();
        let min =
            |f: &dyn Fn(Net) -> f64| points.iter().copied().map(f).fold(f64::INFINITY, f64::min);
        let max = |f: &dyn Fn(Net) -> f64| -min(&|p| -f(p));
        println!("Archived s57 + R8, 48 corners, time from ideal PERMIT edge");
        println!("pF\thealthy_first_VIL_us\tbridge_ohm\tlast_VIH_us\twindow_us\tmin_2ms_spare_mV");
        for h in [100e-12, 500e-12, 1e-9, 2e-9] {
            let limit = min(&|p| edge(START, |t| p.fast(h, t) >= 0.25 * p.v));
            for r in [1., 1000., 10000., 39000., 47000., 68000., 220000.] {
                let spare = min(&|p| p.masked(r, h, START) - 0.75 * p.v);
                let latest = if spare > 0. {
                    max(&|p| edge(START, |t| p.masked(r, h, t) >= 0.75 * p.v))
                } else {
                    f64::INFINITY
                };
                let t = if latest.is_finite() {
                    format!("{:.3}", latest * 1e6)
                } else {
                    "-".into()
                };
                println!(
                    "{:.0}\t{:.3}\t{r:.0}\t{t}\t{:.3}\t{:.3}",
                    h * 1e12,
                    limit * 1e6,
                    (limit - latest).max(0.) * 1e6,
                    spare * 1e3
                );
                if r <= 47000. {
                    assert!(spare > 0.)
                }
                if r >= 39000. {
                    assert!(latest > limit)
                }
            }
        }
        // Independent KCL solution at the specified GPIO voltage.
        let dc_limit = |p: Net, level: f64, bias: f64, permit: f64, load: f64| {
            let v = level * p.v;
            let i = v / p.d + load;
            let wire = v + p.b * i;
            (permit - wire) / (i + (wire - bias) / p.a)
        };
        let high = |p: Net| dc_limit(p, 0.75, 0., p.v - DROP, PIN);
        let boundary = min(&high);
        let dynamic = min(&|p| {
            let r = edge(100e3, |r| p.masked(r + 1., 2e-9, START) <= 0.75 * p.v) + 1.;
            assert!((high(p) - r).abs() < 1.);
            r
        });
        println!("Smallest bridge boundary at VIH, 2 nF: {dynamic:.3} ohm at 2 ms, {boundary:.3} ohm at DC");
        let low = max(&|p| {
            let r = dc_limit(p, 0.25, DROP, p.v, -PIN);
            let (net, k) = p.bridge(r);
            assert!((net.dc(k * p.v + (1. - k) * DROP, -PIN, 0.) - 0.25 * p.v).abs() < 1e-12);
            r
        });
        println!("Largest bridge boundary at VIL, U40 low at 120 mV, opposite stresses: {low:.3} ohm at DC");

        let s = std::fs::read_to_string("spice.log").unwrap();
        let p = points[10]; // 3.135 V, low R146, high R124, low R123, high C97
        let f = points[4];
        let masked = |t| p.masked(47000., 2e-9, t);
        check_spice(&s, "early", masked(50e-6), 12e-6);
        check_spice(
            &s,
            "high",
            100e-6 + edge(START, |t| masked(t) >= 0.75 * p.v),
            10e-9,
        );
        check_spice(&s, "start", masked(START), 2e-6);
        check_spice(
            &s,
            "low",
            100e-6 + FALL + edge(START, |t| f.fast(500e-12, t) >= 0.25 * f.v),
            10e-9,
        );
        check_spice(&s, "fast", f.fast(500e-12, 50e-6), 10e-6);
        println!("Five independent ngspice checks passed.");
        // A concrete zero-input-current witness. Use the same components
        // and rail for both cases. Start with the line and pin discharged.
        let step = |q: Net, t: f64| q.dc((p.v - DROP) * (1. - q.residual(t, 2e-9, false)), 0., 0.);
        let (q, k) = p.bridge(47000.);
        let mut rows = String::new();
        for (name, net, frac) in [("intact", p, 0.), ("47k", q, k)] {
            // PERMIT rises at t=0. A healthy U40 rises 13.6 us later.
            let history = |t| frac * step(net, t) + (1. - frac) * step(net, t - 13.6e-6);
            let failed = |t| frac * step(net, t);
            let good = history(START);
            let bad = failed(START);
            // U40 drops at 12 ms while PERMIT stays asserted.
            let loss = |t: f64| history(t) - (1. - frac) * step(net, (t - 12e-3).max(0.));
            let late = loss(22e-3);
            assert!(good >= 0.75 * p.v && failed(50e-6) < 0.25 * p.v);
            if name == "intact" {
                assert!(history(50e-6) < 0.25 * p.v);
            }
            println!("{name}, GPIO35 V at 50 us / 2 ms with U40 healthy {:.6} / {good:.6}, low {:.6} / {bad:.6}, 10 ms after loss {late:.6}",history(50e-6),failed(50e-6));
            rows.push_str(&format!("{name} {:.6}\n", p.v));
            for sample in 0..=8 {
                let t = START + sample as f64 * 10e-3;
                rows.push_str(&format!(
                    "{:.6} {:.6} {:.6}\n",
                    history(t),
                    failed(t),
                    loss(t)
                ));
            }
        }
        std::fs::write("levels.txt", rows).unwrap();
    }
}
fn main() {
    model::run();
}
