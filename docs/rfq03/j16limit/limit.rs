#[allow(dead_code)]
mod limit {
    include!("../edgewire/simulate.rs");
    #[derive(Copy, Clone)]
    struct Load {
        pf: f64,
        resistance: f64,
    }
    fn cap(maximum: u32, mut passes: impl FnMut(f64) -> bool) -> u32 {
        assert!(passes(100.) && !passes(maximum as f64));
        let (mut lo, mut hi) = (100, maximum);
        while hi - lo > 1 {
            let mid = (lo + hi) / 2;
            if passes(mid as f64) {
                lo = mid;
            } else {
                hi = mid;
            }
        }
        assert!(passes(lo as f64) && !passes(hi as f64));
        lo
    }
    fn worst_time(max: f64, mut passes: impl FnMut(f64) -> bool) -> f64 {
        let (mut lo, mut hi) = (0., max);
        assert!(passes(hi));
        for _ in 0..42 {
            let mid = (lo + hi) * 0.5;
            if passes(mid) {
                hi = mid;
            } else {
                lo = mid;
            }
        }
        hi * 1e6
    }
    // Return the smallest margin over all grid points and the corresponding case.
    fn fault(load: Load, line: f64, t: f64) -> (f64, String) {
        let mut margin = f64::INFINITY;
        let mut name = String::new();
        for v in [3.0_f64, 3.135, 3.3, 3.465, 3.6] {
            for pu in [4., 5.] {
                for pd in [5., 6.] {
                    for m in 0..128 {
                        let sign = |bit| if m & (1i32 << bit) == 0 { -1. } else { 1. };
                        let tol = |bit| 1. + 0.01 * sign(bit);
                        let up = 3240. * pu * tol(1);
                        let sink = 6040. * tol(0) / pd;
                        let d = 1. / (1. / (1e6 * tol(4)) + 1. / load.resistance);
                        let shift = 50e-9 * sign(5) * d;
                        let origin = v - shift;
                        let c = Circuit {
                            v: origin + up * (33e-6 * sign(6) - shift / sink),
                            up,
                            b: 1e4 * tol(2),
                            d,
                            c: (1002. + 50. * sign(3) + load.pf) * 1e-12,
                            h: line * 1e-12,
                            sink,
                            bridge: f64::INFINITY,
                        };
                        let result = c.step(
                            State {
                                wire: origin,
                                pin: origin,
                            },
                            t,
                            true,
                            0.,
                            0.,
                        );
                        let error =
                            (0.8 - result.wire).min((v * 0.25).min(0.8) - result.pin) - shift;
                        if error < margin {
                            margin = error;
                            name = format!("{v}/{pu}/{pd}/{m}");
                        }
                    }
                }
            }
        }
        (margin, name)
    }
    fn edge(load: Load, line: f64, t: f64, low: bool) -> (f64, String) {
        let mut margin = f64::INFINITY;
        let mut name = String::new();
        for v in [3.0_f64, 3.135, 3.3, 3.465, 3.6] {
            for pu in [4., 5.] {
                for bridge in [1e12, 47000., 39000.] {
                    for m in 0..64 {
                        let sign = |bit| if m & (1i32 << bit) == 0 { -1. } else { 1. };
                        let tol = |bit| 1. + 0.01 * sign(bit);
                        let c = Circuit {
                            v,
                            up: 3240. * pu * tol(0),
                            b: 1e4 * tol(1),
                            d: 1. / (1. / (1e6 * tol(2)) + 1. / load.resistance),
                            c: (1002. + 50. * sign(3) + load.pf) * 1e-12,
                            h: line * 1e-12,
                            sink: 1960. * tol(4) + if m & 32 == 0 { 0. } else { 50. },
                            bridge,
                        };
                        let init = if low { v + 0.05 } else { 0. };
                        let permit = if low {
                            v
                        } else if v == 3.0 {
                            2.4
                        } else {
                            v - 0.12
                        };
                        let result = c.step(
                            State {
                                wire: init,
                                pin: init,
                            },
                            t,
                            low,
                            permit,
                            if low { -1. } else { 1. },
                        );
                        let error = if low {
                            0.25 * v - result.pin
                        } else {
                            result.pin - 0.75 * v
                        };
                        if error < margin {
                            margin = error;
                            name = format!("{v}/{pu}/{bridge}/{m}");
                        }
                    }
                }
            }
        }
        (margin, name)
    }

    fn measured(log: &str, id: &str) -> f64 {
        let mut values = log.lines().filter_map(|x| {
            let (a, b) = x.split_once('=')?;
            (a.trim() == id).then(|| b.trim().parse::<f64>().unwrap())
        });
        let got = values.next().unwrap();
        assert!(values.next().is_none() && got.is_finite());
        got
    }
    fn measurements() {
        // Compare the six independent SPICE pairs against the worst grid member.
        let log = std::fs::read_to_string("spice.log").unwrap();
        let mut max = 0_f64;
        let mut n = 0;
        println!("mode\tload_pF\tmodel_V\tngspice_V\tpass");
        for (pair, pf, resistance, boundary, threshold) in [
            ("ta", 0., f64::INFINITY, 15224, 0.80),
            ("tc", 100., f64::INFINITY, 14276, 0.80),
            ("ra", 0., f64::INFINITY, 5306, 2.25),
            ("rc", 100., 1e6, 4857, 2.25),
            ("fa", 0., f64::INFINITY, 5484, 0.75),
            ("fc", 100., f64::INFINITY, 4642, 0.75),
        ] {
            for delta in 0..=1u8 {
                let l = Load { pf, resistance };
                let line = (boundary + i32::from(delta)) as f64;
                let node = pair.as_bytes()[0];
                let id = format!("{}{}_v", node as char, (pair.as_bytes()[1] + delta) as char);
                let got = measured(&log, &id);
                let (m, corner) = match node {
                    b't' => fault(l, line, 50e-6),
                    b'r' => edge(l, line, 180e-6, false),
                    _ => edge(l, line, 50e-6, true),
                };
                let expected = match node {
                    b't' => "3.6/4/5/125",
                    b'r' => "3/5/1000000000000/11",
                    _ => "3/4/39000/62",
                };
                assert_eq!(corner, expected);
                let sign = if node == b'r' { 1. } else { -1. };
                let want = threshold + sign * m;
                let residual = (want - got).abs();
                assert!(residual < 1e-6, "{id} SPICE mismatch {residual}");
                assert_eq!(m >= 0., delta == 0);
                assert_eq!((got - threshold) * sign >= 0., delta == 0);
                println!("{id}\t{line}\t{want:.9}\t{got:.9}\t{}", delta == 0);
                max = max.max(residual);
                n += 1;
            }
        }
        eprintln!(
            "{n} boundary voltages within {:.3} uV of ngspice",
            max * 1e6
        );
    }

