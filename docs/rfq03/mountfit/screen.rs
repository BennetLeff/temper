// Dimensions in micrometres except H5's continuous area integrals (mm).
use std::{f64::consts::PI, fs};

fn parse(data: &str) {
    let mut rows = data.lines();
    assert_eq!(
        rows.next().unwrap(),
        "item\tcode\tdiameter_mm\tlength_mm\tpitch_mm\thead_or_od_mm\theight_mm"
    );
    assert_eq!(
        rows.next().unwrap(),
        "brass_M2.5\tWF38645\t2.50\t5.00\t0.45\t4.50\t1.60"
    );
    assert_eq!(
        rows.next().unwrap(),
        "M3_washer\tBYB-3-16H914\t3.20\t-\t-\t6.00\t0.50"
    );
    assert!(rows.next().is_none());
}
const SHIMS: [i32; 8] = [400, 500, 600, 700, 800, 900, 1000, 1100];
fn select(reading: i32) -> Option<i32> {
    if !(1240..=2000).contains(&reading) {
        return None;
    }
    SHIMS
        .iter()
        .copied()
        .min_by_key(|w| (reading - w - 855).abs())
}
fn ok(t: i32, d: i32, point: i32, p: i32, full: i32) -> bool {
    t - d - point >= 1500 && d - p >= 300 && p - 200 - 80 >= 450 && full >= p
}
fn tab() {
    assert!(!ok(2850, 1020, 480, 880, 1000));
    let mut table = String::from("shim_um\treading_min_um\treading_max_um\tmin_P_um\tmax_P_um\n");
    let mut n = 0;
    let mut min = i32::MAX;
    let mut max = i32::MIN;
    for w in SHIMS {
        let mut runs = (1240..=2000).filter(|&r| select(r) == Some(w));
        let a = runs.next().unwrap();
        let b = runs.last().unwrap();
        assert!((a..=b).all(|r| select(r) == Some(w)));
        table.push_str(&format!("{w}\t{a}\t{b}\t{}\t{}\n", a - w - 60, b - w + 60));
    }
    for delta in 1260..=1980 {
        for gauge in -20..=20 {
            let w = select(delta + gauge).unwrap();
            for size in [-20, 20] {
                for drift in [-20, 20] {
                    let p = delta - w - size + drift;
                    min = min.min(p);
                    max = max.max(p);
                    for sheet in [2850, 3150] {
                        for depth in [1280, 1320] {
                            for point in [0, 20] {
                                assert!(ok(sheet, depth, point, p, 1000));
                                n += 1;
                            }
                        }
                    }
                }
            }
        }
    }
    assert!(min >= 745 && max <= 965);
    println!("M2.5 continuous envelope um: P 745..965, web >=1510, gap >=315, overlap >=465, rear reach <=5955");
    println!("{n} grid corners, P {min}..{max}");
    print!("{table}");
    // The three positive controls use the actual thickness tuple from U201.
    for (sheet, board) in [(3000, 1480), (3050, 1550), (3100, 1670)] {
        let s = 4830 - sheet;
        assert!((1680..=1880).contains(&s));
        let w = select(5000 - s - board).unwrap();
        let p = 5000 - s - board - w;
        assert!(ok(sheet, 1300, 0, p, 1000));
        println!(
            "level target 4830, sheet {sheet}, board {board}, spacer {s}, rear shim {w}, P {p}"
        );
    }
    // Independent registration conditions, no credit for shifting the Hall axis.
    assert_eq!((2650 - 2500) / 2 - 50, 25);
    assert_eq!(28000 - 25000 - 2500 - 200 - 50, 250);
    assert_eq!(28000 - 18000 - 4250 - 2500 - 200 - 50, 3000);
    assert_eq!(1680 - 1100 - 100 - 200, 280);
    println!("Tab assumed residuals um: shaft 25, R25 250, pocket 3000, U8 to local film 280");
}

