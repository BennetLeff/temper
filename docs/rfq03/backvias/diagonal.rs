//! Check a realizable failure of the equal-shift control, not just its distance bound.
use std::fs;

fn main() {
    let input = fs::read_to_string("diagonal.raw").unwrap();
    let rows: Vec<_> = input.lines().collect();
    assert_eq!(rows.len(), 2);
    println!("case\tshift_x_mm\tdx_each_mm\tdy_each_mm\tj3_nominal_mm\tj3_bound_mm\tj3_y_only_mm\tj3_diagonal_mm\tj10_nominal_mm");
    for (i, line) in rows.iter().enumerate() {
        let [extra, x, y, nominal, vertical, diagonal, j10]: [f64; 7] = line
            .split_whitespace()
            .map(|value| value.parse().unwrap())
            .collect::<Vec<_>>()
            .try_into()
            .unwrap();
        assert_eq!(extra, [0., 0.070][i]);
        assert_eq!((x, y), (0.060, 0.080));
        assert!((x.hypot(y) - 0.100).abs() < 1e-12);
        let lower = nominal - 0.200;
        assert!(vertical > 1.0 && j10 > 1.200 && diagonal >= lower - 1e-8);
        let case = if i == 0 {
            assert!(lower > 1.0 && diagonal > 1.0);
            "retained"
        } else {
            assert!(diagonal < 1.0);
            "rejected"
        };
        println!("{case}\t{:.3}\t{x:.3}\t{y:.3}\t{nominal:.9}\t{lower:.9}\t{vertical:.9}\t{diagonal:.9}\t{j10:.9}",0.550 + extra);
    }
}
