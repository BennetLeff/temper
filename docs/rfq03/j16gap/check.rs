// Integer-nanometre boxes of the remaining nominal uncovered regions.
use std::{collections::BTreeSet, fs};
fn count(phase: &str) -> usize {
    let mut hits = BTreeSet::new();
    let mut away = 0;
    for line in fs::read_to_string(format!("{phase}/bounds.tsv"))
        .unwrap()
        .lines()
    {
        let mut it = line.split('\t');
        let [x, y, w, h] = std::array::from_fn(|_| it.next().unwrap().parse::<i64>().unwrap());
        assert!(w > 0 && h > 0);
        let adjacent = [52_100_000, 72_100_000].into_iter().find(|cy| {
            // Full box in a 0.6 mm square half-width around exactly one signal via.
            x >= 220_000_000 && x + w <= 221_200_000 && y >= cy - 600_000 && y + h <= cy + 600_000
        });
        if let Some(cy) = adjacent {
            assert!(hits.insert(cy));
        } else {
            assert_eq!([x, y, w, h], [220599500, 55491072, 11530, 203522]);
            away += 1;
        }
    }
    assert_eq!(hits.len(), 2);
    away
}
fn main() {
    let (prior, trial) = if std::env::args().nth(1).is_some() {
        ("after", "before")
    } else {
        ("before", "after")
    };
    assert_eq!((count(prior), count(trial)), (1, 0));
    let original = fs::read_to_string("before/feedback.tsv").unwrap();
    let changed = fs::read_to_string("after/feedback.tsv").unwrap();
    assert_eq!((original.lines().count(), changed.lines().count()), (8, 8));
    let mut edits = 0;
    for (a, b) in original.lines().zip(changed.lines()) {
        if a == b {
            continue;
        }
        edits += 1;
        let x: Vec<_> = a.split('\t').collect();
        let y: Vec<_> = b.split('\t').collect();
        assert_eq!(&x[..5], &["balanced", "bias_good_j16", "B.Cu", "2", "0"]);
        assert_eq!(x[..5], y[..5]);
        for i in [5, 7, 9] {
            assert_eq!(
                x[i].parse::<usize>().unwrap(),
                1 + y[i].parse::<usize>().unwrap()
            );
            assert!(x[i + 1].parse::<f64>().unwrap() > y[i + 1].parse::<f64>().unwrap());
        }
    }
    assert_eq!(edits, 1);
}