// Integrate the intersection of a disk and the PCB after conservative
// expansion of the open slot. The right half is a half-annulus. On the
// left, the shoulders are clipped by both the outer disk and left edge.
fn bearing(r: f64, a: f64, e: f64) -> f64 {
    assert!(r > a && e > 0.);
    let q = (r * r - a * a).sqrt().min(e);
    (r * r - a * a) * PI / 2. + q * (r * r - q * q).sqrt() + r * r * (q / r).asin() - 2. * q * a
}
fn h5() {
    let edge = 2. - 0.05 - 0.12;
    let a = 1.7 + 0.05 + 0.12;
    assert!(1.625 + 0.15 < a && 1.8 < a);
    assert!(3.05 + 0.15 + 0.12 < 3.499530);
    let direct = bearing(2.65, a, edge);
    let supported = bearing(2.80, a, edge);
    assert!(supported > direct);
    println!("H5 lower projected area mm2: direct {direct:.6}, washer over boss {supported:.6}, increase {:.3}%",100.*(supported/direct-1.));
    println!(
        "H5 minimum shaft clearance 0.030 mm, keepout reserve {:.6} mm",
        3.499530 - 3.05 - 0.15 - 0.12
    );
    for length in [6000, 6600] {
        let lo = length - 100 - 1760 - 550;
        let hi = length + 100 - 1440 - 450;
        let gap = 5000 - hi;
        assert_eq!(gap >= 300, length == 6000);
        println!("H5 scenario L {length}, penetration {lo}..{hi}, residual at hypothetical 5000 depth {gap} um");
    }
}
fn main() {
    parse(&fs::read_to_string(std::env::args().nth(1).unwrap()).unwrap());
    tab();
    h5();
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn adjacent_failures() {
        assert!(ok(2850, 1320, 20, 965, 1000));
        assert!(!ok(2850, 1320, 31, 965, 1000));
        assert!(!ok(2850, 1280, 20, 981, 1000));
        assert!(!ok(2850, 1280, 20, 729, 1000));
        assert!(!ok(2850, 1280, 20, 965, 964));
        assert_eq!(select(1239), None);
        assert_eq!(select(2001), None);
        // A thick stack cannot be rescued by the original M2x4 screw.
        assert!(!ok(3000, 1300, 0, 4000 - 3640, 1000));
        // A fixed washer setting cannot span the entire measured range.
        for w in SHIMS {
            assert!(!ok(3000, 1300, 0, 1260 - w, 1000) || !ok(3000, 1300, 0, 1980 - w, 1000));
        }
    }
    #[test]
    fn lock_dimensions() {
        let text = include_str!("catalog.tsv");
        for (from, to) in [
            ("2.50", "2.00"),
            ("0.45", "0.40"),
            ("6.00", "7.00"),
            ("0.50", "0.10"),
        ] {
            assert!(std::panic::catch_unwind(|| parse(&text.replace(from, to))).is_err());
        }
    }
    #[test]
    fn area_in_horizontal_slices() {
        for (r, a, e) in [
            (2.75_f64, 1.7_f64, 2.),
            (2.65, 1.87, 1.83),
            (2.80, 1.87, 1.83),
        ] {
            let dy = r / 500000.;
            let mut s = 0.;
            for j in 0..500000 {
                let y = (j as f64 + 0.5) * dy;
                let x = (r * r - y * y).sqrt();
                let left = if y < a {
                    (a * a - y * y).sqrt()
                } else {
                    -x.min(e)
                };
                s += 2. * (x - left) * dy;
            }
            assert!((bearing(r, a, e) - s).abs() < 0.00003);
        }
    }
    #[test]
    fn adverse_pose() {
        assert!(1.70 - 0.05 - 1.5 - 0.151 < 0.);
        assert!(3.50 + 0.12 > 3.499530);
        assert!((2.65 - 2.50) / 2. - 0.076 < 0.);
        let spacer = 4000 + 780 - 3150;
        assert!(spacer < 1680);
    }
}
