//! Historical blower-tap sensitivity. No result here qualifies a fuse.
#[path = "loop.rs"]
mod circuit;
use circuit::Case;
use std::{f64::consts::PI, fs};

#[derive(Clone, Copy)]
struct Fuse {
    name: &'static str,
    melt: f64, // typical, not a lower or upper bound
    estimate_r: f64,
}
const ORDER: Fuse = Fuse {
    name: "3403.0279.23",
    melt: 39.,
    estimate_r: 0.175 / 3.15,
};
const OTHER: Fuse = Fuse {
    name: "3403.0278.23",
    melt: 24.,
    estimate_r: 0.205 / 2.5,
};
const OLD: Fuse = Fuse {
    name: "02153.15MXP",
    melt: 43.255,
    estimate_r: 0.02825,
};

fn peak(f: Fuse, series: f64, rf: f64, arc: f64, step: usize) -> (f64, usize, usize) {
    let mut worst = (0., 0, 0);
    for uh in [2, 10] {
        for phase in (0..1800).step_by(step) {
            let j = Case {
                r: series + rf,
                l: uh as f64 * 1e-6,
                phase: phase as f64 * PI / 1800.,
                melt: f.melt,
                arc,
            }
            .solve();
            if j > worst.0 {
                worst = (j, phase, uh);
            }
        }
    }
    worst
}

fn check_history(input: &str) {
    let v: Vec<f64> = input
        .split_whitespace()
        .map(|x| x.parse().unwrap())
        .collect();
    assert_eq!(v.len(), 7);
    assert!(
        (v[0] - 139.7).abs() < 1e-8 && v[1] == OLD.estimate_r && v[2] == OLD.melt,
        "old part"
    );
    assert!(
        (v[3] - 67.3642242).abs() < 1e-5 && v[3].round() == v[4],
        "old model"
    );
    assert!(v[4] == 67. && v[5] == 39. && v[6] == 0.175, "c28 evidence");
    let j = peak(OLD, 0.15, OLD.estimate_r, 200., 20).0;
    assert!((j - v[3]).abs() < 1.5, "historical grid divergence");
    println!(
        "Legacy {}: 1 us steps {:.4}, continuous melt/zero {:.4} A2s on the same 2 degree grid.",
        OLD.name, v[3], j
    );
}

fn table(f: Fuse) -> (f64, f64) {
    println!(
        "{} | melt {:.1} | voltage-drop proxy {:.3} mohm",
        f.name,
        f.melt,
        f.estimate_r * 1000.
    );
    println!("Va V | nominal | proxy worst | zero-Rf worst | required F1 melt | phase deg / uH");
    let mut examples = (0., 0.);
    for va in [0, 100, 150, 175, 200, 250, 300] {
        let chart = |series, rf| peak(f, series, rf, va as f64, 10);
        let nominal = chart(0.15, f.estimate_r);
        let worst = |rf| {
            [0.1425, 0.15, 0.1575]
                .map(|r| chart(r, rf))
                .into_iter()
                .max_by(|x, y| x.0.total_cmp(&y.0))
                .unwrap()
        };
        let proxy = worst(f.estimate_r);
        let zero = worst(0.);
        let larger = if zero.0 > proxy.0 { zero } else { proxy };
        if va == 200 {
            examples = (nominal.0, larger.0);
        }
        println!(
            "{va:3} | {:8.2} | {:8.2} | {:8.2} | {:8.2} | {} / {}",
            nominal.0,
            proxy.0,
            zero.0,
            2. * larger.0,
            larger.1 / 10,
            larger.2
        );
    }
    // Refine the 200 V scenario including the nominal case and both Rf assumptions.
    for rf in [0., f.estimate_r] {
        for r in [0.1425, 0.15, 0.1575] {
            let coarse = peak(f, r, rf, 200., 10).0;
            let fine = peak(f, r, rf, 200., 1).0;
            assert!(
                fine >= coarse && fine - coarse < 0.04,
                "grid sensitivity {fine} / {coarse}"
            );
        }
    }
    examples
}

fn main() {
    check_history(&fs::read_to_string("history").unwrap());
    let (nominal, stress) = table(ORDER);
    let (_, alt_stress) = table(OTHER);
    println!("F1 melt needed by the historical 2x screen at Va=200: nominal {:.2}, stress {:.2}, alternative F2 stress {:.2} A2s.",2.*nominal,2.*stress,2.*alt_stress);
    println!("Archived F1 comparison | allowed F2 clearing (melt / 2) | nominal | stress | 3x39 | alt stress");
    let rows = fs::read_to_string("f1").unwrap();
    let known = [
        ("KLDR025.TXP", "226.0"),
        ("CCMR020.TXP", "None"),
        ("KLKR020", "None"),
        ("FWC-25A10F", "60.0"),
        ("A60Q25-2", "None"),
        ("Bel 0ADEC9250-BE", "200.0"),
    ];
    assert_eq!(rows.lines().count(), known.len());
    for (row, (name, melt)) in rows.lines().zip(known) {
        let (id, value) = row.split_once('\t').unwrap();
        assert_eq!(id.split(" (").next(), Some(name), "candidate");
        assert_eq!(value, melt, "melt evidence {name}");
        let Ok(j) = value.parse::<f64>() else {
            println!("{name} | unknown | ? | ? | ? | ?");
            continue;
        };
        let status = |v| if j >= 2. * v { "meets" } else { "below" };
        println!(
            "{name} | {:.1} | {} | {} | {} | {}",
            j / 2.,
            status(nominal),
            status(stress),
            status(3. * ORDER.melt),
            status(alt_stress)
        );
    }
    println!("Actual selectivity unresolved. F1 absent from order BOM. Arc voltage and clearing integral unverified.");
}
