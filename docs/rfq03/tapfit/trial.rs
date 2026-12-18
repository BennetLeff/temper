// Input readers adapted from ../fasteners/fit.rs. Keep all geometry in memory.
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
    let target = pattern[2];
    let limit = inradius(&pcb, "H3", (264., 63.));
    let mut inputs = String::new();
    for (x, y) in taps.iter().chain(&pockets).chain([target].iter()) {
        inputs.push_str(&format!("{x} {y}\n"));
    }
    use std::io::Write;
    use std::process::{Command, Stdio};
    let mut occt = Command::new(std::env::args().nth(1).unwrap())
        .args([
            "output/temper-knob-contract/wp2/r5.4-cap-only/build/fascia-coupon-5052.step",
            "output/temper-knob-contract/wp2/r5.4-cap-only/STEP/a54cap-coupon.step",
        ])
        .stdin(Stdio::piped())
        .spawn()
        .unwrap();
    occt.stdin
        .take()
        .unwrap()
        .write_all(inputs.as_bytes())
        .unwrap();
    assert!(occt.wait().unwrap().success());
    screen(&pockets, target, limit);
}
fn main() {
    tab()
}
fn disk_budget(center: Point, pockets: &[Point], limit: f64) -> [f64; 5] {
    let nearest = pockets
        .iter()
        .map(|p| dist(center, *p))
        .fold(f64::INFINITY, f64::min);
    // Maximum centered boss radius after allowing spacer radial play.
    [
        nearest - 4.25 - 0.1,
        dist(center, (0., 0.)) - 25. - 0.1,
        32. - center.0 - 0.35 - 0.1,
        limit - 0.35 - 0.1,
        55. - center.0 - 0.1,
    ]
}
fn screen(pockets: &[Point], target: Point, limit: f64) {
    let nearest = pockets
        .iter()
        .map(|p| dist(target, *p))
        .fold(f64::INFINITY, f64::min);
    close(nearest, 10.);
    let caps = disk_budget(target, pockets, limit);
    let r = caps.iter().copied().fold(f64::INFINITY, f64::min);
    assert!(r > 2.5 && r < 2.55);
    println!(
        "+28 pilot/thread envelope to max pocket {:.3}/{:.3} | max pocket to floating PEEK {:.3}",
        nearest - 4.25 - 0.8,
        nearest - 4.25 - 1.,
        caps[0] - 2.5
    );
    println!("limiting PEEK radii pocket/R25/tab edge/zone/panel edge {caps:.6?} | diameter ceiling {:.6}",2.*r);
    println!(
        "radial mark corridor {:.3}..{:.3} (zero process reserve)",
        18. + 4.25,
        target.0 - 2.5 - 0.1
    );
    let sheet =
        110. * 80. * 3. - 10. * PI * 4.2 * 4.2 * 1.5 - 3. * PI * 0.8 * 0.8 * (1.02 + 0.48 / 3.);
    assert!((sheet - 25561.616992_f64).abs() < 0.0000005);
    println!(
        "analytic panel volume {sheet:.6} mm3 | overlap width {:.3}",
        2. * 0.8 - dist(target, (29.5, 0.))
    );
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn pocket_direction() {
        let test = |x| disk_budget((28., 0.), &[(18., 0.), (x, 0.)], 3.)[0] - 2.5;
        close(test(12.), 3.15);
        close(test(21.15), 0.);
        assert!(test(21.151) < 0.);
    }
    #[test]
    fn pilot_lens() {
        let r: f64 = 0.8;
        let d: f64 = 1.5;
        let lens = 2. * r * r * (d / (2. * r)).acos() - d * (r * r - d * d / 4.).sqrt();
        assert!((lens * 1.02 - 0.038104).abs() < 0.0000005);
    }
    #[test]
    #[should_panic]
    fn wrong_pilot() {
        let dxf = file("output/temper-knob-contract/wp2/r5.4-cap-only/build/coupon-5052-shop.dxf");
        coupon(&dxf.replace("\n0.8\n", "\n0.9\n"));
    }
}
