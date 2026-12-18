//! Pinned RFQ03 profiles against two separate mechanical donors, in mm.
use std::{f64::consts::PI, fs};

type Point = (f64, f64);
fn dist(a: Point, b: Point) -> f64 {
    (a.0 - b.0).hypot(a.1 - b.1)
}
fn close(a: f64, b: f64) {
    assert!((a - b).abs() < 1e-7, "{a} != {b}");
}
fn file(path: &str) -> String {
    fs::read_to_string(path).unwrap()
}
fn board(name: &str) -> String {
    file(&format!(
        "worktrees/ctrl-c51/zapote/ui-board/pcb/{name}.kicad_pcb"
    ))
    .split_whitespace()
    .collect::<Vec<_>>()
    .join(" ")
}

// Read the actual shop DXF. Omit annotations, block definitions and outline.
fn coupon(dxf: &str) -> (Vec<Point>, Vec<Point>) {
    let lines: Vec<_> = dxf.lines().map(str::trim).collect();
    assert!(lines.windows(3).any(|w| w == ["$INSUNITS", "70", "4"]));
    assert_eq!(lines.len() % 2, 0);
    let pairs: Vec<_> = lines.chunks_exact(2).map(|p| (p[0], p[1])).collect();
    let mut taps = vec![];
    let mut pockets = vec![];
    let mut active = false;
    for (i, &pair) in pairs.iter().enumerate() {
        match pair {
            ("2", "ENTITIES") => active = true,
            ("0", "ENDSEC") => active = false,
            ("0", "CIRCLE") if active => {
                let fields: Vec<_> = pairs[i + 1..].iter().take_while(|p| p.0 != "0").collect();
                let get = |code: &str| fields.iter().find(|f| f.0 == code).unwrap().1;
                let num = |code| get(code).parse::<f64>().unwrap();
                let center = (num("10"), num("20"));
                close(num("30"), 0.);
                match get("8") {
                    "TAP_REAR" => {
                        close(num("40"), 0.8);
                        taps.push(center)
                    }
                    "POCKET_BLIND_REAR" => {
                        close(num("40"), 4.2);
                        pockets.push(center)
                    }
                    _ => panic!("unexpected circle"),
                }
            }
            _ => (),
        }
    }
    assert_eq!((taps.len(), pockets.len()), (3, 10));
    taps.sort_by(|a, b| a.partial_cmp(b).unwrap());
    (taps, pockets)
}

fn span(points: &[Point]) -> f64 {
    points
        .iter()
        .flat_map(|&a| points.iter().map(move |&b| dist(a, b)))
        .fold(0., f64::max)
}

// Minimum signed distance from the drill datum to all inward half-planes.
// Preserve the integer-grid serialization of each polygon rather than
// substituting the ideal radius of its nominal circle.
fn inradius(pcb: &str, id: &str, center: Point) -> f64 {
    let zone = pcb
        .split_once(&format!("(name \"{id}_keepout\")"))
        .unwrap()
        .1;
    let (rules, ring) = zone.split_once("(polygon (pts ").unwrap();
    for rule in [
        "tracks not_allowed",
        "vias not_allowed",
        "copperpour not_allowed",
    ] {
        assert!(rules.contains(rule));
    }
    let mut points: Vec<Point> = ring
        .split_once(" ) )")
        .unwrap()
        .0
        .split("(xy ")
        .skip(1)
        .map(|s| {
            let (x, y) = s.split_once(')').unwrap().0.split_once(' ').unwrap();
            (
                x.parse::<f64>().unwrap() - center.0,
                y.parse::<f64>().unwrap() - center.1,
            )
        })
        .collect();
    assert_eq!(points.len(), 192);
    points.push(points[0]);
    points
        .windows(2)
        .map(|p| {
            let (a, b) = (p[0], p[1]);
            let d = (a.1 * b.0 - a.0 * b.1) / dist(a, b);
            assert!(d > 0.);
            d
        })
        .fold(f64::INFINITY, f64::min)
}

