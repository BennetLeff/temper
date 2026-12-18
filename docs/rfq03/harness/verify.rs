//! Evidence tests only. Identity follows role and cavity, even when nets are shared.
use std::collections::{BTreeMap, BTreeSet};
use std::fs;

type Map = BTreeMap<String, String>;

fn conforms(expected: &Map, observed: &[(String, String)]) -> bool {
    let mut seen = BTreeSet::new();
    observed.len() == expected.len()
        && observed
            .iter()
            .all(|(id, dest)| seen.insert(id) && expected.get(id) == Some(dest))
}

fn expected(text: &str) -> Map {
    let mut plan = Map::new();
    let mut by_mpn: BTreeMap<&str, BTreeSet<&str>> = BTreeMap::new();
    let mut sensors = BTreeMap::new();
    let mut missing = vec![];
    for line in text.lines().skip(1) {
        let f = line.split('\t').collect::<Vec<_>>();
        assert_eq!(f.len(), 11);
        let dest = format!("{}.{}", f[0], f[2]);
        by_mpn.entry(f[1]).or_default().insert(f[0]);
        if f[10] == "absent" {
            missing.push(dest.clone());
        }
        if f[7] != "open" {
            assert!(sensors.insert(f[7], (dest.clone(), f[9], f[5])).is_none());
        }
        assert!(plan.insert(f[6].to_string(), dest).is_none());
    }
    let swaps: BTreeSet<Vec<_>> = by_mpn
        .into_values()
        .filter(|s| s.len() > 1)
        .map(|s| s.into_iter().collect())
        .collect();
    assert_eq!(
        swaps,
        BTreeSet::from([vec!["J1", "J2"], vec!["J10", "J12"], vec!["J3", "J9"]])
    );
    assert_eq!(missing, ["J14.1", "J14.2"]);
    assert_eq!(sensors.len(), 7);
    for (pin, dest, pair, net) in [
        ("1", "J3.1", "B", "rtd_force_p"),
        ("2", "J3.2", "A", "rtd_sense_p_ext"),
        ("3", "J12.1", "C", "RIM_SENSE"),
        ("4", "J3.4", "B", "rtd_force_n"),
        ("5", "J3.3", "A", "rtd_sense_n_ext"),
        ("6", "J12.2", "C", "selv_gnd"),
        ("—", "J12.3", "—", "selv_gnd"),
    ] {
        assert_eq!(sensors[pin], (dest.to_string(), pair, net));
    }
    assert_eq!(plan.len(), 25);
    assert_eq!(plan.values().collect::<BTreeSet<_>>().len(), 25);
    plan
}

fn mechanical(input: &str) {
    let mut table = BTreeMap::new();
    for line in input.lines().skip(1) {
        let f = line.split('\t').collect::<Vec<_>>();
        assert_eq!(f.len(), 4);
        let x = f[2].parse::<f64>().unwrap();
        assert!(x.is_finite() && !f[3].is_empty());
        assert!(table.insert((f[0], f[1]), x).is_none());
    }
    assert_eq!(table.len(), 79);
    let m = |a: &str, b: &str| table[&(a, b)];
    for h in ["J9", "J12", "J14", "J15"] {
        assert!(m(h, "classified") >= 8.0 && m(h, "obstacle") >= 1.0);
        assert!(m(h, "housing_to_classified") < 8.0);
        if h != "J15" {
            assert!(m(h, "bend") >= 3. * m(h, "diameter"));
        }
    }
    for h in ["J14", "J15"] {
        let reach = m(h, "tie_point") - 1.8 - m(h, "diameter") / 2.;
        assert!((reach - m(h, "free_end")).abs() < 1e-5);
        assert!(reach >= 8. && reach - 2. < 8. && m(h, "extra_2mm") < 8.);
    }
    assert!(m("J14", "bead_z54") < 8. && m("J14", "bead_z55") >= 8.);
    assert!(m("Direct", "sensor_lead") < 0. && m("J9", "sensor_lead") > 1.);
    assert!(m("J9", "before_entry") >= 1. && m("J9", "case") >= 1.);
    let packed = 1.5 * (1. + 2_f64.sqrt());
    assert!(2.9 < packed && packed < m("J9", "diameter"));
    for spot in ["Clip-75", "Clip-135"] {
        assert!(m(spot, "radial") >= 0.30 && m(spot, "block") > 1.);
    }
    for (tag, inch) in [("nominal", 0.222), ("max", 0.235)] {
        let t = |k: &str| m("Trunk", &format!("{tag}_{k}"));
        assert!((t("od") - inch * 25.4).abs() < 1e-6 && (t("radius") - 10. * t("od")).abs() < 1e-6);
        assert!(m("Trunk", "bend") < t("radius") && t("limited") < t("radius"));
        for support in ["165", "235", "250", "posts"] {
            assert!(t(support) < 0.);
        }
    }
}

