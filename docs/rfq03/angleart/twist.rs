// Rotate the *entire artwork* in the board plane, about the outline center.
// Inverse-transform the round drill into the fixed aperture frame. Board Y is
// down, so a positive CCW artwork rotation uses this inverse on drill offsets.
const PIVOT: XY = (123_000_000, 58_000_000);
fn inverse(x: f64, y: f64, deg: f64) -> (f64, f64) {
    let (s, c) = deg.to_radians().sin_cos();
    (x * c - y * s, x * s + y * c)
}

fn signed(a: Opening, via: XY, deg: f64) -> f64 {
    let (x, y) = inverse((via.0 - PIVOT.0) as f64, (via.1 - PIVOT.1) as f64, deg);
    let dx = (x + (PIVOT.0 - a.at.0) as f64).abs() - a.core.0 as f64;
    let dy = (y + (PIVOT.1 - a.at.1) as f64).abs() - a.core.1 as f64;
    dx.max(0.).hypot(dy.max(0.)) + dx.max(dy).min(0.) - (DRILL_R + a.radius) as f64
}

fn twist(holes: &Vias, openings: &[Opening]) {
    let mut out = File::create_new("twist.tsv").unwrap();
    writeln!(out,"scope\tlimit_mdeg\tlower_nm\twitness_gap_nm\twitness_mdeg\tland\tvia_x_nm\tvia_y_nm\tcontacts_minus\tcontacts_plus").unwrap();
    for (scope, side, layer, count, cross_net) in [
        ("Paste", "B", "Paste", 16, false),
        ("Mask", "B", "Mask", 76, false),
        ("RearOtherNet", "B", "Paste", 16, true),
        ("FrontOtherNet", "F", "Paste", 988, true),
    ] {
        let selected: Vec<_> = openings
            .iter()
            .filter(|a| a.side == side && a.layer == layer)
            .collect();
        assert_eq!((holes.len(), selected.len()), (1328, count));
        let limits: &[i32] = if cross_net {
            &[
                0, 50, 100, 150, 200, 245, 246, 250, 300, 350, 381, 382, 383, 400, 450, 500,
            ]
        } else {
            &[0, 25, 50, 75, 76, 77, 100, 125, 150, 200, 250]
        };
        for &limit in limits {
            let mut best = f64::INFINITY;
            let mut witness = None;
            let mut bound = f64::INFINITY;
            let mut touches = [0, 0];
            for &a in &selected {
                for (&v, &net) in holes {
                    if cross_net && !(Pair { a: *a, via: v, net }).different() {
                        continue;
                    }
                    let g = a.gap(v);
                    assert!((signed(*a, v, 0.) - g).abs() < 1e-5 && !a.touches(v, 0));
                    let r = ((v.0 - PIVOT.0) as f64).hypot((v.1 - PIVOT.1) as f64);
                    let end = limit as f64 / 1000.;
                    for (i, d) in [-end, end].into_iter().enumerate() {
                        touches[i] += usize::from(signed(*a, v, d) <= 0.);
                    }
                    // Signed distance to a rounded box is 1-Lipschitz. Discard
                    // only pairs whose entire arc is farther than a known pose.
                    if g - r * end.to_radians() > best {
                        continue;
                    }
                    let mut local = g;
                    let mut angle = 0.;
                    for k in -limit * 10..=limit * 10 {
                        let d = k as f64 / 10000.;
                        let z = signed(*a, v, d);
                        if z < local {
                            local = z;
                            angle = d;
                        }
                    }
                    if local < best {
                        best = local;
                        witness = Some((angle, a.id, v));
                    }
                    // Every point is within a half step of a sampled angle.
                    let arc = if limit == 0 {
                        0.
                    } else {
                        r * 0.00005_f64.to_radians()
                    };
                    bound = bound.min(local - arc);
                }
            }
            let (angle, id, v) = witness.unwrap();
            assert!(bound <= best && best - bound < 100.);
            // Outward rounding with a further 1 nm numerical reserve.
            writeln!(
                out,
                "{scope}\t{limit}\t{}\t{}\t{:.1}\t{id}\t{}\t{}\t{}\t{}",
                bound.floor() as i64 - 1,
                best.ceil() as i64 + 1,
                angle * 1000.,
                v.0,
                v.1,
                touches[0],
                touches[1]
            )
            .unwrap();
        }
    }
}

#[test]
fn inverse_direction() {
    let (x, y) = inverse(10., 4., 45.);
    assert!((x - 3. * 2f64.sqrt()).abs() < 1e-12 && (y - 7. * 2f64.sqrt()).abs() < 1e-12);
    let (x, y) = inverse(10., 4., 90.);
    assert!((x + 4.).abs() < 1e-12 && (y - 10.).abs() < 1e-12);
}
