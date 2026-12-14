// Prepend the pinned RFQ03 fit.rs CAM readers in check.sh. All dimensions in mm.
fn fits(post_d: f64, width: f64, half_run: f64, du: f64, dv: f64) -> f64 {
    (width - post_d) / 2. - du.hypot((dv.abs() - half_run).max(0.))
}

fn rotation(pitch: f64, drift: f64, max_width: f64, min_post: f64) -> f64 {
    // First rotate from nominal to the actual line of post centers.
    // Then bound the turn of the key relative to that line using the slot.
    let side = (max_width - min_post) / 2.;
    let azimuth = (2. * drift / pitch).asin();
    let play = ((side + 0.05) / pitch).asin();
    (azimuth + play).to_degrees() + 0.25
}

fn budgets(wide: bool) {
    let drift = 0.5;
    let (w_min, w_max, half, outer) = if wide {
        (4.70, 4.80, 0.80, 3.90)
    } else {
        (4.50, 4.60, 0.85, 3.80)
    };
    let (d_min, d_max) = (4.1, 4.3);
    // Minimum clearance for assembly with line of centers aligned.
    // Allow 0.65 pitch error + 0.10 slot position. The capsule test includes both.
    let free = fits(d_max, w_min, half - 0.05, 0.05, 0.75);
    assert!(free >= if wide { 0.1499 } else { 0.0499 });
    assert!(fits(d_max, w_min, half - 0.05, 0.05, 1.0) < 0.);
    assert!(fits(d_max, 4.39, 0.8, 0.05, 0.75) < 0.);
    // Pessimistic interpretation of Newhaven's +/-0.3 linear tolerance.
    let min_bore = 2.5 - 0.3;
    let rigid_budget = min_bore - 2.; // two holes, two radial plays
    assert!(rigid_budget < 0.3);
    let angle = rotation(37.35, drift, w_max, d_min);
    let bound = 2.5_f64;
    assert!(angle <= bound);
    assert!(rotation(37.35, drift, 5.0, d_min) > bound);
    assert!(rotation(37.35, 0.65, w_max, d_min) > bound);

    let arc = 9.6 * bound.to_radians();
    let support_v = 5. - drift - arc;
    assert!(support_v >= 4.08);
    let hold = 6.3 - 0.49 - arc - 5.2;
    assert!(hold > 0.19);
    assert!(9.4 - 6.3_f64.hypot(6.3) > 0.49);
    // Two E6c contact disks stay on board with window setback.
    assert!(49.4 + 6.3 - drift - 0.49 >= 54. + 0.5);
    assert!(71. + 6.3 - drift - 0.49 >= 74. + 0.5);
    // Slot center to post <= capsule half-run plus radial play. A 6.5
    // expansion about the nominal centerline contains the eye and straight rib.
    let off = half + 0.05 + (w_max - d_min) / 2.;
    let eye = outer + 0.05 + half + 0.05 + off + drift;
    assert!(eye <= 6.5 + 1e-12);
    let outer_at_least = outer - 0.05;
    let wall = outer_at_least - w_max / 2. - 0.1;
    assert!(wall > 1.34);
    println!("Aligned assembly reserve {free:.3}, total angle <= {angle:.4} deg (rounded), swept wing v >= {support_v:.4}");
    println!(
        "Retained disk edge reserve {hold:.4}, eye envelope {eye:.3}, minimum eye wall {wall:.3}"
    );
    // Rectangle includes the upper straight post and both ends of the rib.
    cam(Rect(49.4, 33., 49.4, 71.).expand(6.5));
    cam(Rect(49.4, 71., 49.4, 71.).expand(10.1));
}

fn main() {
    let wide = std::env::args().nth(1).as_deref() == Some("e6e");
    budgets(wide);
    let evidence = read("key.txt");
    let mut rows = evidence.lines();
    if wide {
        for _ in 0..2 {
            assert_eq!(rows.next().unwrap(), "delta 0.000000000");
        }
    }
    let solid: Vec<_> = rows.next().unwrap().split_whitespace().collect();
    assert_eq!(&solid[..3], ["solid", "1", "1"]);
    assert!((val(solid[3]) - if wide { 512.619418 } else { 512.18684 }).abs() < 0.00001);
    let mut faces = Vec::new();
    for _ in 0..22 {
        let line = rows.next().unwrap();
        let f: Vec<_> = line.split_whitespace().collect();
        assert_eq!(f[0], "face");
        assert_eq!(f.len(), 9);
        let v: Vec<_> = f[2..].iter().map(|s| val(s)).collect();
        faces.push((f[1], v));
    }
    let find = |ty: &str, bounds: [f64; 6]| {
        assert_eq!(
            faces
                .iter()
                .filter(|(kind, v)| *kind == ty
                    && v.iter().zip(bounds).all(|(a, b)| (a - b).abs() < 1e-6))
                .count(),
            1,
            "face {bounds:?}"
        );
    };
    let (r, half, start) = if wide {
        (2.375, 0.8, 33.851866)
    } else {
        (2.275, 0.85, 33.918901)
    };
    for x in [-r, r] {
        find("PLANE", [x, 38. - half, 0.6, x, 38. + half, 1.6]);
    }
    for x in [-2., 2.] {
        find("PLANE", [x, 9.287088, 0.6, x, start, 1.6]);
    }
    find("CYLINDER", [-r, 38. - half - r, 0.6, r, 38. - half, 1.6]);
    find("CYLINDER", [-r, 38. + half, 0.6, r, 38. + half + r, 1.6]);
    find("CYLINDER", [-2.1, -2.1, 1.6, 2.1, 2.1, 5.]);
    find("CYLINDER", [-0.8, -0.8, 0.6, 0.8, 0.8, 5.]);
    if wide {
        for tag in ["pitch_min", "pitch_max"] {
            assert_eq!(rows.next().unwrap(), format!("{tag} 0.150000 0.000000"));
        }
        assert_eq!(rows.next().unwrap(), "skew 0.000000 0.006017");
    }
    let free = if wide { 0.275 } else { 0.175 };
    assert_eq!(rows.next().unwrap(), "lost 0.000000");
    for (tag, gap, clash) in [
        ("center", free, 0.),
        ("turn_free", if wide { 0.009 } else { 0.042 }, 0.),
        ("turn_hit", 0., 0.009),
        ("near", free, 0.),
        ("far", free, 0.),
        ("bind", 0., if wide { 0.11 } else { 0.28 }),
        ("end", 0., if wide { 0.46 } else { 0.71 }),
        ("rail", 0.4, 0.),
        ("nominal", 0.46, 0.),
        ("spin", 0., 0.37),
        ("over", 0., 0.37),
        ("south", 4.12, 0.),
        ("north", 0.86, 0.),
        ("web", 0.365, 0.),
        ("spine", 0.42, 0.),
        ("post", 31.8, 0.),
    ] {
        let row: Vec<_> = rows.next().unwrap().split_whitespace().collect();
        assert_eq!(row.len(), 3);
        assert_eq!(row[0], tag);
        let (d, v) = (val(row[1]), val(row[2]));
        assert!(
            if clash > 0. {
                d == 0. && v >= clash
            } else {
                d >= gap && v == 0.
            },
            "measurement {tag}"
        );
    }
    assert!(rows.next().is_none());
    println!(
        "{} geometric bounds reproduced for the captured eye. Physical retention remains open.",
        if wide { "E6e" } else { "E6d" }
    );
}
