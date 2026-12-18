// Compiled with the U184 rounded-land reader and distance function.
fn controls(pads: &[(&str, Land)], dir: &Path) {
    let land = |key: &str| pads.iter().find(|(name, _)| *name == key).unwrap().1;
    let geometry = file(dir, "geometry.tsv");
    let via = |x: i32| {
        let p = format!("{x}000000\t21000000");
        let row = format!("selv_gnd\tvia\t{p}\t{p}\t600000\t300000\t1");
        assert_eq!(geometry.lines().filter(|r| *r == row).count(), 1);
        Land {
            x: x.into(),
            y: 21.,
            w: 0.3,
            h: 0.3,
            r: 0.15,
        }
    };
    println!("part\tcase\tdx_mm\tdy_mm\tbranch_mm\treturn_gap_mm\tsignal_gap_mm\topening_deg");
    for (part, case, dx, dy) in [
        ("C42", "U184", 0., 0.),
        ("C42", "fixed_y", -1.150, 0.),
        ("C42", "trial", -1.150, 0.045),
        ("C45", "U184", 0., 0.),
        ("C45", "x_only", -0.100, 0.),
        ("C45", "y_only", 0., 0.100),
        ("C45", "trial", -0.065, 0.040),
    ] {
        let (pin, diode, gnd, other) = if part == "C42" {
            (land("J3.1"), land("D2.1"), via(203), via(206))
        } else {
            (land("J3.4"), land("D5.1"), via(218), via(215))
        };
        let moved = |pad: Land| Land {
            x: pad.x + dx,
            y: pad.y + dy,
            ..pad
        };
        let sig = moved(land(&format!("{part}.1")));
        let ret = moved(land(&format!("{part}.2")));
        let (x, y) = (sig.x - pin.x, sig.y - pin.y);
        let branch = x.hypot(y);
        let g = ret.gap(gnd);
        let s = sig.gap(other);
        let diode_dx = if part == "C42" && case == "trial" {
            0.020
        } else {
            0.
        };
        let (a, b) = (diode.x + diode_dx - pin.x, diode.y - pin.y);
        let angle = (x * b - y * a).abs().atan2(x * a + y * b).to_degrees();
        match case {
            "fixed_y" => assert!(branch > 3.),
            "x_only" => assert!(s < 0.345 && g > 0.150),
            "y_only" => assert!(angle < 82.615 && g > 0.150),
            "trial" => assert!(branch < 3. && g > 0.150 && s > 0.345 && angle > 82.615),
            "U184" => assert!(g < 0.150),
            _ => unreachable!(),
        }
        println!("{part}\t{case}\t{dx:.3}\t{dy:.3}\t{branch:.6}\t{g:.6}\t{s:.6}\t{angle:.6}");
    }
}
