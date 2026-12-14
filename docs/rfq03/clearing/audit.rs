//! Offline arithmetic checks for one archived s57 population.
use std::{collections::BTreeMap, f64::consts::PI, fs};
type Row<'a> = Vec<&'a str>;

fn n(x: &str) -> f64 {
    x.parse().unwrap()
}
fn one<'a>(rows: &'a [Row], tag: &str, key: &str) -> &'a Row<'a> {
    let mut found = rows.iter().filter(|r| r[0] == tag && r[1] == key);
    let row = found.next().expect("missing record");
    assert!(found.next().is_none(), "duplicate record");
    row
}
fn near(x: f64, y: f64, e: f64) {
    assert!((x - y).abs() < e, "expected {y}, got {x}")
}

// Project Onderdonk model, adiabatic and uniform, at 105 C.
fn budget(area: f64) -> f64 {
    (area / 0.0005067075).powi(2) * ((234.0_f64 + 1083.0) / (234.0 + 105.0)).log10() / 33.0
}
fn barrel(drill: f64) -> f64 {
    PI * 0.020 * (drill + 0.020)
}

fn vias(rows: &[Row], pad: &str, net: &str) {
    let p = one(rows, "PAD", pad);
    assert_eq!((p[2], p[5]), (net, "F.Cu"));
    // The two archived programs use different distance origins.
    let mut land = BTreeMap::new();
    let mut drills = BTreeMap::new();
    assert_eq!(p.len(), 14);
    for (v, (sx, sy)) in p[6..]
        .chunks_exact(2)
        .zip([(1., 1.), (-1., 1.), (-1., -1.), (1., -1.)])
    {
        near(n(v[0]), n(p[3]) + sx * 1.7, 1e-6);
        near(n(v[1]), n(p[4]) + sy * 0.9, 1e-6);
    }
    for r in rows.iter().filter(|r| r[0] == "VIA" && r[1] == net) {
        let dx = (n(r[2]) - n(p[3])).abs();
        let dy = (n(r[3]) - n(p[4])).abs();
        if (dx - 1.7).max(0.).hypot((dy - 0.9).max(0.)) < 6.0 {
            land.insert((r[2], r[3]), n(r[4]));
        }
        if dx.hypot(dy) <= 6.0 {
            let d = n(r[4]);
            assert!(d == 0.30 || d == 0.50, "unexpected drill");
            if let Some(old) = drills.insert((r[2], r[3]), d) {
                assert_eq!(old, d);
            }
        }
    }
    let f = one(rows, "FIELD", net);
    let count = drills.len();
    assert_eq!(count, f[2].parse::<usize>().unwrap(), "via count");
    let area: f64 = drills.values().copied().map(barrel).sum();
    let total = budget(area);
    let n_land = land.len();
    assert_eq!(n_land, f[5].parse::<usize>().unwrap(), "via land count");
    let uniform = budget(n_land as f64 * barrel(0.3));
    near(total, n(f[3]), 0.05);
    near(uniform, n(f[4]), 1e-6);
    let largest = drills.values().copied().fold(0.0, f64::max);
    println!("{pad} {net} | land {n_land} × 0.30 mm {uniform:.1} | centre {count} actual drills {total:.1} | omit one {largest:.2} mm contributor {:.1} A²s",budget(area-barrel(largest)));
}