fn tab() {
    let pcb = board("tab");
    let holes: Vec<_> = pcb
        .split("(footprint ")
        .skip(1)
        .filter(|fp| fp.starts_with("\"Temper_UI_holes:NPTH_2.7mm\""))
        .collect();
    assert_eq!(holes.len(), 3);
    let mut pattern = Vec::new();
    for n in 1..=3 {
        let label = format!("(property \"Reference\" \"H{n}\"");
        let fp = holes.iter().find(|s| s.contains(&label)).unwrap();
        assert!(fp.contains("np_thru_hole circle (at 0 0) (size 2.7 2.7) (drill 2.7)"));
        let at = fp.split_once("(at ").unwrap().1.split_once(')').unwrap().0;
        let (x, y) = at.split_once(' ').unwrap();
        // UI floorplan to KiCad x=u+126, y=116-v. Axis at (110,53).
        pattern.push((
            x.parse::<f64>().unwrap() - 236.,
            63. - y.parse::<f64>().unwrap(),
        ));
    }
    assert_eq!(pattern, [(-27., -11.), (-27., 11.), (28., 0.)]);
    let dxf = file("output/temper-knob-contract/wp2/r5.4-cap-only/build/coupon-5052-shop.dxf");
    let (taps, pockets) = coupon(&dxf);
    assert_eq!(taps, [(-27., -11.), (-27., 11.), (29.5, 0.)]);
    let play = 1.35 - 1.;
    println!("A1-Q1 against WP2 r5.4-cap-only, nominal mm");
    for (i, (&p, &t)) in pattern.iter().zip(&taps).enumerate() {
        let gap = dist(p, t);
        println!(
            "H{} PCB {p:?}, tap {t:?}, offset {gap:.3}, M2 radial reserve {:.3}",
            i + 1,
            play - gap
        );
    }
    // Rigid motion preserves pattern diameter. Neither a new datum nor
    // a permutation can bridge a span difference beyond two radial plays.
    let diff = span(&taps) - span(&pattern);
    assert!(diff > 2. * play);
    println!(
        "Spans PCB {:.6}, taps {:.6}, mismatch {diff:.6}, available {:.3}, short {:.6}",
        span(&pattern),
        span(&taps),
        2. * play,
        diff - 2. * play
    );
    // The H1/H2 midpoint can move by at most one radial clearance.
    // Its distance to H3 cannot change under a rigid motion.
    let median = |p: &[Point]| dist(((p[0].0 + p[1].0) / 2., (p[0].1 + p[1].1) / 2.), p[2]);
    let mismatch = median(&taps) - median(&pattern);
    let fixed = mismatch - play;
    let free = mismatch - 2. * play;
    println!("Inward H3 tap correction to first tangency, fixed axis {fixed:.3}, floating axis {free:.3}");
    for (dx, correction) in [(0., fixed), (play, free)] {
        let residual = |shift: f64| {
            pattern
                .iter()
                .zip(&taps)
                .enumerate()
                .map(|(i, (&p, &t))| {
                    dist(
                        (p.0 + dx, p.1),
                        (t.0 - if i == 2 { shift } else { 0. }, t.1),
                    )
                })
                .fold(0., f64::max)
        };
        close(residual(correction), play);
        assert!(residual(correction - 0.001) > play);
    }
    assert!(pcb.contains("gr_line (start 268 47) (end 268 79) (stroke (width 0.1) (type default) ) (layer \"Edge.Cuts\")"));
    let wall = |x: f64| 32. - x - 1.35;
    let max_board_shift = wall(pattern[2].0) - 2.;
    assert!(max_board_shift < free);
    println!("H3 board shift limit for 2 mm web {max_board_shift:.3}, web at first floating fit {:.3}, first fixed fit {:.3}, concentric {:.3}",wall(28.+free),wall(28.+fixed),wall(taps[2].0));
    // Even a slot with a different shape needs to admit the far edge of
    // the shaft. H1/H2 constrain the angle via the 22 mm separation.
    let min_cos = (1. - (2. * play / 22.).powi(2)).sqrt();
    let min_x = -27. - play + median(&taps) * min_cos;
    assert!(min_x + 1. > 30.);
    println!(
        "H1/H2-constrained H3 shaft outward edge at least {:.6}, stock limit +30.000",
        min_x + 1.
    );
    // Move the A5 tap only, in memory. Re-read the actual shop geometry.
    let edited = dxf.replacen("\n29.5\n 20\n0.0\n", "\n28.0\n 20\n0.0\n", 1);
    let (proposed, unchanged) = coupon(&edited);
    assert_eq!(unchanged, pockets);
    assert_eq!(pattern, proposed);
    let h = proposed[2];
    let nearest = pockets
        .iter()
        .map(|&p| dist(h, p))
        .fold(f64::INFINITY, f64::min);
    println!("Conditional H3 tap at +28.0, R2.5 spacer to pocket {:.3}, R25 reserve {:.3}, board edge {:.3}",nearest-4.2-2.5,h.0-25.-2.5,32.-h.0-2.5);
    let spacer_play = 1.1 - 1.;
    let margin = h.0 - 25. - 2.5 - spacer_play;
    let board_radius = 2.5 + spacer_play + play;
    let limit = inradius(&pcb, "H3", (264., 63.));
    println!("Including spacer play {spacer_play:.3}, R25 reserve {margin:.3}, pocket {:.3}, worst occupied board radius {board_radius:.3}, spare in 192-gon {:.6}",nearest-4.2-2.5-spacer_play,limit-board_radius);
    assert!(margin > 0. && board_radius < limit);
    for (name, t, s) in [
        ("thick", 1.76, 1.88),
        ("nominal", 1.60, 1.78),
        ("thin", 1.44, 1.68),
    ] {
        let pen = 4. - t - s;
        println!("M2x4 {name} stack, grip {:.3}, penetration {pen:.3}, to bore bottom {:.3}, after tip chamfer {:.3} pitches",t+s,1.02-pen,(pen-0.2)/0.4);
    }
}

