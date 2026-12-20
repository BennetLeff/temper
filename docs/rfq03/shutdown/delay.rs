// RC sensitivity only. No timer is connected to U88.
fn main() {
    for cap_nf in [33_f64, 100., 150.] {
        for initial in [0.10, 1.20] {
            let (mut min, mut max) = (f64::INFINITY, 0_f64);
            for bits in 0..64 {
                let pick = |i, a, b| if bits & (1 << i) == 0 { a } else { b };
                let vcc = 3.3 * pick(0, 0.95, 1.05);
                let r = 10000. * pick(1, 0.99, 1.01);
                let c = cap_nf * 1e-9 * pick(2, 0.8, 1.2);
                let final_v = vcc - pick(3, 0., 0.10) + r * pick(4, -5e-6, 5e-6);
                let vt = vcc * pick(5, 0.45, 0.70);
                assert!(initial < vt && vt < final_v);
                let ratio: f64 = (final_v - initial) / (final_v - vt);
                let us = r * c * 1e6 * ratio.ln();
                min = min.min(us);
                max = max.max(us);
            }
            println!("10 kOhm + {cap_nf:.0} nF, initial {initial:.2} V: {min:.1}..{max:.1} us across 64 illustrative corners.");
            if cap_nf == 33. {
                assert_eq!(min > 107.31, initial < 1.);
            }
        }
    }
    // Ideal sustained current above the old detector threshold but below
    // fast OCP. A delay can entirely hide a finite packet at any phase.
    for us in [0_u32, 100, 150, 500, 1000, 2000] {
        let mut missed = 0;
        for start in [0, 25, 50, 100] {
            for cycles in [1, 3, 6, 12, 24, 48] {
                let detected = (0..=cycles * 1000).any(|k| {
                    let t = k as f64 / 1000.;
                    let current = 10. * (2. * std::f64::consts::PI * t).sin();
                    start as f64 + t * 1e3 / 60. >= us as f64 && current.abs() > 4.14
                });
                if !detected {
                    missed += 1;
                }
            }
        }
        println!("Blanking {us} us hides {missed}/24 finite 10 A peak, 60 kHz packets under ideal detection.");
        if us == 0 {
            assert_eq!(missed, 0);
        }
        if us >= 1000 {
            assert_eq!(missed, 24);
        }
    }
}
