// All resistance values are in kOhm. Tests use DC, ideal outputs and
// zero input leakage. Passing the DC tests would only be necessary.
use std::fs;

const BRIDGE: f64 = 47.;
const VIL: f64 = 0.8;
const G: f64 = 1. / 10. + 2. / 100.1;
const DIV: f64 = 100. / 100.1;
fn parts() {
    let data = fs::read_to_string("endpoints.tsv").unwrap();
    for (board, net, pads, part) in [
        ("section", "bias_good", "R146.1", "RC1206FR-07220KL"),
        ("section", "bias_good_j4", "R146.2", "RC1206FR-07220KL"),
        ("section", "permit", "R6.1 R14.1", "0603WAF1000T5E"),
        ("section", "leg_a-permit_gate", "R6.2", "0603WAF1000T5E"),
        ("section", "leg_b-permit_gate", "R14.2", "0603WAF1000T5E"),
        ("section", "leg_a-permit_gate", "R7.1", "0603WAF1003T5E"),
        ("section", "leg_b-permit_gate", "R15.1", "0603WAF1003T5E"),
        ("section", "selv_gnd", "R7.2 R15.2", "0603WAF1003T5E"),
        ("controller", "permit", "R103.1", "RC0603FR-0710KL"),
        ("controller", "selv_gnd", "R103.2", "RC0603FR-0710KL"),
        ("controller", "bias_good_j4", "R124.1", "RC0603FR-0710KL"),
        ("controller", "BIAS_GOOD_RB", "R124.2", "RC0603FR-0710KL"),
        ("controller", "BIAS_GOOD_RB", "R123.1", "RC0603FR-071ML"),
        ("controller", "selv_gnd", "R123.2", "RC0603FR-071ML"),
    ] {
        for pad in pads.split_whitespace() {
            let key = format!("{board}\t{net}\t{pad}\t{part}\tpassive\t{part}\t");
            assert_eq!(
                data.lines().filter(|r| r.starts_with(&key)).count(),
                1,
                "{key}"
            );
        }
    }
}
fn main() {
    parts();
    // x=S/(P+D). For H >= 3/4 and F <= 1/4 we need
    // 0<=x<=1/3 and S <= 47*(1+x)/(2+3*x).
    let max_s = BRIDGE / 2.;
    let min_s = (3.6 * DIV / VIL - 1. - 1. / 3.) / G;
    assert!(min_s > max_s);
    println!("47k rejection requires S <= {max_s:.6} kOhm. 3.6 V short screen requires S >= {min_s:.6} kOhm.");
    // Gate denominator is bounded above by this convex function. Its
    // maximum on the closed interval occurs at one of the endpoints.
    let denom = |x: f64| 1. + x + G * BRIDGE * (1. + x) / (2. + 3. * x);
    let max_d = denom(0.).max(denom(1. / 3.));
    for v in [3.135, 3.3, 3.465, 3.6] {
        let gate = v * DIV / max_d;
        assert!(gate > VIL);
        println!("Assumed U40 {v:.3} V: hard-bridge gate >= {gate:.6} V for any divider satisfying both readback conditions.");
    }
    let log = fs::read_to_string("spice.log").unwrap();
    println!("case\tR146_kOhm\tR124_kOhm\tR123_kOhm\thealthy_V\tleakage_V\thard_bridge_gate_V\tH_ok\tF_ok\tgate_ok");
    for (name, s, p, d, want) in [
        ("base", 220., 10., 1000., [true, false, true]),
        ("trial", 10., 10., 150., [true, true, false]),
        ("edge", 23.5, 10., 1000., [true, false, false]),
    ] {
        let t = p + d;
        let parallel = s * t / (s + t);
        let h = 3.3 * d / (s + t);
        let f = 3.3 * parallel / (parallel + BRIDGE) * d / t;
        let gate = 3.6 * DIV / (1. + s * (G + 1. / t));
        for (suffix, expect) in [("h", h), ("f", f), ("g", gate)] {
            let key = format!("v({name}_{suffix}) = ");
            let mut found = log.lines().filter_map(|line| line.strip_prefix(&key));
            let got = found.next().unwrap().parse::<f64>().unwrap();
            assert!(
                found.next().is_none() && (got - expect).abs() < 1e-7,
                "{key}ngspice {got} vs analytical {expect}"
            );
        }
        let ok = [h >= 3.3 * 0.75, f <= 3.3 * 0.25, gate <= VIL];
        assert_eq!(ok, want);
        println!(
            "{name}\t{s}\t{p}\t{d}\t{h:.6}\t{f:.6}\t{gate:.6}\t{}\t{}\t{}",
            ok[0], ok[1], ok[2]
        );
    }
}
