//! Worst-case local distance lower bounds from nominal STEP results.
//! Displacement limits apply to every surface point, in any direction.
use std::{collections::BTreeMap, env, fs, path::Path};
fn lower(gap: f64, first: f64, second: f64) -> f64 {
    (gap - first - second).max(0.)
}
fn main() {
    let name = env::args_os().nth(1).unwrap();
    let path = Path::new(&name);
    println!("board\tmetric\tpart\tother\tnominal_mm\tcombined_budget_mm\teach_0.050_mm\teach_0.075_mm\teach_0.100_mm");
    for (board, folder) in [("U96", "../underside"), ("candidate", ".")] {
        let raw = fs::read_to_string(path.join(folder).join("fit.tsv")).unwrap();
        let mut groups = BTreeMap::new();
        for line in raw.lines().skip(1) {
            let [part, pose, metric, dist, other]: [&str; 5] =
                line.split('\t').collect::<Vec<_>>().try_into().unwrap();
            if pose != "both"
                || !matches!(metric, "edge" | "header" | "part" | "pcb_other" | "post")
            {
                continue;
            }
            let gap: f64 = dist.parse().unwrap();
            assert!(gap.is_finite() && gap >= 0.);
            groups
                .entry(metric)
                .or_insert_with(Vec::new)
                .push((gap, part, other));
        }
        assert_eq!(groups.len(), 5);
        for (metric, rows) in groups {
            assert_eq!(rows.len(), 8);
            let (gap, part, other) = rows
                .into_iter()
                .min_by(|a, b| a.partial_cmp(b).unwrap())
                .unwrap();
            print!(
                "{board}\t{metric}\t{part}\t{other}\t{gap:.6}\t{:.6}",
                gap - 1.
            );
            for allowance in [0.05, 0.075, 0.1] {
                let worst = lower(gap, allowance, allowance);
                if board == "candidate" && allowance == 0.05 {
                    assert!(worst >= 1.);
                }
                print!("\t{worst:.6}");
            }
            println!();
        }
    }
    let raw = fs::read_to_string(path.join("witness.tsv")).unwrap();
    let mut count = 0;
    for row in raw.lines().skip(1) {
        let [board, part, shift, actual]: [&str; 4] =
            row.split('\t').collect::<Vec<_>>().try_into().unwrap();
        let delta = shift.parse::<f64>().unwrap();
        let gap = actual.parse::<f64>().unwrap();
        let path = if board == "candidate" {
            path.join("fit.tsv")
        } else {
            path.join("../underside/fit.tsv")
        };
        let source = fs::read_to_string(path).unwrap();
        let prefix = format!("{part}\tboth\theader\t");
        let nominal: f64 = source
            .lines()
            .find_map(|r| r.strip_prefix(&prefix))
            .unwrap()
            .split('\t')
            .next()
            .unwrap()
            .parse()
            .unwrap();
        assert!(gap + 0.000002 >= lower(nominal, delta, delta));
        if delta == 0. {
            assert_eq!(nominal, gap);
        }
        if board == "candidate" && part == "C43" {
            assert_eq!(gap >= 1., delta <= 0.075);
        }
        if board == "U96" && part == "D3" && delta >= 0.01 {
            assert!(gap < 1.);
        }
        count += 1;
    }
    assert_eq!(count, 24);
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn both_sides() {
        assert!((lower(1.2, 0.02, 0.08) - 1.10).abs() < 1e-12);
    }
    #[test]
    fn contact() {
        assert_eq!(lower(0.05, 0.04, 0.05), 0.);
    }
}
