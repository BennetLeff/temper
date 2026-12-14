// Disconnected J3 probe only. Six two-terminal resistances, ohms.
// No inferred limit replaces the independent element/reference band.
pub fn inspect(text: &str) -> Result<([f64; 5], f64), String> {
    let mut rows = text.lines();
    if rows.next() != Some("id,uncertainty,min_element,max_element,R12,R13,R14,R23,R24,R34") {
        return Err("expected the six-pair header".into());
    }
    let mut fields = rows.next().ok_or("missing record")?.split(',');
    if rows.next().is_some() || fields.next().unwrap_or("").trim().is_empty() {
        return Err("expected one identified probe".into());
    }
    let numbers = fields
        .map(|v| {
            v.parse::<f64>()
                .ok()
                .filter(|x| x.is_finite() && *x > 0.)
                .ok_or("expected finite positive ohms")
        })
        .collect::<Result<Vec<_>, _>>()?;
    let [u, lo, hi, ab, ac, ad, bc, bd, cd]: [f64; 9] = numbers
        .try_into()
        .map_err(|_| "expected nine numeric fields")?;
    if lo >= hi {
        return Err("invalid external element band".into());
    }
    if (ac + bd - ad - bc).abs() > 4. * u {
        return Err("inconsistent cross-pair sums".into());
    }
    let a_minus_b = (ac + ad - bc - bd) / 2.;
    let c_minus_d = (ac + bc - ad - bd) / 2.;
    let x = (ac + ad + bc + bd) / 4. - (ab + cd) / 2.;
    let estimates = [
        (ab + a_minus_b) / 2.,
        (ab - a_minus_b) / 2.,
        (cd + c_minus_d) / 2.,
        (cd - c_minus_d) / 2.,
        x,
    ];
    for (i, v) in estimates.iter().enumerate() {
        let (min, max, err) = if i == 4 {
            (lo, hi, 2. * u)
        } else {
            (1.62, 1.98, 1.5 * u)
        };
        if !v.is_finite() || *v - err < min || *v + err > max {
            return Err(format!(
                "index {} outside band after uncertainty: {v:.5} +/- {err:.5}, [{min}, {max}]",
                i + 1
            ));
        }
    }
    Ok((estimates, u))
}
#[cfg(test)]
mod tests {
    use super::*;
    const GOOD: &str = include_str!("synthetic.csv");
    #[test]
    fn asymmetric() {
        for (r, expected) in inspect(GOOD)
            .unwrap()
            .0
            .iter()
            .zip([1.7, 1.8, 1.85, 1.9, 109.73])
        {
            assert!((*r - expected).abs() < 1e-9);
        }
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
            GOOD.replace("R13", "R31"),
            GOOD.replace("113.33", "1e340"),
            GOOD.repeat(2),
        ] {
            assert_ne!(altered, GOOD);
            assert!(inspect(&altered).is_err(), "{altered}");
        }
    }
}
