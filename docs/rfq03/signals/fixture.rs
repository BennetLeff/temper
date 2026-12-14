// Disconnected J3 probe only. Exact nano-ohms. Estimates use four times
// that scale so the six-pair inverse never rounds toward an acceptance.
pub const SCALE: i128 = 1_000_000_000;
pub fn decimal(s: &str) -> Result<i128, String> {
    let (a, b) = s.split_once('.').unwrap_or((s, ""));
    if !(1..=9).contains(&a.len())
        || b.len() > 9
        || s.ends_with('.')
        || !a.bytes().chain(b.bytes()).all(|x| x.is_ascii_digit())
    {
        return Err(
            "expected plain unsigned decimal ohms, 1–9 whole and up to 9 fractional digits".into(),
        );
    }
    // Inputs have at most 18 significant digits. All intermediates, including
    // signed pair differences and interval comparisons, fit comfortably in i128.
    let n = a.parse::<i128>().unwrap() * SCALE
        + b.parse::<i128>().unwrap_or(0) * 10_i128.pow(9 - b.len() as u32);
    if n == 0 {
        return Err("zero ohms or uncertainty".into());
    }
    Ok(n)
}
pub fn limits() -> (i128, i128) {
    (
        decimal(env!("PAN_LOW")).unwrap(),
        decimal(env!("PAN_HIGH")).unwrap(),
    )
}
#[derive(Debug)]
pub struct Probe<'a> {
    pub id: &'a str,
    pub estimates4: [i128; 5],
    pub uncertainty: i128,
}
pub fn inspect(text: &str) -> Result<Probe<'_>, String> {
    let mut rows = text.lines();
    if rows.next() != Some("id,uncertainty,min_element,max_element,R12,R13,R14,R23,R24,R34") {
        return Err("expected the six-pair header".into());
    }
    let mut fields = rows.next().ok_or("missing record")?.split(',');
    let id = fields.next().unwrap_or("");
    if rows.next().is_some()
        || id.is_empty()
        || id.trim() != id
        || id.chars().any(|c| c.is_control() || c == '"')
    {
        return Err(
            "expected one identified probe without quoting, padding or control characters".into(),
        );
    }
    let [u, lo, hi, ab, ac, ad, bc, bd, cd]: [i128; 9] = fields
        .map(decimal)
        .collect::<Result<Vec<_>, _>>()?
        .try_into()
        .map_err(|_| "expected nine numeric fields")?;
    let (low, high) = limits();
    if lo >= hi || lo <= low || hi >= high {
        return Err("external element band must lie inside R8 pan conversion limits".into());
    }
    if (ac + bd - ad - bc).abs() > 4 * u {
        return Err("inconsistent cross-pair sums".into());
    }
    let ab_diff2 = ac + ad - bc - bd;
    let cd_diff2 = ac + bc - ad - bd;
    let estimates4 = [
        2 * ab + ab_diff2,
        2 * ab - ab_diff2,
        2 * cd + cd_diff2,
        2 * cd - cd_diff2,
        ac + ad + bc + bd - 2 * (ab + cd),
    ];
    for (i, v) in estimates4.iter().enumerate() {
        let (min, max, err) = if i == 4 {
            (lo, hi, 8 * u)
        } else {
            (1_620_000_000, 1_980_000_000, 6 * u)
        };
        if *v - err < 4 * min || *v + err > 4 * max {
            return Err(format!(
                "index {} outside band after uncertainty: {:.9} +/- {:.9} ohm",
                i + 1,
                *v as f64 / (4 * SCALE) as f64,
                err as f64 / (4 * SCALE) as f64
            ));
        }
    }
    Ok(Probe {
        id,
        estimates4,
        uncertainty: u,
    })
}
#[cfg(test)]
mod tests {
    use super::*;
    const GOOD: &str = include_str!("synthetic.csv");
    #[test]
    fn asymmetric() {
        let p = inspect(GOOD).unwrap();
        assert_eq!(
            p.estimates4,
            [6800000000, 7200000000, 7400000000, 7600000000, 438920000000]
        );
    }
    #[test]
    fn adverse_errors() {
        // Forward circuit generator, in milliohms. Perturb all six instrument
        // readings together, including common-mode, opposite and asymmetric errors.
        let leads = [1700, 1800, 1850, 1900];
        let element = 109730;
        for mask in 0..729 {
            let mut k = mask;
            let mut csv=String::from("id,uncertainty,min_element,max_element,R12,R13,R14,R23,R24,R34\nA,0.01,109.60,109.90");
            for (i, j) in [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)] {
                let val = leads[i]
                    + leads[j]
                    + if i / 2 == j / 2 { 0 } else { element }
                    + (k % 3 - 1) * 10;
                k /= 3;
                csv += &format!(",{}.{:03}", val / 1000, val % 1000);
            }
            let result = inspect(&csv).unwrap();
            for (i, r) in result.estimates4.iter().enumerate() {
                let truth = if i == 4 { element } else { leads[i] };
                let bound = if i == 4 { 8 } else { 6 };
                assert!((*r - i128::from(truth) * 4_000_000).abs() <= bound * result.uncertainty);
            }
        }
    }
    #[test]
    fn exact_boundaries() {
        assert!(inspect(&GOOD.replace("109.90", "109.75")).is_ok());
        assert!(inspect(&GOOD.replace("109.90", "109.749999999")).is_err());
        assert!(inspect(&GOOD.replace("113.28", "113.32")).is_ok());
        assert!(inspect(&GOOD.replace("113.28", "113.320000001")).is_err());
    }
    #[test]
    fn bad_probe() {
        for altered in [
            GOOD.replace("3.50", "0.05"),
            GOOD.replace("3.75", "open"),
            GOOD.replace("113.28", "NaN"),
            GOOD.replace("113.28", "113.70"),
            GOOD.replace("109.90", "109.74"),
            GOOD.replace("0.01", "0.10"),
            GOOD.replace("SYNTHETIC", ""),
            GOOD.replace("SYNTHETIC", " synthetic "),
            GOOD.replace("R13", "R31"),
            GOOD.replace("113.33", "1e340"),
            GOOD.replace("109.90", "1e308"),
            GOOD.replace("109.90", "109.7499999999999999999"),
            GOOD.replace("0.01", "1e-300"),
            GOOD.replace(
                "109.60,109.90,3.50,113.28,113.33,113.38,113.43",
                "0.01,0.10,3.50,3.60,3.65,3.70,3.75",
            ),
            GOOD.replace(
                "109.60,109.90,3.50,113.28,113.33,113.38,113.43",
                "999999,1000001,3.50,1000003.55,1000003.60,1000003.65,1000003.70",
            ),
            GOOD.repeat(2),
        ] {
            assert_ne!(altered, GOOD);
            assert!(inspect(&altered).is_err(), "{altered}");
        }
    }
    fn record(pair_milliohms: [i32; 6]) -> String {
        let mut csv = String::from(
            "id,uncertainty,min_element,max_element,R12,R13,R14,R23,R24,R34\nZ,0.01,109.60,109.90",
        );
        for m in pair_milliohms {
            csv += &format!(",{}.{:03}", m / 1000, m % 1000);
        }
        csv
    }
    #[test]
    fn pin_equivalence_classes() {
        let leads = [1700, 1800, 1850, 1900];
        let mut counts = [0, 0];
        for a in 0..4 {
            for b in 0..4 {
                for c in 0..4 {
                    for d in 0..4 {
                        let mut order = [a, b, c, d];
                        order.sort();
                        if order != [0, 1, 2, 3] {
                            continue;
                        }
                        let pairs = [(a, b), (a, c), (a, d), (b, c), (b, d), (c, d)];
                        let trial = record(pairs.map(|(i, j)| {
                            leads[i] + leads[j] + if i / 2 == j / 2 { 0 } else { 109730 }
                        }));
                        let ok = inspect(&trial).is_ok();
                        assert_eq!(ok, a / 2 == b / 2 && c / 2 == d / 2);
                        counts[usize::from(ok)] += 1;
                    }
                }
            }
        }
        assert_eq!(counts, [16, 8]);
    }
    #[test]
    fn same_end_bridge_can_match_healthy_values() {
        // 1.8 ohm wires A and B with a bridge at the instrument end.
        // R_AB = bridge || 3.6. Each path from A or B to the element is
        // 1.8 || (bridge + 1.8). All numbers below use milliohms.
        let read = |bridge: i32| {
            let ab = bridge * 3600 / (bridge + 3600);
            let cross = 1800 * (bridge + 1800) / (bridge + 3600) + 109730 + 1800;
            record([ab, cross, cross, cross, cross, 3600])
        };
        let bridged = read(50400);
        assert_eq!(
            bridged,
            record([3360, 113270, 113270, 113270, 113270, 3600])
        );
        let probe = inspect(&bridged).unwrap();
        assert_eq!(
            probe.estimates4,
            [6720000000, 6720000000, 7200000000, 7200000000, 439160000000]
        );
        assert!(inspect(&read(50)).is_err());
        // 7 kΩ parallel to a 109.73 Ω element, rounded to the nearest milliohm.
        let shunted = ((109730_i64 * 7000000 + 7109730 / 2) / 7109730) as i32;
        let x = shunted + 3600;
        assert!(inspect(&record([3600, x, x, x, x, 3600])).is_err());
    }
}