// Only these 3D circles of the pinned OCCT exports. Follow references to the
// placement and center, not the duplicated 2D curves in the surface UV space.
fn circle(step: &str, id: u32, r: f64) -> Point {
    assert!(step.contains("SI_UNIT(.MILLI.,.METRE.)"));
    let entity = |id: u32, tag: &str| {
        let prefix = format!("#{id} = {tag}('',");
        step.lines()
            .find_map(|line| line.strip_prefix(&prefix))
            .unwrap()
            .strip_suffix(");")
            .unwrap()
    };
    let index = |s: &str| s.strip_prefix('#').unwrap().parse::<u32>().unwrap();
    let (axis, radius) = entity(id, "CIRCLE").split_once(',').unwrap();
    close(radius.parse().unwrap(), r);
    let point = entity(index(axis), "AXIS2_PLACEMENT_3D")
        .split_once(',')
        .unwrap()
        .0;
    let xyz = entity(index(point), "CARTESIAN_POINT");
    let v: Vec<f64> = xyz
        .trim_matches(['(', ')'])
        .split(',')
        .map(|s| s.parse().unwrap())
        .collect();
    close(v[0], -104.);
    (v[1], v[2])
}

// Radius r footprint, centered notch of radius a, outer PCB edge x=-edge.
// x>=0 is a half-annulus. For x<0 integrate the surviving width outside
// the two straight slot sides, capped by the distance to the PCB edge.
fn area(r: f64, a: f64, edge: f64) -> f64 {
    let split = a.max((r * r - edge * edge).max(0.).sqrt());
    let primitive = |y: f64| 0.5 * (y * (r * r - y * y).max(0.).sqrt() + r * r * (y / r).asin());
    PI * (r * r - a * a) / 2. + 2. * (edge * (split - a) + primitive(r) - primitive(split))
}