    fn pulse() {
        // A strong disturbance fixes J16.1. Start at zero or the settled nominal sink LOW.
        let c = Circuit {
            v: 3.3,
            up: 16200.,
            b: 10000.,
            d: 1e6,
            c: 1002e-12,
            h: 4000e-12,
            sink: 1980.,
            bridge: 1e12,
        };
        let low = c.step(State { wire: 0., pin: 0. }, 0.1, true, 3.3, 0.).pin;
        let high = 3.3 / 1.01;
        let tau = 10000. / 1.01 * c.c;
        println!("pulse_start_V\t2us_peak_V\tinto_band_us\tbelow_VIL");
        for initial in [0., low] {
            let peak = high + (initial - high) * (-2e-6 / tau).exp();
            let time = -tau * ((high - 0.825) / (high - initial)).ln() * 1e6;
            assert_eq!(peak <= 0.825, initial == 0.);
            if initial > 0. {
                let log = std::fs::read_to_string("pulse.log").unwrap();
                let base = measured(&log, "base_v");
                let end = measured(&log, "peak_v");
                assert!(
                    (base - low).abs() < 2e-6 && (end - peak).abs() < 2e-6,
                    "pulse SPICE mismatch"
                );
                assert!(base < 0.825 && end > 0.825 && end < 2.475);
            }
            assert!(initial < 0.825 && peak < 2.475);
            println!("{initial:.6}\t{peak:.6}\t{time:.6}\t{}", peak <= 0.825);
        }
    }

    pub fn limits() {
        println!("extra_pin_pF\tprobe_Mohm\ttied_max_pF\trise_max_pF\tfall_max_pF\t13nF_tied_us\t4nF_rise_us\t4nF_fall_us");
        let mut count = 0;
        for pf in [0., 15., 50., 100.] {
            for resistance in [f64::INFINITY, 10e6, 1e6] {
                let load = Load { pf, resistance };
                let tied = cap(30000, |line| fault(load, line, 50e-6).0 >= 0.);
                let rise = cap(10000, |line| edge(load, line, 180e-6, false).0 >= 0.);
                let fall = cap(10000, |line| edge(load, line, 50e-6, true).0 >= 0.);
                let a = worst_time(1e-3, |t| fault(load, 13000., t).0 >= 0.);
                let b = worst_time(1e-3, |t| edge(load, 4000., t, false).0 >= 0.);
                let c = worst_time(1e-3, |t| edge(load, 4000., t, true).0 >= 0.);
                assert!(a < 50. && b < 180. && c < 50.);
                println!(
                    "{pf}\t{}\t{tied}\t{rise}\t{fall}\t{a:.6}\t{b:.6}\t{c:.6}",
                    resistance / 1e6
                );
                // Sample inside the proposed ceilings separately from the boundary search.
                for k in 1..=65 {
                    assert!(fault(load, 200. * k as f64, 50e-6).0 >= 0.);
                    count += 2560;
                }
                for k in 1..=40 {
                    assert!(edge(load, 100. * k as f64, 180e-6, false).0 >= 0.);
                    assert!(edge(load, 100. * k as f64, 50e-6, true).0 >= 0.);
                    count += 1920;
                }
            }
        }
        eprintln!("{count} sampled cases inside the proposed ceilings");
        measurements();
        pulse();
    }
    pub fn screen(args: &[String]) -> bool {
        let [mode, feedback, tied, pin, probe] = args else {
            return false;
        };
        if mode != "--screen" {
            return false;
        }
        let (Ok(single), Ok(joint), Ok(pf)) = (
            feedback.parse::<f64>(),
            tied.parse::<f64>(),
            pin.parse::<f64>(),
        ) else {
            return false;
        };
        let resistance = match probe.as_str() {
            "none" => f64::INFINITY,
            _ => match probe.parse::<f64>() {
                Ok(r) if r >= 1. && (r * 1e6).is_finite() => r * 1e6,
                _ => return false,
            },
        };
        let load = Load { pf, resistance };
        (100.0..=4000.0).contains(&single)
            && (200.0..=13000.0).contains(&joint)
            && (0.0..=100.0).contains(&pf)
            && fault(load, joint, 50e-6).0 >= 0.
            && edge(load, single, 180e-6, false).0 >= 0.
            && edge(load, single, 50e-6, true).0 >= 0.
    }
}
fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.is_empty() {
        limit::limits();
        return;
    }
    if !limit::screen(&args) {
        eprintln!("Outside trial or invalid. Expected --screen feedback_pF tied_pF extra_pin_pF probe_Mohm_or_none");
        std::process::exit(2);
    }
    println!(
        "Inside modeled timing limits only. Noise, physical verification and release still open."
    );
}
