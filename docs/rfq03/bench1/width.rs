// Reuse the 50 um square-probe algorithm from the PS2 study.
use std::{env, fs};
#[allow(dead_code)]
mod meter {
    include!("../recovery/neck.rs");
    pub(super) fn width(src: &str, net: &str, layer: &str, a: (f64, f64), b: (f64, f64)) -> f64 {
        test(src, net, layer, a, b, 59., 240., 62.)
    }
}
fn main() {
    for name in env::args().skip(1) {
        let p = fs::read_to_string(name).unwrap();
        for (n, l, a, b) in [
            ("sw_a", "0", (78., 18.), (127., 42.)),
            ("sw_b", "2", (78., 21.), (127., 44.)),
            ("rect_p", "4", (83., 6.), (116., 21.8)),
            ("rect_n", "6", (107., 6.), (119., 9.4)),
            ("n_filt", "0", (99., 6.), (146., 29.)),
            ("hv_ret", "4", (139.5, 6.5), (155., 30.)),
            ("bridge_feed", "0", (91.5, 4.6), (91.5, 9.5)),
            ("l_filt", "2", (104., 16.), (232., 54.)),
            ("hv_ret", "4", (87., 35.), (139., 34.)),
        ] {
            let width = meter::width(&p, n, l, a, b);
            println!("{n} layer {l} {a:?} to {b:?} {width:.2} mm");
        }
    }
}