fn main() {
    let fresh = fs::read_to_string("contacts.tsv").unwrap();
    let layout = fs::read_to_string("measurements.tsv").unwrap();
    let plan = expected(include_str!("contacts.tsv"));
    assert!(conforms(
        &plan,
        &expected(&fresh).into_iter().collect::<Vec<_>>()
    ));
    assert_eq!(fresh, include_str!("contacts.tsv"));
    mechanical(&layout);
    assert_eq!(layout, include_str!("measurements.tsv"));
    println!("25 board contacts, three interchangeable header pairs, 79 geometric checks. The trunk fails both diameter cases.");
}

#[cfg(test)]
mod tests {
    use super::*;
    fn permute(v: &mut [(String, String)], i: usize, plan: &Map) -> usize {
        if i == v.len() {
            let mut sample: Vec<_> = plan.clone().into_iter().collect();
            for (name, dest) in v.iter() {
                sample.iter_mut().find(|x| x.0 == *name).unwrap().1 = dest.clone();
            }
            if v.iter().all(|(name, dest)| plan[name] == *dest) {
                assert!(conforms(plan, &sample));
                return 0;
            }
            assert!(!conforms(plan, &sample));
            return 1;
        }
        let mut sum = 0;
        for j in i..v.len() {
            let tmp = v[i].1.clone();
            v[i].1 = v[j].1.clone();
            v[j].1 = tmp;
            sum += permute(v, i + 1, plan);
            let tmp = v[i].1.clone();
            v[i].1 = v[j].1.clone();
            v[j].1 = tmp;
        }
        sum
    }
    #[test]
    fn orders() {
        let plan = expected(include_str!("contacts.tsv"));
        let mut wrong = 0;
        for h in ["J1.", "J2.", "J3.", "J9.", "J10.", "J12.", "J14.", "J15."] {
            let mut v: Vec<_> = plan
                .clone()
                .into_iter()
                .filter(|(_, d)| d.starts_with(h))
                .collect();
            wrong += permute(&mut v, 0, &plan);
        }
        assert_eq!(wrong, 178);
        let mut six: Vec<_> = plan
            .clone()
            .into_iter()
            .filter(|(_, d)| d.starts_with("J3.") || d == "J12.1" || d == "J12.2")
            .collect();
        assert_eq!(permute(&mut six, 0, &plan), 719);
    }
    #[test]
    fn swaps_and_omissions() {
        let plan = expected(include_str!("contacts.tsv"));
        let all: Vec<_> = plan.clone().into_iter().collect();
        for (a, b) in [("J1", "J2"), ("J3", "J9"), ("J10", "J12")] {
            let mut bad = all.clone();
            for (_, d) in &mut bad {
                let (h, p) = d.split_once('.').unwrap();
                if h == a || h == b {
                    *d = format!("{}.{p}", if h == a { b } else { a });
                }
            }
            assert!(!conforms(&plan, &bad));
        }
        for i in 0..all.len() {
            let mut bad = all.clone();
            bad.remove(i);
            assert!(!conforms(&plan, &bad));
            bad.push(bad[0].clone());
            assert!(!conforms(&plan, &bad));
        }
    }
    #[test]
    fn edited_margins() {
        let file = include_str!("measurements.tsv");
        mechanical(file);
        for (k, v) in [
            ("J14\tbead_z54", "8.1"),
            ("J15\tfree_end", "11.0"),
            ("J9\tbend", "10"),
            ("Trunk\tmax_posts", "0.01"),
            ("J12\tobstacle", "NaN"),
            ("J9\tcase", "0"),
        ] {
            let line = file.lines().find(|l| l.starts_with(k)).unwrap();
            let fake = file.replace(line, &format!("{k}\t{v}\tchanged"));
            assert!(std::panic::catch_unwind(|| mechanical(&fake)).is_err());
        }
    }
}
