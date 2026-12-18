// Reproducing any of the existing holds is a successful test, never release.
use std::collections::BTreeMap;
const TRIAL: &str = include_str!("trial.tsv");
fn audit(data: &str) -> bool {
    let mut values = BTreeMap::new();
    let (mut headers, mut bores, mut power, mut gaps) = (0, 0, 0, 0);
    for line in data.lines() {
        let v = line.split('\t').collect::<Vec<_>>();
        if v.len() != 4 || v[3].is_empty() {
            return false;
        }
        let (name, key, part) = (v[0], v[1], v[3]);
        let Ok(d) = v[2].parse::<f64>() else {
            return false;
        };
        if !d.is_finite() || values.insert((name, key, part), d).is_some() {
            return false;
        }
        let slab = part == "electronics_native21_board";
        let ok = match key {
            "header" => {
                headers += 1;
                slab && (7.0..8.).contains(&d)
            }
            "power" => {
                power += 1;
                match name {
                    "I5" | "InlineOld" => d < 8. && part == "electronics_inlet_EMI_module_ENVELOPE",
                    "Plug3" | "Plug12" => slab && d < 8.,
                    _ => d >= 8.,
                }
            }
            "obstacle" if name == "Plug3" => part == "R8.C43" && (0.0..1.).contains(&d),
            "obstacle" => d >= 1.,
            "new_gap" => {
                gaps += 1;
                d >= 1.
            }
            "bore" => {
                bores += 1;
                d >= 0.30
            }
            "bend" => {
                d >= 3.
                    * match name {
                        "J3" => 3.6,
                        "J12" => 3.2,
                        "Pigtail" | "Direct" => 4.5,
                        _ => return false,
                    }
            }
            "extra" => d >= 150.,
            "old_post" => d < 0.,
            "slot" if name == "Tight" => d < 1.,
            "slot" | "foot" => d >= 1.,
            "seat" => d > 0. && part == "R8.BOARD",
            "lead" => d >= 4.,
            "count" => d == 207.,
            "post" => d == 0.,
            "length" => d > 0.,
            _ => false,
        };
        if !ok {
            return false;
        }
    }
    let get = |name: &str, key: &str, part: &str| {
        values.get(&(name, key, part)).copied().unwrap_or(f64::NAN)
    };
    let l = get("Pigtail", "length", "analytic");
    let delta = l - get("Direct", "length", "analytic") - get("Loop", "extra", "same_endpoints");
    values.len() == 146
        && (headers, bores, power, gaps) == (6, 3, 24, 21)
        && delta.abs() <= 0.00002
        && get("Jacket", "length", "analytic") == 67.
        && (0..=12).all(|stroke| {
            let n = format!("Travel{stroke}");
            get(&n, "length", "analytic") == l
                && get(&n, "lead", "straight_after_tail") == f64::from(16 - stroke)
                && get(&n, "slot", "Keeper") >= 1.
                && get(&n, "foot", "Foot") >= 1.
        })
}
fn main() {
    assert!(audit(TRIAL));
    let single = 0.040 * 25.4;
    let ideal = 3. * single;
    let pairs = 2. * single * (1. + 2. / 3_f64.sqrt());
    assert!(ideal < 3.4 && pairs > 3.4 && pairs < 4.5);
    println!("146 records, 207 pairs, 13 poses. Wire packing {ideal:.3} / {pairs:.3} mm. Connector holds reproduced.");
}
#[test]
fn replay() {
    main();
}
#[test]
fn adverse() {
    for (from, to) in [
        ("12.75000", "7.99000"),
        ("1.75000", "0.99000"),
        ("0.35000", "0.10000"),
        ("172.35320", "149.99999"),
        ("7.07588", "8.07588"),
        ("0.87500", "1.87500"),
        ("14.00000", "12.00000"),
        ("67.00000", "NaN"),
        ("207.00000", "206.00000"),
        ("length\t403.56323", "length\t402.56323"),
    ] {
        assert!(TRIAL.contains(from));
        assert!(
            !audit(&TRIAL.replacen(&format!("\t{from}\t"), &format!("\t{to}\t"), 1)),
            "{from}"
        );
    }
    assert!(!audit(&format!(
        "{TRIAL}{}\n",
        TRIAL.lines().next().unwrap()
    )));
    for i in 0..TRIAL.lines().count() {
        let mut rows: Vec<_> = TRIAL.lines().collect();
        rows.remove(i);
        assert!(!audit(&rows.join("\n")));
    }
}
