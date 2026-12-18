//! Lateral screening only. Treat each locked drill as a 0.300 mm circle,
//! and use the real rounded land and pin geometry from the combined board.
use std::{collections::BTreeMap, fs};

fn main() {
    let source = fs::read_to_string("../combined/balanced/lands.tsv").unwrap();
    let lands: BTreeMap<_, [f64; 5]> = source
        .lines()
        .skip(1)
        .map(|line| {
            let (id, data) = line.split_once('\t').unwrap();
            let values = data
                .split('\t')
                .map(|n| n.parse().unwrap())
                .collect::<Vec<_>>();
            (id, values.try_into().unwrap())
        })
        .collect();
    assert_eq!(lands.len(), 20);
    let geometry = fs::read_to_string("../combined/balanced/geometry.tsv").unwrap();
    println!("part\tshift_x_mm\tbranch_mm\tdrill_gap_mm\tbranch_at_most_3_mm");
    for (cap, pin, vx) in [
        ("C42", "J3.1", 203),
        ("C43", "J3.2", 209),
        ("C44", "J3.3", 212),
    ] {
        let point = format!("{vx}000000\t21000000");
        let via = format!("selv_gnd\tvia\t{point}\t{point}\t600000\t300000\t1");
        assert_eq!(geometry.lines().filter(|r| *r == via).count(), 1);
        let [px, py, ..] = lands[pin];
        let [sx, sy, ..] = lands[format!("{cap}.1").as_str()];
        let [gx, gy, w, h, r] = lands[format!("{cap}.2").as_str()];
        assert_eq!(gx, f64::from(vx));
        for dx in [-0.620_f64, -0.550, 0., 0.550, 0.620] {
            let branch = (sx + dx - px).hypot(sy - py);
            // The hole center is always above the land's rectangular core.
            let x = (dx.abs() - w / 2. + r).max(0.);
            let y = gy - 21. - h / 2. + r;
            assert!(y > 0.);
            let gap = x.hypot(y) - r - 0.150;
            println!("{cap}\t{dx:.3}\t{branch:.6}\t{gap:.6}\t{}", branch <= 3.);
        }
    }
}
