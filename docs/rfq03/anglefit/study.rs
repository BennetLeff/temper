// Compiled with the pinned U177 reader, rotation solver and pivot extraction.
// The U168 STEP process supplies the independently exported U168 control.
fn study(mut rd: Reader, parts: &[Body], widths: &[f64], child: &mut std::process::Child) {
    let trial = match std::env::var("VARIANT").unwrap().as_str() {
        "trial" => true,
        "U168" => false,
        _ => panic!("unknown variant"),
    };
    let mut samples = String::new();
    for (i, sign) in [(2, 1.), (5, -1.)] {
        for (angle, radius) in [
            (0.250, 0.100),
            (0.255, 0.100),
            (0.500, 0.100),
            (0.250, 0.101),
        ] {
            let dy = sign * radius;
            let beta = sign * angle;
            let gap = rd.gap([&parts[i], &parts[8]], [angle, beta], dy);
            samples += &format!(
                "{}\t{angle:.3}\t{beta:.3}\t{dy:.3}\t{:.3}\t{gap:.9}\n",
                parts[i].name, -dy
            );
            if trial && angle == 0.250 && radius == 0.100 {
                assert!(gap > 1. + GUARD);
            } else if !trial || angle == 0.500 || radius == 0.101 || i == 2 {
                assert!(gap + GUARD < 1.);
            }
        }
    }
    fs::write("poses.tsv", samples).unwrap();
    if trial {
        cover_all(&mut rd, parts, widths);
    }
    drop(rd);
    assert!(child.wait().unwrap().success());
}

fn cover_all(rd: &mut Reader, parts: &[Body], widths: &[f64]) {
    let mut results = String::from("angle_deg\tpart\tother\tleaves\tlower_mm\tafter_100_mm\n");
    println!("angle_deg\tpairs\tleaves\tlimiting_pair\tlower_mm\tafter_100_mm");
    for a in [0.0_f64, 0.250] {
        let floor = 1.200400;
        let mut lower = f64::INFINITY;
        let (mut pairs, mut count) = (0, 0);
        let mut key = String::new();
        for (i, p) in parts[..8].iter().enumerate() {
            let mut record = |name: &str, n: usize, d: f64| {
                results += &format!(
                    "{a:.3}\t{}\t{name}\t{n}\t{d:.9}\t{:.9}\n",
                    p.name,
                    d - 0.200
                );
                if d < lower {
                    lower = d;
                    key = format!("{}/{name}", p.name);
                }
                count += n;
                pairs += 1;
            };
            // At the straight edge, max rotated Y offset is bounded by
            // max Y + max |X| * angle (cos >= 0 and pivot inside the box).
            // Keep the original 0.100 mm allowance for edge variation too.
            assert!(a < 90.);
            record("edge", 1, p.edge - widths[i] * a.to_radians() - GUARD);
            for q in &parts[i + 1..] {
                let (n, d) = rd.cover([p, q], a, floor);
                record(q.name, n, d);
            }
        }
        assert!(pairs == 44 && lower > floor);
        println!(
            "{a:.3}\t{pairs}\t{count}\t{key}\t{lower:.9}\t{:.9}",
            lower - 0.2
        );
    }
    fs::write("coverage.tsv", results).unwrap();
}
