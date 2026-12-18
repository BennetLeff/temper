//! Conservative body separation and continuity checks on local STEP witnesses.
use std::collections::BTreeSet;
use std::fs;

fn main() {
    let coverage = fs::read_to_string("cells.tsv").unwrap();
    let mut x = 206.25;
    for line in coverage.lines().skip(1) {
        let v: Vec<f64> = line.split('\t').map(|s| s.parse().unwrap()).collect();
        assert_eq!(v.len(), 5);
        assert_eq!(x, v[0]);
        assert!(v[1] > x && v[2] == 21.56 && v[3] == 22.50);
        assert!(v[4] > 0. && v[4] + 0.000001 < 1.160);
        x = v[1];
    }
    assert_eq!(x, 214.25);
    let data = fs::read_to_string("bodies.tsv").unwrap();
    println!(
        "variant\tpair\tpart\tother\tgap_mm\tcombined_margin_mm\tmin075_mm\tmin080_mm\tmin100_mm"
    );
    for variant in ["complete", "balanced"] {
        let mut names = BTreeSet::new();
        let mut minima = [(f64::INFINITY, "", ""); 3];
        for line in data.lines().skip(1) {
            let p: Vec<_> = line.split('\t').collect();
            if p[0] != variant {
                continue;
            }
            assert!(names.insert(p[1]));
            let value = |i: usize| p[i].parse::<f64>().unwrap();
            for (i, other) in ["J3", "board", p[2]].iter().enumerate() {
                let d = value(3 + i);
                assert!(d.is_finite() && d > 1.0);
                if d < minima[i].0 {
                    minima[i] = (d, p[1], other)
                }
            }
            if variant == "balanced" {
                assert!(value(7) > 1.0);
                if p[1] == "D3" {
                    assert!(value(8) < 1.0);
                }
            } else if p[1] == "C43" {
                assert!(value(6) > 1.0 && value(7) < 1.0);
            }
        }
        assert_eq!(
            names,
            BTreeSet::from(["C42", "C43", "C44", "C45", "D2", "D3", "D4", "D5"])
        );
        for (label, (d, part, other)) in ["header", "edge", "neighbor"].into_iter().zip(minima) {
            if variant == "balanced" {
                assert!(d - 0.16 > 1.0);
            }
            println!(
                "{variant}\t{label}\t{part}\t{other}\t{d:.6}\t{:.6}\t{:.6}\t{:.6}\t{:.6}",
                d - 1.,
                d - 0.15,
                d - 0.16,
                d - 0.2
            );
        }
    }
}
