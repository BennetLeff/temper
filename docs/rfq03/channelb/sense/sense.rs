// Reduced divider and differential comparator. No implied threshold for restart.
use std::{collections::BTreeMap, fmt::Write, fs, process::Command};

fn parallel(a: f64, b: f64) -> f64 {
    a * b / (a + b)
}

fn main() {
    let rows: BTreeMap<_, _> = include_str!("../parts.tsv")
        .lines()
        .map(|row| row.split_once('\t').unwrap())
        .collect();
    let value = |r: &str| {
        let v = rows[r].split('\t').nth(2).unwrap();
        v.strip_suffix("kohm").unwrap().parse::<f64>().unwrap() * 1000.
    };
    let d: [f64; 10] =
        std::array::from_fn(|i| value(&format!("R{}", 159 + i + usize::from(i >= 6))));
    assert_eq!(
        d,
        [220e3, 220e3, 220e3, 220e3, 10e3, 10e3, 10e3, 220e3, 10e3, 220e3]
    );
    assert_eq!(rows["C190"].split('\t').nth(2), Some("1nF"));
    let hi: f64 = d[..4].iter().sum();
    let lo = parallel(d[4], d[5]);
    let ratio = 1. + hi / lo;
    let tau = parallel(hi + lo, 440e3) * 18.4e-6;
    let threshold = ratio * 3.3 * d[6] / d[7];
    println!("Nominal ratio 1/{ratio:.0}, input at 170 V {:.4} V, threshold {threshold:.2} V. Two-path RC tau {tau:.6} s.",170./ratio);

    // Ten independent resistors, supply, common mode, gain, amplifier offset,
    // bias current, and comparator decision error. Two endpoints per variable.
    let mut min = f64::INFINITY;
    let mut max = f64::NEG_INFINITY;
    for mask in 0..65536u32 {
        let sign = |i: usize| if mask & (1 << i) == 0 { -1. } else { 1. };
        let r: [f64; 10] = std::array::from_fn(|i| d[i] * (1. + 0.01 * sign(i)));
        let hi: f64 = r[..4].iter().sum();
        let lo = parallel(r[4], r[5]);
        let rail = 3.3 * (1. + 0.05 * sign(10));
        let cm = 1.44 + 0.05 * sign(11);
        let gain = 1. + 0.002 * sign(12);
        let offset = 0.001 * sign(13);
        let bias = 15e-9 * sign(14);
        let cmp = 0.005 * sign(15);
        // V+ = a*(cm+diff/2), V- = b*(cm-diff/2)+(1-b)*rail
        let a = r[7] / (r[7] + r[6]);
        let b = r[9] / (r[9] + r[8]);
        let diff = 2. * ((1. - b) * rail + (b - a) * cm + cmp) / (a + b);
        let vin = (diff - offset) / gain + bias * parallel(hi, lo);
        let v = vin * (1. + hi / lo);
        min = min.min(v);
        max = max.max(v);
    }
    assert!(min > 0. && min < threshold && threshold < max && max < 170.);
    println!("65536 illustrative corners span {min:.2} to {max:.2} V. No safe-voltage criterion.");

    // Force an input trajectory. Keep hot and cold reference at mathematical
    // zero in this behavioral deck. No physical connection is implied.
    let mut deck=String::from("Temper observer negative controls\nVbus bus 0 170\nVcc cc 0 3.3\nVac ac 0 sin(0 170 60)\nBwave wave 0 v=abs(v(ac))\n");
    let mut expected = BTreeMap::new();
    let mut hidden = vec![];
    for case in 0..14 {
        let mut r = d;
        if (1..=12).contains(&case) {
            let idx = (case - 1) % 6;
            r[idx] = if case <= 6 { 1e12 } else { 1e-3 };
        }
        let top = if case == 13 { "wave" } else { "bus" };
        let nodes = [top, "a", "b", "c", "s", "s"];
        let ends = ["a", "b", "c", "s", "0", "0"];
        let suffix = |n: &str| {
            if ["0", "wave", "bus"].contains(&n) {
                n.to_string()
            } else {
                format!("{n}{case}")
            }
        };
        for i in 0..6 {
            writeln!(
                deck,
                "R{case}_{i} {} {} {}",
                suffix(nodes[i]),
                suffix(ends[i]),
                r[i]
            )
            .unwrap();
        }
        writeln!(deck, "C{case} s{case} 0 1n").unwrap();
        if case != 13 {
            let bot = parallel(r[4], r[5]);
            let vin = 170. * bot / (bot + r[..4].iter().sum::<f64>());
            writeln!(deck, ".meas tran in{case} find v(s{case}) at=2m").unwrap();
            expected.insert(format!("in{case}"), vin);
            if vin < 3.3 * d[6] / d[7] {
                hidden.push(format!(
                    "R{} {}",
                    159 + (case - 1) % 6,
                    if case <= 6 { "open" } else { "short" }
                ));
            }
        } else {
            writeln!(
                deck,
                "Bp p 0 v=1.44+v(s13)/2\nBn n 0 v=1.44-v(s13)/2
R166 p plus {}\nR167 plus 0 {}\nR168 n minus {}\nR169 minus cc {}
Bdelta delta 0 v=v(plus)-v(minus)
.meas tran low trig v(delta) val=0 fall=1 targ v(delta) val=0 rise=2",
                r[6], r[7], r[8], r[9]
            )
            .unwrap();
        }
    }
    deck.push_str(".tran 1u 12m 0 1u\n.end\n");
    fs::write("observe.cir", deck).unwrap();
    let run = Command::new("ngspice")
        .args(["-n", "-b", "observe.cir"])
        .output()
        .unwrap();
    let log = String::from_utf8(run.stdout).unwrap();
    let err = String::from_utf8_lossy(&run.stderr);
    assert!(
        run.status.success() && !log.contains("failed!") && !err.contains("Error"),
        "{log}\n{err}"
    );
    let mut valley = None;
    for line in log.lines() {
        if let Some((key, v)) = line.split_once('=') {
            let number = || v.split_whitespace().next().unwrap().parse::<f64>().unwrap();
            if let Some(want) = expected.remove(key.trim()) {
                assert!((number() - want).abs() < 2e-6, "{key} {v} {want}");
            } else if key.trim() == "low" {
                valley = Some(number());
            }
        }
    }
    assert!(expected.is_empty(), "{expected:?}");
    assert_eq!(hidden.len(), 6);
    let width = valley.unwrap();
    let ideal = (threshold / 170.).asin() / (60. * std::f64::consts::PI);
    assert!((width - ideal).abs() < 2e-6, "{width} vs {ideal}");
    println!("ngspice matched a healthy divider and 12 single faults at 170 V.");
    println!(
        "Six faults hide 170 V in the reduced model. {}.",
        hidden.join(", ")
    );
    println!("Forced 170 V peak full-wave input at 60 Hz gives {:.3} ms below threshold around a live zero crossing.",width*1000.);
    println!("A low indication cannot establish feed interruption or permit restart.");
}
