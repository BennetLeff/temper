// Compare the actual F.Cu render to TI 4223098/A dimensions. Micrometres.
use std::fs;

fn main() {
    let svg = fs::read_to_string("svg/DWE0016A_Isolation_ReviewOnly.svg").unwrap();
    let mut pads = Vec::new();
    for path in svg.split("d=\"M ").skip(1) {
        let (coords, _) = path.split_once("Z\"").unwrap();
        let (mut l, mut r, mut t, mut b) = (i32::MAX, i32::MIN, i32::MAX, i32::MIN);
        for row in coords.lines() {
            let (x, y) = row.split_once(',').unwrap();
            let um = |s: &str| (1000.0 * s.parse::<f64>().unwrap()).round() as i32;
            l = l.min(um(x));
            r = r.max(um(x));
            t = t.min(um(y));
            b = b.max(um(y));
        }
        assert_eq!((r - l, b - t), (1650, 600));
        pads.push((l, t));
    }
    pads.sort_unstable();
    assert_eq!(pads.len(), 16);
    let (x, y) = pads[0];
    for (i, (l, t)) in pads.iter().copied().enumerate() {
        assert_eq!(
            (l - x, t - y),
            ((i as i32 / 8) * 9750, (i as i32 % 8) * 1270)
        );
    }
    // Pin 1 is top left. Increasing numbers run down the hot row.
    let fp = include_str!("DWE0016A_Isolation_ReviewOnly.kicad_mod");
    for i in 0..16 {
        let x = if i < 8 { -4.875 } else { 4.875 };
        let y = (if i < 8 { i } else { 15 - i }) as f64 * 1.27 - 4.445;
        let prefix = format!("(pad \"{}\" smd roundrect (at {x:.3} {y:.3})", i + 1);
        assert_eq!(fp.matches(&prefix).count(), 1, "{prefix}");
    }
    println!(
        "KiCad rendered 16 pads at 1.27 mm pitch with an 8.10 mm nominal copper gap. No board DRC."
    );
}
