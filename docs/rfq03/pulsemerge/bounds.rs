// Times in ns, voltages in V. All thresholds are sensitivity assumptions.
const MIN_TAU: f64 = 940.5;
const MAX_TAU: f64 = 1060.5;
const ERR: f64 = 2.;
const RESIDUAL: f64 = 0.038;
const HEALTHY: f64 = 164.; // 163 ns plus 1 ns width variation
const MERGED: f64 = 230.; // two 65 ns highs and one missing 100 ns low

fn charge(start: f64, tau: f64, t: f64) -> f64 {
    3. - (3. - start) * (-t / tau).exp()
}
fn crossing(start: f64, tau: f64, v: f64) -> f64 {
    tau * ((3. - start) / (3. - v)).ln()
}
fn margins(low: f64, high: f64) -> (f64, f64) {
    let earliest = crossing(RESIDUAL, MIN_TAU, low) - ERR;
    let latest = crossing(0., MAX_TAU, high) + ERR;
    (earliest - HEALTHY, MERGED - latest)
}

fn main() {
    // Induction base requires a qualified initial discharge. Reject and
    // restart if any observed level falls outside the window.
    for (last, min_v, max_v, floor, nominal) in
        [(100., 0.24, 0.26, 65., 99.), (65., 0.35, 0.37, 100., 149.)]
    {
        let tail = 0.030 + 2.970 * f64::exp(-(last - ERR) / 10.5);
        assert!(tail <= RESIDUAL);
        assert!(crossing(tail, MIN_TAU, min_v) - ERR > floor);
        assert!(crossing(0., MAX_TAU, max_v) + ERR < nominal);
    }
    let healthy_peak = charge(RESIDUAL, MIN_TAU, HEALTHY + ERR);
    let merged_floor = charge(0., MAX_TAU, MERGED - ERR);
    println!("upper threshold must exceed {healthy_peak:.6} V and stay below {merged_floor:.6} V");
    // Choose a comparison point on a millivolt grid with ±10 mV spread.
    let mut valid = Vec::new();
    for mv in 11..2990 {
        let lo = (mv - 10) as f64 / 1000.;
        let hi = (mv + 10) as f64 / 1000.;
        let (a, b) = margins(lo, hi);
        assert_eq!(a > 0. && b > 0., lo > healthy_peak && hi < merged_floor);
        if a > 0. && b > 0. {
            valid.push((mv, a.min(b)));
        }
    }
    let &(mv, slack) = valid.iter().max_by(|a, b| a.1.total_cmp(&b.1)).unwrap();
    println!(
        "center range {}..{} mV, best grid center {mv} mV, minimum slack {slack:.6} ns",
        valid.first().unwrap().0,
        valid.last().unwrap().0
    );
    let lo = (mv - 10) as f64 / 1000.;
    let hi = (mv + 10) as f64 / 1000.;
    for (low, high) in [(0.80, 0.90), (0.65, 0.75), (0.55, 0.57), (lo, hi)] {
        let (a, b) = margins(low, high);
        println!("{low:.3}..{high:.3} V: healthy slack {a:.6} ns, merged slack {b:.6} ns");
    }
    assert_eq!(mv, 550);
    // No phase continuity guarantee follows from a local width bound.
    // Test an omitted LOW inside the 72/110 ns counterexample.
    let fast = charge(0.03, MIN_TAU, 254.);
    assert!(fast < 0.75 && fast > hi);
    println!("254 ns merged HIGH at fast corner: {fast:.6} V");
    let cold = charge(0., MAX_TAU, 98. - ERR);
    let warm = charge(30. / 1020., MAX_TAU, 98. - ERR);
    assert!(cold < 0.26 && warm > 0.26);
    println!("98 ns HIGH at slow corner: cold {cold:.6} V, divider {warm:.6} V");

    let mut counts = [0; 3];
    for r in [990., 1010.] {
        for c in [950., 1050.] {
            let tau = r * c / 1000.;
            let bleed = tau * 10. / (r + 10.);
            let ground = 30. / (r + 10.);
            assert!(ground <= 0.030 && bleed <= 10.5);
            for add in [-ERR, ERR] {
                for ceiling in [lo, hi] {
                    for start in [0., RESIDUAL] {
                        for length in [230., 265.] {
                            assert!(charge(start, tau, length + add) > ceiling);
                            counts[2] += 1;
                        }
                    }
                }
                for drain in [-ERR, ERR] {
                    for ceiling in [lo, hi] {
                        // Each nominal level, with independent variation on either side
                        // of the missing pulse. Include both clock periods.
                        for low in [150, 163] {
                            for (width, opposite, minimum) in [(100, low, 0.26), (low, 100, 0.37)] {
                                for left in width - 1..=width + 1 {
                                    for middle in opposite - 1..=opposite + 1 {
                                        for right in width - 1..=width + 1 {
                                            for before in [0., 3.] {
                                                let init = ground
                                                    + (before - ground)
                                                        * (-(middle as f64 + drain) / bleed).exp();
                                                let sample = charge(init, tau, left as f64 + add);
                                                assert!(sample >= minimum && sample < ceiling);
                                                let reset = ground
                                                    + (sample - ground)
                                                        * (-(middle as f64 + drain) / bleed).exp();
                                                let second = charge(reset, tau, right as f64 + add);
                                                assert!(second >= minimum && second < ceiling);
                                                counts[0] += 1;
                                                let merged = charge(
                                                    init,
                                                    tau,
                                                    (left + middle + right) as f64 + add,
                                                );
                                                assert!(merged > ceiling);
                                                counts[1] += 1;
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
    println!(
        "healthy accepted {}, nominal merges rejected {}, limiting merges rejected {}",
        counts[0], counts[1], counts[2]
    );
}
