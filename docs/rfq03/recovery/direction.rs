// Behavioral discrimination screen, never an inhibit or an extinction proof.
use std::{fs, process::Command};
const FRONT: &str = include_str!("direction.cir");
const OFF: &str = include_str!("../shutdown/bridge.cir");
#[derive(Clone, Copy)]
struct Start {
    l: f64,
    r: f64,
    c: f64,
    cb: f64,
    i: f64,
    vc: f64,
    bus: f64,
    cp: f64,
}
fn run(s: Start, pre: f64, esl: f64, fault: Option<f64>, step: f64) -> Vec<[f64; 5]> {
    let mut d = OFF.split_once(".tran").unwrap().0.replacen(
        "All four gates off.",
        "Signed current trial.",
        1,
    ) + FRONT;
    let start = fault.unwrap_or(250.);
    for (k, v) in [
        ("L", s.l * 1e-6),
        ("R", s.r),
        ("C", s.c * 1e-6),
        ("CB", s.cb * 1e-6),
        ("I0", s.i),
        ("VC", s.vc),
        ("BUS", s.bus),
        ("CP", s.cp * 1e-9),
        ("STEP", step * 1e-9),
        ("LS", esl * 1e-9),
        ("PRE", pre),
        ("START", start * 1e-6),
        ("SECOND", (start + 1e6 / 120000.) * 1e-6),
    ] {
        d = d.replace(&format!("@{k}@"), &format!("{v:.12e}"));
    }
    d = d.replace("@N@", "1");
    assert!(!d.contains('@'));
    fs::write("detector.cir", d).unwrap();
    if std::path::Path::new("raw.dat").exists() {
        fs::remove_file("raw.dat").unwrap();
    }
    let p = Command::new("ngspice")
        .args(["-n", "-b", "detector.cir"])
        .output()
        .unwrap();
    let err = String::from_utf8(p.stderr).unwrap();
    assert!(
        p.status.success() && !err.contains("aborted") && !err.contains("Error"),
        "{err}"
    );
    let data: Vec<[f64; 5]> = fs::read_to_string("raw.dat")
        .unwrap()
        .lines()
        .map(|l| {
            let a: Vec<f64> = l.split_whitespace().map(|x| x.parse().unwrap()).collect();
            assert!(a.iter().all(|x: &f64| x.is_finite()));
            [a[0] * 1e6, a[1], a[2] * 1000., a[3], a[4]]
        })
        .collect();
    assert!(data.len() > 1000 && data.last().unwrap()[0] > 179.9);
    data
}
fn threshold() -> (f64, f64) {
    // OUTP attenuated to ground. OUTN biased by observer rail. Comparator offset plus hysteresis allowance.
    let (mut lo, mut hi) = (f64::INFINITY, 0_f64);
    for k in 0..1024 {
        let pair = |i: usize, a: f64, b: f64| if k & (1 << i) == 0 { a } else { b };
        let a = 1. / (1. + pair(0, 0.99, 1.01) / pair(1, 21.78, 22.22));
        let b = 1. / (1. + pair(2, 0.99, 1.01) / pair(3, 21.78, 22.22));
        let vcm = pair(4, 1.39, 1.49);
        let delta = 2.
            * ((b - a) * vcm + (1. - b) * pair(5, 3.135, 3.465) + pair(6, -0.007, 0.007))
            / (a + b);
        let v = delta / (41. * pair(7, 0.9945, 1.0055)) + pair(8, -0.0001, 0.0001);
        let current = v / pair(9, 0.00099, 0.00101);
        lo = lo.min(current);
        hi = hi.max(current);
    }
    println!(
        "1024 assumed static corners, signed R5 trip {lo:.3}..{hi:.3} A. Nominal {:.3} A.",
        3.3 / 22. / 0.041
    );
    (lo * 0.041, hi * 0.041)
}
fn pulse(t: &[[f64; 5]], limit: f64, start: f64) -> Option<f64> {
    let mut first = None;
    for a in t {
        if a[0] < start || a[1] < limit {
            first = None;
            continue;
        }
        let x = *first.get_or_insert(a[0]);
        if a[0] - x >= 0.10 {
            return Some(x);
        }
    }
    None
}
fn main() {
    let (lo, hi) = threshold();
    let mut out=String::from("case\tbus_V\tI0_A\tVc0_V\tCp_nF\tESL_nH\tinitial_V\tfault_us\tstep_ns\tpeak_abs_tank_A\tpeak_draw_A\tpeak_after_4us_V\tfirst_low_us\tfirst_high_us\n");
    let mut tests = vec![];
    for row in include_str!("../shutdown/waveforms.tsv").lines().skip(1) {
        let p: Vec<_> = row.split_whitespace().collect();
        let n = |i: usize| p[i].parse::<f64>().unwrap();
        let s = Start {
            l: n(1),
            r: n(2),
            c: n(3),
            cb: n(4),
            i: n(5),
            vc: n(6),
            bus: n(7),
            cp: n(8),
        };
        for (pre, esl) in [(0., 0.), (2.4, 0.), (2.4, 0.5), (2.4, 2.)] {
            tests.push((p[0], s, pre, esl, None, 10.));
        }
    }
    for cp in [1.396, 5.144] {
        for bus in [33., 106., 170.] {
            for i in [0., -10., 10.] {
                for at in [0., 10., 60.] {
                    let s = Start {
                        l: 52.788,
                        r: 1.9835,
                        c: 0.50,
                        cb: 18.4,
                        i,
                        vc: 0.,
                        bus,
                        cp,
                    };
                    tests.push(("drive", s, 0., 0., Some(at), 10.));
                }
            }
        }
    }
    for step in [5., 10.] {
        for i in [0., 10.] {
            let s = Start {
                l: 52.788,
                r: 1.9835,
                c: 0.50,
                cb: 18.4,
                i,
                vc: 0.,
                bus: 106.,
                cp: 1.396,
            };
            tests.push(("step", s, 0., 0., Some(10.), step));
        }
    }
    let mut stats = [[0; 4]; 6];
    let mut delta = vec![];
    for (label, s, pre, esl, fault, step) in tests {
        let t = run(s, pre, esl, fault, step);
        let a = pulse(&t, lo, 0.);
        let b = pulse(&t, lo, 4.);
        let c = pulse(&t, hi, fault.unwrap_or(0.));
        let peak = t.iter().map(|r| r[3].abs()).fold(0., f64::max);
        let draw = t.iter().map(|r| r[2]).fold(0., f64::max);
        let late = t
            .iter()
            .filter(|r| r[0] >= 4.)
            .map(|r| r[1])
            .fold(0., f64::max);
        let f = |o: Option<f64>| o.map_or_else(|| "-".to_string(), |x| format!("{x:.3}"));
        out+=&format!("{label}\t{:.2}\t{:.3}\t{:.3}\t{:.3}\t{esl:.1}\t{pre:.1}\t{}\t{step:.0}\t{peak:.3}\t{draw:.3}\t{late:.4}\t{}\t{}\n",s.bus,s.i,s.vc,s.cp,f(fault),f(a),f(c));
        if label == "step" {
            delta.push(c.unwrap());
            continue;
        }
        let k = if fault.is_some() {
            if peak < 64.55 {
                4
            } else {
                5
            }
        } else if pre == 0. {
            0
        } else if esl == 0. {
            1
        } else if esl < 1. {
            2
        } else {
            3
        };
        for (x, n) in stats[k]
            .iter_mut()
            .zip([true, a.is_some(), b.is_some(), c.is_some()])
        {
            *x += usize::from(n);
        }
    }
    for (k, row) in [
        "off, rested",
        "off, preloaded",
        "off, 0.5 nH",
        "off, 2 nH",
        "driven, peak below 64.55 A",
        "driven, higher peak",
    ]
    .iter()
    .zip(stats)
    {
        println!(
            "{k}: {} cases, {} low trips, {} low trips from 4 us, {} high trips.",
            row[0], row[1], row[2], row[3]
        );
    }
    assert_eq!(stats[0], [12, 0, 0, 0]);
    assert_eq!(stats[1], [12, 12, 0, 12]);
    assert_eq!(stats[3][2], 10);
    assert_eq!(stats[4], [54, 52, 52, 52]);
    let dt = (delta[0] - delta[2]).abs().max((delta[1] - delta[3]).abs());
    println!("5 vs 10 ns step, two 106 V driven cases: high threshold first crossing differs by at most {dt:.3} us.");
    assert!(dt < 0.05 && stats[4][0] + stats[5][0] == 54);
    fs::write("events.tsv", out).unwrap();
}
