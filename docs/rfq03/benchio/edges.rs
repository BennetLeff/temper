// Sensitivity screen at VCC = 3 V. See README for TI limits and assumptions.
// Time constants use ohms and pF, so convert ps to us at output.
fn time(r: f64, c: f64, start: f64, finish: f64, threshold: f64) -> f64 {
    let fraction = (threshold - finish) / (start - finish);
    assert!(fraction > 0. && fraction < 1.);
    -r * c * fraction.ln() * 1e-6
}
fn main() {
    const SUPPLY: f64 = 3.;
    let (vt_lo, vt_hi) = ([0.89, 1.2], [1.48, 1.92]);
    println!("test\ttotal_pF\tmin_us\tmax_us");
    for c in [47., 100., 200., 500.] {
        let mut low = f64::INFINITY;
        let mut high = 0_f64;
        for r in [9900., 10100.] {
            for leakage in [-5e-6, 5e-6] {
                for threshold in vt_lo {
                    let t = time(r, c, SUPPLY, r * leakage, threshold);
                    low = low.min(t);
                    high = high.max(t);
                }
            }
        }
        assert!(low > 0. && high < 6.4);
        println!("J11_release\t{c}\t{low:.4}\t{high:.4}");
    }
    // An ideal source and exactly 1k. The far end drives the trial pad only.
    for c in [10., 100000.] {
        for (name, start, end, limits) in [
            ("trial_rise", 0., SUPPLY, vt_hi),
            ("trial_fall", SUPPLY, 0., vt_lo),
        ] {
            let [a, b] = limits.map(|v| time(1000., c, start, end, v));
            println!("{name}\t{c}\t{:.4}\t{:.4}", a.min(b), a.max(b));
        }
    }
    // Downstream RC example, 40 ohm driver and 10k pull, worst local slope
    // over 0.8 to 2.0 V. This is not an output transition guarantee.
    let r = 40. * 10000. / 10040.;
    let vmax = SUPPLY * 10000. / 10040.;
    println!("test\ttotal_pF\trise_ns_per_V\tfall_ns_per_V");
    for c in [20., 50., 100., 200., 500.] {
        let rise = r * c * 0.001 / (vmax - 2.);
        let fall = r * c * 0.001 / 0.8;
        assert_eq!(rise.max(fall) < 10., c <= 200.);
        println!("post_buffer\t{c}\t{rise:.4}\t{fall:.4}");
    }
}
