// DC sensitivity at the TI 3.0 V drive/threshold test point only.
// Positive leakage flows into the node. Series resistance and shunt are in ohms.
fn node(v: f64, series: f64, pull: f64, leakage: f64) -> f64 {
    (v + leakage * series) * pull / (pull + series)
}

fn main() {
    let mut low = 0.0_f64;
    let mut high = 3.0_f64;
    let mut p_low = 0.0_f64;
    let mut p_high = 3.0_f64;
    let mut open = 0.0_f64;
    let mut broken = 0.0_f64;
    let mut cases = 0;
    for a in [0.99, 1.01] {
        for b in [0.99, 1.01] {
            for c in [0.99, 1.01] {
                for d in [0.99, 1.01] {
                    for e in [0.99, 1.01] {
                        let r1 = 10000.0 * a;
                        let r2 = 10000.0 * b;
                        // Both input pulls intact or either one open.
                        for pull in [r1 * r2 / (r1 + r2), r1, r2] {
                            let src = 330.0 * c;
                            let series = 390.0 * d;
                            let pd = 6800.0 * e;
                            assert!(3.0 / pull + 5e-6 < 0.016);
                            assert!(3.0 / pd + 100e-6 < 0.016);
                            high = high.min(node(2.4, src, pull, -5e-6));
                            low = low.max(node(0.4, src, pull, 5e-6));
                            open = open.max(pull * (5e-6 + 10e-6));
                            p_high = p_high.min(node(2.4, series, pd, -1e-6));
                            p_low = p_low.max(node(0.4, series, pd, 100e-6));
                            broken = broken.max(pd * (100e-6 + 10e-6));
                            cases += 1;
                        }
                    }
                }
            }
        }
    }
    assert!(high > 1.92 && low < 0.89 && open < 0.89);
    assert!(p_high > 2.1 && p_low < 0.9 && broken < 0.9);
    println!("{cases} matched 3.0 V DC cases, voltages in V");
    println!("U53.A high >= {high:.4}, low <= {low:.4}, inactive driver <= {open:.4}");
    println!("U8.P03 high >= {p_high:.4}, low <= {p_low:.4}, inactive U53 <= {broken:.4}");
}
