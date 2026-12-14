// Dimensions in mm, KiCad front view, Y down. Pinned CAM functions precede this file.
fn bearing(radius: f64, drift: f64) -> f64 {
    // Two opposite contact patches. At every allowed registration the right
    // one lies beyond X54 and the lower one below Y74. Their convex hull
    // contains the projected axis, independently of rotation about the stud.
    let d = 6.3_f64;
    let rim = radius - d.hypot(d);
    let right = 49.4 + d - drift - 54. - 0.5;
    let bottom = 71. + d - drift - 74. - 0.5;
    rim.min(right).min(bottom)
}
fn main() {
    let margin = bearing(9.4, 0.5);
    assert!(margin > 0.49 && bearing(2.5, 0.5) < 0. && bearing(9.4, 1.3) < 0.);
    println!("Opposing bearing patch radii >= {margin:.3} mm (rounded)");
    for (x, y, r) in [
        (49.4, 71., 9.6),
        (49.4, 33., 2.15),
        (132.6, 71., 2.15),
        (132.6, 33., 2.15),
    ] {
        println!("axis {x} {y}");
        cam(Rect(x, y, x, y).expand(r + 0.5));
    }
    // Local design assumptions, not supplier capability or approved stack limits.
    let rear_budget = 2.1 - 1.7;
    let engagement = 3.9 - 1.1;
    let tip_reserve = 4.9 - (4.1 - 0.9);
    let metal = 8.0 + 1.5 - 0.1 - 0.1; // from UI front, low relief and approach
    let insulated = metal - 0.1;
    let highest = 5.1 + 1.1 + 1.5; // trim or screw-head envelope
    assert!(insulated - highest > 1.4 && rear_budget > 0. && tip_reserve > 0.);
    println!("Rear budget {rear_budget:.2}, penetration min {engagement:.2}, tip reserve min {tip_reserve:.2}, insulated gap min {:.2} mm", insulated-highest);
    // J7 straight, rearward removal. First allow a rectangular plug kept at
    // the header footprint, then a 2 mm expanded grip at lift z=2 mm.
    let rows = read("bodies.tsv");
    let mut bottom = Vec::new();
    for row in rows.lines() {
        let f: Vec<_> = row.split('\t').collect();
        if f[0] == "ui" && f[2] == "Bottom" && f[1] != "J7" {
            bottom.push((
                f[1],
                Rect(val(f[3]), val(f[4]), val(f[5]), val(f[6])),
                -val(f[7]),
            ));
        }
    }
    assert_eq!(bottom.len(), 32);
    let face = Rect(155.799999, 63.575876, 188.199999, 69.325876);
    let mut high = 0.0_f64;
    for (name, r, z) in bottom {
        assert!(face.expand(0.5).gap(r) > 0.);
        if face.expand(2.5).gap(r) == 0. {
            println!("Grip projection over {name}, depth {z:.3} mm");
            high = high.max(z);
        }
    }
    assert!(high > 1.6 && high < 2.0);
    println!(
        "J7 grip starting 2 mm off STEP Z0, model clearance {:.3} mm",
        2. - high
    );
}
