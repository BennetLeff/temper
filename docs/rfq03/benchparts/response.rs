//! Sensitivity checks only. Match the historical D33 loop grid before
//! evaluating the revised component values. No powered test assumptions.
use super::{write, Write};
use std::f64::consts::TAU;
fn loops(tag: &str, nominal: f64, top: f64, ov: f64, table: &mut String) -> f64 {
    let mut minimum = f64::INFINITY;
    let freqs: Vec<_> = (0..60000)
        .map(|i| 10f64.powf(8. * i as f64 / 59999.))
        .collect();
    for i in 0..128usize {
        let pick = |bit: usize, a: f64, b: f64| if i & (1 << bit) == 0 { a } else { b };
        let bulk = nominal * pick(6, 0.64, 1.44);
        let local = pick(5, 10., 24.);
        let r = pick(4, 0.67, 1.1);
        let gm = pick(3, 2., 8.);
        let pole1 = 159e-6 * pick(2, 0.5, 2.);
        let pole2 = 80e-9 * pick(1, 0.5, 2.);
        let n = pick(0, 1., 2.);
        let mut prev = None;
        let mut crossings = 0;
        for &hz in &freqs {
            let w = hz * TAU;
            let mut re = n / 4990. + 1. / (top + 10000.) + 1. / 14420. + 1. / ov + n / 10000.;
            let mut im = 0.;
            for (c_u, r_ohm, l_n) in [
                (bulk, r, 10.),
                (local, 0.04, 0.5),
                (local / 10., 0.1, 0.5),
                (0.32, 0.05, 0.1),
            ] {
                let x = w * l_n * 1e-9 - 1e6 / (w * c_u);
                let den = (r_ohm * r_ohm + x * x) / n;
                re += r_ohm / den;
                im -= x / den;
            }
            let p = w * pole1;
            let q = w * pole2;
            let above = (gm * 10000. / (top + 10000.)).powi(2)
                > (re * re + im * im) * (1. + p * p) * (1. + q * q);
            if let Some((last, f, a, b, real, imag)) = prev {
                if above != last {
                    let pm =
                        180. - (f64::atan(a) + f64::atan(b) + f64::atan2(imag, real)).to_degrees();
                    writeln!(table, "{tag}\t{i}\t{bulk:.1}\t{n}\t{f:.3}\t{pm:.6}").unwrap();
                    minimum = minimum.min(pm);
                    crossings += 1;
                }
            }
            prev = Some((above, hz, p, q, re, im));
        }
        assert!(crossings > 0);
    }
    minimum
}
pub fn screen() {
    let mut tab = String::from("Series\tD33_corner\tBulk_uF\tBanks\tUnity_Hz\tPhase_margin_deg\n");
    let original = loops("D33_control", 220., 6120., 17620., &mut tab);
    assert!(
        (original - 51.6176631666).abs() < 0.00001,
        "historical grid drift"
    );
    let old = loops("U876", 220., 6200., 17680., &mut tab);
    let rejected = loops("16SVPC100M", 100., 6200., 17680., &mut tab);
    assert!(rejected < 45., "repeat the 100 uF review");
    let new = loops("16SVPK220M", 220., 6200., 17680., &mut tab);
    println!("Loop minimum degrees D33 {original:.5}, U876 {old:.5}, 100u {rejected:.5}, revised {new:.5}");
    write("Loop.tsv", tab).unwrap();
    let mut t = String::from("Corner\tMeasure\tValue\tUnit\n");
    let mut add = |id: &str, what: &str, x: f64, unit: &str| {
        writeln!(t, "{id}\t{what}\t{x:.6}\t{unit}").unwrap()
    };
    for (id, n, span) in [("high", 1., 2.5 * (1. + 63.4 / 11.)), ("shared", 2., 17.)] {
        for adverse in [false, true] {
            let name = format!("{} {}", id, if adverse { "19V stress" } else { "nominal" });
            let (rail, hi, lo) = if adverse {
                (19., 1.01, 0.99)
            } else {
                (span, 1., 1.)
            };
            let up = n / (4.99 * lo);
            let down = (1. / 16.20 + 1. / 14.42 + 1. / 17.68 + n / 10.) / hi;
            let v = rail * up / (up + down);
            add(&name, "open shunt passive DC", v, "V");
            add(
                &name,
                "net extra current into split to reach 16 V",
                16. * down - (rail - 16.) * up,
                "mA",
            );
            assert!(v > 6.3 && v < 16.);
        }
    }
    for u in [64., 80., 100., 220.] {
        add(&format!("{u} uF"), "740 nC Q/C only", 740. / u, "mV");
    }
    for vin in [15., 15.9, 16., 17.] {
        for (part, vmin, extra) in [
            ("NCP hypothetical", 4.9, 0.0501),
            ("NCP hypothetical", 4.9, 0.3001),
            ("MIC sensitivity", 4.825, 0.7025),
            ("MIC sensitivity", 4.825, 2.0025),
        ] {
            let name = format!("{part} {vin} V {extra} mA overhead");
            let p = (vin - vmin) * 13.747 + vin * extra;
            add(&name, "Tj at 85 C 235 K/W", 85. + 0.235 * p, "degC");
        }
    }
    for v in [24., 26.4, 30.] {
        add(
            &format!("{v} V"),
            "3k3 at -1% ignoring LED drop",
            v * v / (3300. * 0.99),
            "W",
        );
    }
    for i in [22., 28.] {
        let p = i * i * 0.00101;
        add(&format!("R5 {i} Arms"), "initial +1% only", p, "W");
        add(&format!("R5 {i} Arms"), "margin at 90 C", 0.80 - p, "W");
    }
    write("Screen.tsv", t).unwrap();
    assert!(new >= 45., "phase hold");
}
