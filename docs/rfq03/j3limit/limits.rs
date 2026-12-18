// Linked to the pinned U177 reader and the U180 edge and interval bounds.

// Verify that an inward Y change strictly reduces the separation of
// these two material points over the entire 0.100 mm adjustment window.
fn vertical(rd: &mut Reader, p: &Body, angle: f64, sign: f64) -> f64 {
    writeln!(
        rd.send,
        "{} J3 {angle} {} {}",
        p.name,
        sign * angle,
        sign * 0.100
    )
    .unwrap();
    let [gap, x, y, z, u, v, w] = rd.read();
    assert!(((x - u).hypot(y - v).hypot(z - w) - gap).abs() < GUARD);
    assert!(sign * (y - v) > 0.100 + GUARD);
    gap
}

fn witness_edge(rd: &mut Reader, part: &Body, angle: f64) -> f64 {
    writeln!(rd.send, "{} edge {angle} 0 -0.100", part.name).unwrap();
    let [_, _, _, _, ymax, _] = rd.read();
    // STEP reverses board Y. The adapter moves the part toward the edge,
    // while the line moves from Y=20 to Y=20.1 in board coordinates.
    -ymax - 20.100
}

fn limits(mut rd: Reader, parts: &[Body], widths: &[f64], child: &mut std::process::Child) {
    let trial = match std::env::var("CASE").unwrap().as_str() {
        "register" => false,
        "rescue" => true,
        _ => panic!("unknown placement"),
    };
    let mut poses = String::from("angle_deg\tC43_edge_mm\tC44_edge_mm\tC44_J3_mm\tD3_J3_mm\n");
    let mut needed = String::from("angle_deg\ttarget_mm\tC44_um\tJ3_um\tD3_um\n");
    for (a, target) in [(0.250, 1.006505), (0.300, 1.), (0.320, 1.), (0.327, 1.)] {
        let fixed = witness_edge(&mut rd, &parts[1], a);
        let edge = witness_edge(&mut rd, &parts[2], a);
        let cap = vertical(&mut rd, &parts[2], a, 1.);
        let diode = vertical(&mut rd, &parts[5], a, -1.);
        poses += &format!("{a:.3}\t{fixed:.9}\t{edge:.9}\t{cap:.9}\t{diode:.9}\n");
        if !trial {
            // Fixed X, positive Y shifts up to 0.100 mm. At these poses
            // the witnesses on C44 and D3 are on opposite sides of J3.
            // Only increasing each vertical separation can improve all
            // three. Distance grows by at most the relative movement.
            let need = |gap: f64| {
                assert!(gap + GUARD < target);
                ((target - gap - GUARD) * 1000.).ceil() as u32
            };
            let c = need(edge);
            let j = c + need(cap);
            let d = j + need(diode);
            needed += &format!("{a:.3}\t{target:.6}\t{c}\t{j}\t{d}\n");
        }
        if trial {
            if a == 0.327 {
                assert!(cap + GUARD < 1.);
            } else {
                assert!(fixed.min(edge).min(cap).min(diode) > target + GUARD);
            }
        }
    }
    fs::write("poses.tsv", poses).unwrap();
    if trial {
        cover_all(&mut rd, parts, widths);
    } else {
        fs::write("required.tsv", needed).unwrap();
    }
    drop(rd);
    assert!(child.wait().unwrap().success());
}
