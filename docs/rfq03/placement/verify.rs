// Independent lower bounds in the R8 board frame, plus CAD regression checks.
use std::{collections::BTreeMap, env, fs};

type Bounds = [f64; 6];
type Bodies<'a> = BTreeMap<&'a str, Bounds>;

fn num(s: &str) -> f64 {
    let v: f64 = s.parse().unwrap();
    assert!(v.is_finite());
    v
}

fn gap(a: Bounds, b: Bounds) -> f64 {
    (0..3)
        .map(|i| (a[i] - b[i + 3]).max(b[i] - a[i + 3]).max(0.).powi(2))
        .sum::<f64>()
        .sqrt()
}

fn sweep(b: Bounds, w: f64, e: f64) -> Bounds {
    let (x, y) = ((b[0] + b[3]) / 2., (b[1] + b[4]) / 2.);
    let z = 1.51 + 9.8;
    [
        x - w / 2. - e,
        y - 2.85 - e,
        z - 7.75 - e,
        x + w / 2. + e,
        y + 2.85 + e,
        z + 30. + e,
    ]
}

fn limits<'a>(bodies: &Bodies<'a>, reference: &str, query: Bounds) -> (f64, &'a str) {
    bodies
        .iter()
        .filter(|(r, _)| **r != reference)
        .map(|(r, b)| (gap(query, *b), *r))
        .min_by(|a, b| a.partial_cmp(b).unwrap())
        .unwrap()
}

fn get(data: &str, r: &str, key: &str) -> f64 {
    let values: Vec<_> = data
        .lines()
        .map(|s| s.split('\t').collect::<Vec<_>>())
        .filter(|f| f[0] == r && f[1] == key)
        .map(|f| num(f[2]))
        .collect();
    assert_eq!(values.len(), 1, "{r} {key}");
    values[0]
}

fn check(fit: &str, leads: &str) {
    let old = include_str!("../trunk/trial.tsv");
    for r in ["J3", "J9", "J10", "J12", "J14", "J15"] {
        let a = get(old, r, "header");
        let b = get(fit, r, "shifted");
        assert!(a < 8. && b >= 8. && (b - a - 2.5).abs() < 1e-5);
    }
    for r in ["BOARD", "J13"] {
        assert!(get(fit, r, "shifted") >= 8.);
    }
    for id in ["-164_18", "-164_80", "-65_18", "-75_86", "26_74", "34_18"] {
        let n = format!("electronics_controller_snap_support_{id}");
        for k in ["stock_mm3", "new_interference_mm3", "pcb_interference_mm3"] {
            assert!(get(fit, &n, k).abs() < 1e-6);
        }
        assert!(get(fit, &n, "old_interference_mm3") > 12.);
        assert!(get(fit, &n, "lip_gap") > 2.);
    }
    assert_eq!(fit.lines().filter(|l| l.contains("\tunder_1\t")).count(), 2);
    assert_eq!(get(fit, "J13", "under_1"), 0.);
    assert_eq!(get(fit, "U4", "under_1"), 0.055);
    assert!((get(leads, "J3", "datum_delta") - 0.049125).abs() < 1e-6);
    assert!(get(leads, "J3", "centered_other") >= 1.);
    assert_eq!(get(leads, "Pairs", "count"), 178.);
    for r in ["J3", "J9", "J12", "J14", "J15"] {
        assert!(get(leads, r, "wire_nonmate") >= 1.);
        for k in ["wire_power", "plug_power"] {
            assert!(get(leads, r, k) >= 8.);
        }
        for k in ["wire_other", "plug_other", "trial_neighbor"] {
            match (r, k) {
                ("J3", "plug_other") => {
                    assert_eq!(get(leads, r, k), 0.995);
                    assert!(leads.contains("J3\tplug_other\t0.995000\tR8.D2\n"))
                }
                ("J14", "wire_other") => {
                    assert_eq!(get(leads, r, k), 0.98356);
                    assert!(leads.contains("J14\twire_other\t0.983560\tR8.J14\n"))
                }
                _ => assert!(get(leads, r, k) >= 1., "{r} {k}"),
            }
        }
        assert!(get(leads, &format!("Plug{}", &r[1..]), "trial_neighbor") >= 1.);
    }
}

