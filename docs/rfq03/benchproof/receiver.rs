// Proposed sensing *experiment*. Nothing in this file is added to the board.
use std::{fs, process::Command};
fn spice(text: &str) -> Vec<f64> {
    fs::write("test.cir", text).unwrap();
    let run = Command::new("ngspice")
        .args(["-n", "-b", "test.cir"])
        .output()
        .unwrap();
    let log = String::from_utf8(run.stdout).unwrap();
    assert!(run.status.success() && !log.contains("failed"), "{log}");
    log.lines()
        .filter(|l| l.starts_with("reading_"))
        .map(|l| {
            l.split_once('=')
                .unwrap()
                .1
                .split_whitespace()
                .next()
                .unwrap()
                .parse()
                .unwrap()
        })
        .collect()
}
fn main() {
    // Independent +/-5% board and receiver rails, 1% resistors, +/-100 mV return
    // offset applied to board sources only, +/-0.5 uA receiver leakage.
    let mut high_min: f64 = 10.;
    let mut low_max: f64 = 0.;
    let (mut open_min, mut open_max) = (10f64, 0f64);
    let mut guard = f64::INFINITY;
    for bits in 0..256 {
        let side = |i| if bits & (1 << i) == 0 { -1. } else { 1. };
        let (rail, obs) = (3.3 + 0.165 * side(0), 3.3 + 0.165 * side(1));
        let (up, down) = (100000. + 1000. * side(2), 100000. + 1000. * side(3));
        let (tap, pull) = (10000. + 100. * side(4), 10000. + 100. * side(5));
        let (offset, leak) = (0.1 * side(6), 0.5e-6 * side(7));
        let v = |src: f64, r: f64| (src / r + rail / up + leak) / (1. / r + 1. / up + 1. / down);
        let open = v(0., f64::INFINITY);
        open_min = open_min.min(open);
        open_max = open_max.max(open);
        let low = v(0.4 + offset, tap);
        let high = v(obs - 0.4 + offset, tap).min(v(obs + offset, tap + pull));
        low_max = low_max.max(low);
        high_min = high_min.min(high);
        guard = guard
            .min(0.9 - low)
            .min(high - 2.3)
            .min(open - 0.9)
            .min(2.3 - open);
    }
    assert!(guard > 0.);
    println!("Proposed ADC input, two 100k bias resistors. 256 illustrative static corners.");
    println!("Low <= {low_max:.3} V, high >= {high_min:.3} V, open {open_min:.3}..{open_max:.3} V. 0.9/2.3 V decisions leave {guard:.3} V before ADC and noise error.");
    println!("Nominal SPICE, lumped cable. Command columns: average ns/V from 0.8 to 2.0, inverse slope at 0.8 on active fall, high-Z decay ns/V. CT columns: peak volts after a single isolated pulse, no residual.");
    println!("pF rise fall slowest_fall high_Z CT_0.5us CT_2us CT_6us");
    for c in [47, 100, 200, 500] {
        let result = spice(&format!(
            "Command 40 ohm drive, then simulate release of a different charged input
Vdrive src 0 PULSE(0 3.3 10n 0.1n 0.1n 1u 40u)
Rsource src cmd 40
Rpd cmd 0 10k
Cload cmd 0 {c}p
Rpassive off 0 10k
Cpassive off 0 {c}p IC=3.3
.tran 0.05n 14u UIC
.meas tran reading_r TRIG v(cmd) VAL=0.8 RISE=1 TARG v(cmd) VAL=2.0 RISE=1
.meas tran reading_f TRIG v(cmd) VAL=2.0 FALL=1 TARG v(cmd) VAL=0.8 FALL=1
.meas tran reading_z TRIG v(off) VAL=2.0 FALL=1 TARG v(off) VAL=0.8 FALL=1
.end
"
        ));
        let [r, f, z] = result[..] else { panic!() };
        let re = 1. / (1. / 40. + 1. / 10000.);
        let tau = re * c as f64 * 1e-12;
        let exp = 1.2f64;
        assert!((f / tau - (2f64 / 0.8).ln()).abs() < 0.005);
        assert!((z / (10000. * (c as f64) * 1e-12) - (2f64 / 0.8).ln()).abs() < 0.005);
        assert!(z * 1e9 / exp > 10.);
        let mut peaks = vec![];
        for ns in [500, 2000, 6000] {
            let result = spice(&format!(
                "Digital indication at R194 with receiver bias
Vtap src 0 PULSE(0 3.3 1u 0.1n 0.1n {ns}n 20u)
Vbias rail 0 3.3
Rseries src adc 10k
Rup rail adc 100k
Rdn adc 0 100k
Ccable adc 0 {c}p
.tran 1n 12u
.meas tran reading_ct MAX v(adc) FROM=1u TO=11u
.end
"
            ));
            let [peak] = result[..] else { panic!() };
            let analytic = 3.3 / 12.
                + (3.3 * 10. / 12.) * (1. - (-(ns as f64) * 1e3 / (c as f64 * 10000. / 1.2)).exp());
            assert!((peak - analytic).abs() < 0.002);
            peaks.push(peak);
        }
        assert!(peaks[0] < 2.3);
        println!(
            "{c} {:.2} {:.2} {:.2} {:.1} {:.3} {:.3} {:.3}",
            r * 1e9 / exp,
            f * 1e9 / exp,
            tau * 1e9 / 0.8,
            z * 1e9 / exp,
            peaks[0],
            peaks[1],
            peaks[2]
        );
    }
}