fn check_notch(pcb: &str) {
    for feature in [
        "gr_line (start 22 54.3) (end 20 54.3)",
        "gr_line (start 20 57.7) (end 22 57.7)",
        "gr_arc (start 22 54.3) (mid 23.7 56) (end 22 57.7)",
        "gr_line (start 20 54.3) (end 20 20)",
        "gr_line (start 20 101) (end 20 57.7)",
    ] {
        let suffix = pcb.split_once(feature).expect("H5 edge").1;
        assert!(suffix.starts_with(" (stroke (width 0.1) (type default) ) (layer \"Edge.Cuts\")"));
    }
}
fn ui() {
    let pcb = board("ui");
    check_notch(&pcb);
    let donor = |part: &str| {
        file(&format!(
            "output/temper-manufacturing-r43/STEP/parts/controls_{part}.step"
        ))
    };
    let screw = donor("ui_board_M3_screws");
    let boss = donor("open_OLED_carrier");
    let seat = circle(&screw, 25, 2.75);
    close(dist(seat, circle(&screw, 116, 1.5)), 0.);
    close(dist(seat, circle(&screw, 80, 2.75)), 3.);
    let tip = circle(&screw, 152, 1.5);
    let face = circle(&boss, 2414, 3.);
    let root = circle(&boss, 711, 3.);
    close(dist(seat, face), 1.6);
    close(dist(face, root), 8.);
    close(dist(seat, root), 9.6);
    close(dist(seat, tip) + dist(tip, root), 9.6);
    close(dist(seat, tip), 6.6);
    println!("UI-K3 H5 against R43, nominal mm");
    println!(
        "STEP shaft {:.3}, projected into boss {:.3}, BOM M3x6 projects {:.3}",
        dist(seat, tip),
        dist(face, tip),
        6. - dist(seat, face)
    );
    for r in [2.75, 3., 3.5] {
        let full = PI * (r * r - 1.7 * 1.7);
        let stock = area(r, 1.7, 2.);
        println!("OD {:.2}, intact annulus {full:.6} mm2, H5 stock {stock:.6} mm2 ({:.2}%), overhang {:.3} mm",2.*r,100.*stock/full,r-2.);
    }
    let play = 1.7 - 1.5;
    let limit = inradius(&pcb, "H5", (22., 56.));
    println!("H5 keepout inradius {limit:.6}, at 0.2 offset head reserve {:.6}, boss reserve {:.6}, washer overrun {:.6}",limit-2.75-play,limit-3.-play,3.5+play-limit);
    assert!(limit > 3. + play && limit < 3.5);
    let offset = 2.3;
    let disk = 0.375;
    let notch = offset - play - disk - 1.7;
    let head = 2.75 - offset - disk;
    assert!(notch > 0. && head > 0. && 2.0 > play + disk);
    println!("Two R{disk} patches at Y +/-{offset} from shaft, radial play {play:.3}, notch reserve {notch:.3}, head reserve {head:.3}");
}
fn main() {
    tab();
    ui();
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    #[should_panic(expected = "H5 edge")]
    fn notch_must_be_open() {
        let pcb = board("ui").replace("(mid 23.7 56)", "(mid 20.3 56)");
        check_notch(&pcb);
    }
    #[test]
    #[should_panic(expected = "unexpected circle")]
    fn no_pilot_reclassification() {
        let dxf = file("output/temper-knob-contract/wp2/r5.4-cap-only/build/coupon-5052-shop.dxf");
        coupon(&dxf.replace("TAP_REAR", "TAP_FRONT"));
    }
    #[test]
    fn contour_against_vertical_slices() {
        // Independent integration in X, unlike the closed form in Y.
        for r in [2.75_f64, 3., 3.5] {
            let width = (r + 2.) / 100000.;
            let mut total = 0.;
            for i in 0..100000 {
                let x = -2. + (i as f64 + 0.5) * width;
                let slot = if x < 0. {
                    1.7
                } else {
                    (1.7_f64.powi(2) - x * x).max(0.).sqrt()
                };
                total += 2. * width * ((r * r - x * x).sqrt() - slot).max(0.);
            }
            assert!((total - area(r, 1.7, 2.)).abs() < 1e-5);
        }
    }
    #[test]
    fn rigid_translation_preserves_span() {
        close(
            span(&[(-27., -11.), (-27., 11.), (28., 0.)]),
            span(&[(12., -25.), (-10., -25.), (1., 30.)]),
        );
    }
}