fn main() {
    let input = fs::read_to_string(env::args().nth(1).unwrap()).unwrap();
    let mut a = Bodies::new();
    for row in input.lines().filter(|s| s.starts_with("r8\t")) {
        let f: Vec<_> = row.split('\t').collect();
        let bbox = [3, 4, 7, 5, 6, 8].map(|i| num(f[i]));
        assert!((0..3).all(|i| bbox[i + 3] > bbox[i]));
        assert!(a.insert(f[1], bbox).is_none());
    }
    assert_eq!(a.len(), 343);
    let mut b = a.clone();
    for row in include_str!("positions.tsv").lines().skip(1) {
        let f: Vec<_> = row.split('\t').collect();
        let d = [num(f[3]) - num(f[1]), num(f[2]) - num(f[4]), 0.];
        let v = b.get_mut(f[0]).unwrap();
        for (i, x) in v.iter_mut().enumerate() {
            *x += d[i % 3];
        }
    }
    let fit = include_str!("fit.tsv");
    check(fit, include_str!("leads.tsv"));
    println!("ref\tcase\toriginal_mm\toriginal_neighbor\ttrial_mm\ttrial_neighbor");
    let compare = |r: &str, k: &str, old: Bounds, new: Bounds| {
        let (u, s) = limits(&a, r, old);
        let (v, t) = limits(&b, r, new);
        assert!(v >= 1., "{r} {k} {v} {t}");
        if r.starts_with('J') {
            assert!(get(fit, r, k) + 2e-6 >= v);
            let key = match k {
                "seat" => "header",
                "lift" => "plug_lift",
                _ => "plug_lift_plus_0.5",
            };
            let prior = include_str!("../trunk/plugs.tsv")
                .lines()
                .find(|l| l.starts_with(&format!("{r}\t{key}\t")))
                .unwrap();
            assert!((u - num(prior.split('\t').nth(3).unwrap())).abs() < 1e-6);
        }
        println!("{r}\t{k}\t{u:.6}\t{s}\t{v:.6}\t{t}");
    };
    for r in ["C43", "C44", "U36"] {
        compare(r, "component", a[r], b[r]);
    }
    for (r, w) in [
        ("J3", 12.3),
        ("J9", 12.3),
        ("J10", 9.8),
        ("J12", 9.8),
        ("J15", 14.8),
    ] {
        compare(r, "seat", a[r], b[r]);
        for (k, e) in [("lift", 0.), ("expanded", 0.5)] {
            let q = sweep(a[r], w, e);
            compare(r, k, q, q);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    const FIT: &str = include_str!("fit.tsv");
    const LEADS: &str = include_str!("leads.tsv");
    #[test]
    fn reject_bad_evidence() {
        check(FIT, LEADS);
        for (from, to) in [
            ("9.575875", "7.075875"),
            ("stock_mm3\t0.", "stock_mm3\t1."),
            ("new_interference_mm3\t0.", "new_interference_mm3\t1."),
            ("J13\tunder_1", "lost\tunder_1"),
            ("0.055000", "NaN"),
        ] {
            assert!(std::panic::catch_unwind(|| check(&FIT.replacen(from, to, 1), LEADS)).is_err());
        }
        for key in ["wire_power", "plug_power", "trial_neighbor"] {
            assert!(
                std::panic::catch_unwind(|| check(FIT, &LEADS.replacen(key, "lost", 1))).is_err()
            );
        }
    }
    #[test]
    fn touching_and_diagonal() {
        let a = [0., 0., 0., 1., 2., 3.];
        assert_eq!(gap(a, [1., 2., 3., 2., 3., 4.]), 0.);
        assert_eq!(gap(a, [4., 6., 3., 5., 7., 4.]), 5.);
    }
}
