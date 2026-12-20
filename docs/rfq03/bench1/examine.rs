#[allow(dead_code)]
#[path = "../recovery/copper.rs"]
mod copper;
use std::fs;
fn main() {
    let file = fs::read_to_string("polys").unwrap();
    let mut all = vec![];
    for line in file.lines() {
        let mut it = line.split_whitespace();
        let (item, n, l) = (it.next().unwrap(), it.next().unwrap(), it.next().unwrap());
        if n == "-" {
            continue;
        }
        let pts: Vec<_> = it
            .map(|t| {
                let (x, y) = t.split_once(',').unwrap();
                (
                    x.parse::<f64>().unwrap() / 1e6,
                    y.parse::<f64>().unwrap() / 1e6,
                )
            })
            .collect();
        all.push((item, n, l, pts));
    }
    for layer in ["0", "4", "6", "2"] {
        let mut best = (500., "", "");
        for a in all.iter().filter(|a| a.1 == "res_a" && a.2 == layer) {
            for b in all.iter().filter(|b| b.1 == "sw_b" && b.2 == layer) {
                let d = copper::dist(&a.3, &b.3, best.0);
                if d < best.0 {
                    best = (d, a.0, b.0);
                }
            }
        }
        println!(
            "RES_A to SW_B on layer {layer} {:.4} mm {} to {}",
            best.0, best.1, best.2
        );
    }
    for refdes in ["J13.1", "J14.1"] {
        let mut total = 0;
        for a in all.iter().filter(|a| a.0 == refdes) {
            let mut best = (50., "", "");
            for b in all.iter().filter(|b| a.2 == b.2 && a.1 != b.1) {
                let d = copper::dist(&a.3, &b.3, best.0);
                if d < best.0 {
                    best = (d, b.0, b.1);
                }
            }
            println!(
                "{refdes} layer {} at first vertex {:.3},{:.3} mm nearest {} {} {:.4} mm",
                a.2, a.3[0].0, a.3[0].1, best.1, best.2, best.0
            );
            assert!(best.0 >= 3.198);
            total += 1;
        }
        assert_eq!(total, 16);
    }
}
