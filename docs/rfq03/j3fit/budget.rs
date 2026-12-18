//! U135 and its derivative. Bound arbitrary independent translations by triangle inequality.
use std::collections::BTreeSet;
use std::fs;

fn main() {
    let data = fs::read_to_string("bodies.tsv").unwrap();
    assert_eq!(data.lines().count(), 17);
    let parts = BTreeSet::from(["C42", "C43", "C44", "C45", "D2", "D3", "D4", "D5"]);
    println!(
        "case\tcategory\tpart\tother\tnominal_mm\tmin080_mm\tmin100_mm\tmin105_mm\tequal_limit_mm"
    );
    for name in ["parent", "trial"] {
        let mut seen = BTreeSet::new();
        let mut minima = [(f64::INFINITY, "", ""); 3];
        for line in data.lines().skip(1) {
            let c: Vec<_> = line.split('\t').collect();
            if c[0] != name {
                continue;
            }
            assert!(seen.insert(c[1]) && parts.contains(c[2]) && c[1] != c[2]);
            let value = |i: usize| c[i].parse::<f64>().unwrap();
            for (i, other) in ["J3", "edge", c[2]].into_iter().enumerate() {
                let d = value(i + 3);
                assert!(d.is_finite() && d > 1.160);
                if d < minima[i].0 {
                    minima[i] = (d, c[1], other);
                }
            }
            // Direct opposing Y translations on actual solids must respect the bound.
            for (i, delta) in [0.075, 0.080, 0.100].into_iter().enumerate() {
                assert!(value(i + 6) >= value(3) - 2. * delta - 1e-8);
            }
            if name == "parent" && c[1] == "D3" {
                assert!(value(8) < 1. && value(7) > 1.);
            }
        }
        assert_eq!(seen, parts);
        for (label, (d, part, other)) in ["header", "edge", "neighbor"].into_iter().zip(minima) {
            if name == "trial" {
                assert!(d - 0.200 > 1.);
            }
            println!(
                "{name}\t{label}\t{part}\t{other}\t{d:.9}\t{:.9}\t{:.9}\t{:.9}\t{:.9}",
                d - 0.160,
                d - 0.200,
                d - 0.210,
                (d - 1.) / 2.
            );
        }
    }
}
