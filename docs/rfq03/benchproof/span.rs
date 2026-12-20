// Reuse the 50 um square-probe algorithm from the PS2 study.
use std::{env, fs};
#[allow(dead_code)]
mod meter {
    include!("../recovery/neck.rs");
    pub(super) fn width(src: &str, net: &str, layer: &str, a: (f64, f64), b: (f64, f64)) -> f64 {
        test(src, net, layer, a, b, 0., 172., 56.)
    }
}
fn main() {
    for name in env::args().skip(1) {
        let p = fs::read_to_string(name).unwrap();
        for (n, l, a, b) in [
            ("hv_ret", "4", (44., 20.), (139., 34.)),
            ("hv_ret", "4", (72., 37.), (88., 36.)),
        ] {
            let width = meter::width(&p, n, l, a, b);
            println!("{n} layer {l} {a:?} to {b:?} {width:.2} mm");
        }
    }
}
