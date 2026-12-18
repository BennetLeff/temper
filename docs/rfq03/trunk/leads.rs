// Sensitivity to length only, on the existing R8 DC circuit. No device I/O.
use std::{f64::consts::PI, fmt::Write, fs, process::Command};
const DECK: &str = include_str!("../signals/oracle.cir");
const TEMPS: [i32; 6] = [0, 25, 100, 150, 200, 250];
fn main() {
    let (base, _) = DECK.split_once(".control\n").unwrap();
    let mut deck = format!("{base}.control\nset numdgt=14\nset wr_singlescale\n");
    // Keep alloy and contact assumptions from sensor-r3. Last two rows stress wire DCR.
    let fixed = 0.43e-6 * 0.020 / (PI * (0.04e-3_f64).powi(2)) + 0.020;
    let wire = |a: f64, b: f64| fixed + 0.134 * a + 0.0842 * b;
    let stress = |a: f64, b: f64| fixed + (42.2 * a + 26. * b) / 304.8;
    let cases = [
        ("R8", 1.8),
        ("sensor_r3", wire(0.15, 0.60)),
        ("trial", wire(0.45, 0.20)),
        ("long", wire(0.45, 0.60)),
        ("long_catalog", stress(0.45, 0.60)),
    ];
    for (label, ohm) in cases {
        assert!((1.62..=1.98).contains(&ohm));
        for refdes in ["RFP", "RSP", "RSN", "RFN"] {
            writeln!(deck, "alter {refdes}={ohm:.12}").unwrap();
        }
        for t in TEMPS {
            let c = f64::from(t);
            let pt = 100. * (1. + 3.9083e-3 * c - 5.775e-7 * c * c);
            writeln!(deck,"alter RTD={pt:.12}\nop\nwrdata {label}-{t}.dat v(fp) v(inp) v(inn) v(w) v(threshold)").unwrap();
        }
    }
    deck.push_str("quit\n.endc\n.end\n");
    fs::write("trial.cir", deck).unwrap();
    let out = Command::new("ngspice")
        .args(["-n", "-b", "trial.cir"])
        .output()
        .unwrap();
    assert!(
        out.status.success()
            && !String::from_utf8_lossy(&out.stderr)
                .to_lowercase()
                .contains("error"),
        "{}",
        String::from_utf8_lossy(&out.stderr)
    );
    println!("case\ttemperature_C\tohm_per_lead\tideal_code\tdelta_code_vs_R8\tU10_mV\tdelta_U10_uV_vs_R8");
    let mut baseline = [(0., 0.); TEMPS.len()];
    for (label, ohm) in cases {
        for (i, t) in TEMPS.into_iter().enumerate() {
            let data = fs::read_to_string(format!("{label}-{t}.dat")).unwrap();
            let v: Vec<f64> = data
                .split_whitespace()
                .map(|x| x.parse().unwrap())
                .collect();
            assert!(v.len() == 6 && v.iter().all(|v| v.is_finite()));
            let code = 32768. * (v[2] - v[3]) / (2. - v[1]);
            let margin = v[5] - v[4];
            if label == "R8" {
                baseline[i] = (code, margin);
            }
            let (ref_code, ref_margin) = baseline[i];
            let dc = code - ref_code;
            let du = 1e6 * (margin - ref_margin);
            assert!(margin > 0. && code > 6000. && code < 16000.);
            println!(
                "{label}\t{t}\t{ohm:.6}\t{code:.5}\t{dc:.5}\t{:.5}\t{du:.4}",
                1e3 * margin
            );
        }
    }
}
