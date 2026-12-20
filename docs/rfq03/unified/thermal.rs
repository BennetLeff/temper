// MPM-30-24 PCB, horizontal, 120 VAC 60 Hz. Data and applicability in thermal.md.
// U806's PS2 demand is a scenario input. Never use its MPM-20 margins here.
const LOADS: &str = include_str!("../shutdown/loads.tsv");
const RATED_W: f64 = 24.0 * 1.3;
const RESERVE: f64 = 0.10;
const SHIFT_C: f64 = (3000.0 - 2000.0) * 3.5 / 1000.0;

fn fraction(chart_c: f64) -> Option<f64> {
    // Left-hand load at the upper endpoint. No extrapolation.
    match chart_c {
        -40.0..=60.0 => Some(1.0),
        60.0..=70.0 => Some(1.0 - (chart_c - 60.0) * 0.02),
        70.0..=80.0 => Some(0.80 - (chart_c - 70.0) * 0.03),
        80.0..=85.0 => Some(0.50 - (chart_c - 80.0) * 0.02),
        _ => None,
    }
}

fn main() {
    for (t, pct) in [
        (-40., 100.),
        (60., 100.),
        (70., 80.),
        (80., 50.),
        (85., 40.),
    ] {
        assert!((100. * fraction(t).unwrap() - pct).abs() < 1e-10);
    }
    assert!(fraction(-40.01).is_none() && fraction(81.51 + SHIFT_C).is_none());

    let mut rows = LOADS.lines();
    let header: Vec<_> = rows.next().unwrap().split('\t').collect();
    assert_eq!(&header[..2], &["case", "kHz"]);
    let column = |s| header.iter().position(|&h| h == s).unwrap();
    let mut cases = std::collections::BTreeMap::new();
    for row in rows {
        let f: Vec<_> = row.split('\t').collect();
        assert_eq!(f.len(), header.len());
        let watts: f64 = f[column("PS2_W")].parse().unwrap();
        let need: f64 = f[column("MPM30_min_fraction")].parse().unwrap();
        assert!(watts > 0. && (watts / (RATED_W * (1. - RESERVE)) - need).abs() < 0.00006);
        let khz: u32 = f[1].parse().unwrap();
        assert!(cases.insert((f[0], khz), watts).is_none());
    }
    assert_eq!(cases.len(), 20);
    println!("MPM-30-24 horizontal, 120 VAC 60 Hz, 3000 m, fanless. Chart estimate only.");
    println!("local_C chart_C load_pct gross_W reserved_W");
    let budget = |air: f64| RATED_W * fraction(air + SHIFT_C).unwrap() * (1. - RESERVE);
    for air in [56.5, 66.5, 76., 76.5, 81., 81.5] {
        let t = air + SHIFT_C;
        let f = fraction(t).unwrap();
        println!(
            "{air:.1} {t:.1} {:.1} {:.4} {:.4}",
            f * 100.,
            RATED_W * f,
            budget(air)
        );
    }
    println!("U806 case kHz demand_W margin_76C_W margin_81.5C_W");
    for (&(name, khz), &w) in &cases {
        assert!(budget(76.) > w);
        assert_eq!(budget(81.5) < w, (name, khz) == ("lower_eff", 80));
        if khz >= 60 {
            println!(
                "{name} {khz} {w:.4} {:+.4} {:+.4}",
                budget(76.) - w,
                budget(81.5) - w
            );
        }
    }
    println!("20 demands screened. Above 81.5 C local exceeds the chart at 3000 m.");
}