fn main() {
    let input = fs::read_to_string("records.tsv").unwrap();
    let rows: Vec<Row> = input.lines().map(|s| s.split('\t').collect()).collect();
    let extraction = one(&rows, "ARCHIVE", "9017");
    assert_eq!(extraction[2], "10.0.4");
    println!(
        "KiCad {} | {} archived primitives reproduced",
        extraction[2], extraction[1]
    );
    let mut bom = BTreeMap::new();
    let mut cpl = BTreeMap::new();
    for r in &rows {
        match r[0] {
            "BOM" => assert!(bom.insert(r[1], r[2]).is_none()),
            "CPL" => assert!(cpl.insert(r[1], r[2]).is_none()),
            _ => (),
        }
    }
    assert_eq!((bom.len(), cpl.len()), (371, 374), "population count");
    let extra: Vec<_> = cpl
        .keys()
        .copied()
        .filter(|k| !bom.contains_key(k))
        .collect();
    assert_eq!(extra, ["BR1", "F1", "RV1"], "DNP set");
    assert_eq!(bom["F2"], "3403.0279.23");
    for r in ["Q2", "Q3", "Q5", "Q6"] {
        assert_eq!(bom[r], "IPW65R018CFD7");
    }
    println!(
        "Historical s57 | 371 BOM references, 374 placements | BR1, F1 and RV1 absent from the BOM"
    );
    let min = one(&rows, "MIN", "1710.0");
    let clears = n(min[1]);
    // Each of these seven specific paths has one result. Two others need vias.
    let paths = [
        ("bus_p", "BR1.1", "Q2.2", "In2.Cu"),
        ("bus_p", "BR1.1", "Q5.2", "In2.Cu"),
        ("sw_a", "Q2.3", "Q3.2", "B.Cu"),
        ("sw_b", "Q5.3", "Q6.2", "B.Cu"),
        ("leg_ret", "Q3.3", "R5.1", "-"),
        ("leg_ret", "Q6.3", "R5.1", "F.Cu"),
        ("hv_ret", "R5.4", "BR1.4", "-"),
        ("l_filt", "L1.4", "BR1.2", "B.Cu"),
        ("n_filt", "L1.3", "BR1.3", "F.Cu"),
    ];
    assert_eq!(rows.iter().filter(|r| r[0] == "SEG").count(), paths.len());
    assert_eq!(rows.iter().filter(|r| r[0] == "NECK").count(), 7);
    let mut worst = f64::INFINITY;
    for (net, a, b, layer) in paths {
        let hop = layer == "-";
        assert!(
            rows.iter()
                .any(|r| r == &["SEG", net, a, b, if hop { "1" } else { "0" }]),
            "missing path {a} {b}"
        );
        if hop {
            continue;
        }
        let e = one(&rows, "NECK", b);
        assert_eq!(e[2], layer, "wrong layer");
        let t = n(one(&rows, "STACK", layer)[2]);
        // 14 halvings over radius 0..10 mm imply a 1.2207 µm diameter grid.
        // The 1 µm display bin uniquely identifies the tested lower grid point.
        let step = 20.0 / 16384.0;
        let width = (n(e[3]) / step).round() * step;
        near(width, n(e[3]), 0.0005000001);
        let val = budget(width * t);
        near(val, n(e[4]), 0.05);
        near(val / clears, n(e[5]), 0.0005);
        worst = worst.min(val);
        println!(
            "{net} {a} → {b} | {layer} | {:.3} × {t:.3} mm | {val:.1} A²s | {:.3} × 1710",
            width,
            val / clears
        );
    }
    near(worst / clears, n(min[2]), 0.0005);
    vias(&rows, "R5.1", "leg_ret");
    vias(&rows, "R5.4", "hv_ret");
    let g = one(&rows, "G4", "1089.3");
    near(n(min[2]) * clears, n(g[1]), 0.05);
    println!(
        "Direct minimum {worst:.4} A²s | matrix from rounded ratio {} A²s",
        g[1]
    );
    for (name, limit) in [("KLDR025.TXP", 1710.0), ("CCMR020.TXP", 918.0)] {
        let candidate = one(&rows, "C59", name);
        let matrix = one(&rows, "MATRIX", name);
        assert_eq!(n(candidate[2]), limit, "clearing basis");
        let ratio = worst / limit;
        let status = if ratio >= 1.0 { "PASS" } else { "FAIL" };
        near(ratio, n(matrix[2]), 0.005);
        assert_eq!((candidate[4], matrix[3]), (status, status), "G4 drift");
        println!("{name} | G4 only {status} | {ratio:.4} × {limit} A²s | break-even area {:.2}% of nominal",100.0/ratio.sqrt());
    }
    let m = one(&rows, "MELT", "55.8");
    let ccmr = one(&rows, "C59", "CCMR020.TXP");
    let rating = n(ccmr[2]);
    let synthetic = worst * 0.95_f64.powi(4) / rating;
    assert!(synthetic < 1. && worst > rating);
    println!(
        "CCMR020 | sensitivity only | 95% width and 95% thickness → {synthetic:.4} × {rating} A²s"
    );
    assert_eq!(m[4], ccmr[3], "carry basis");
    assert!(n(m[5]) < n(m[4]) && n(m[4]) < n(g[3]));
    assert_eq!(one(&rows, "MATRIX", "CCMR020.TXP")[5], "FAIL", "carry gate");
    println!(
        "CCMR020 | model carry {} A at 50 °C, {} A at 61 °C | G2 target {} A",
        m[4], m[5], g[3]
    );
    let target = 2.0 * n(g[2]);
    assert_eq!(n(m[3]), target);
    assert!(
        n(m[1]) < target && n(m[2]) > target,
        "estimate must straddle G5"
    );
    assert_eq!(
        one(&rows, "MATRIX", "CCMR020.TXP")[4],
        "UNKNOWN",
        "G5 isn't measured"
    );
    println!("CCMR020 | estimated melt {}–{} straddles {target} A²s | G5 unresolved | no power or release credit",m[1],m[2]);
}
