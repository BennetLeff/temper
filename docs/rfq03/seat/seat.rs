// Bounds for the *trial* aligned, rigid tab only. Dimensions in mm, except
// axial arithmetic in micrometres and KiCad source coordinates in nm.
use std::fs;
type Point = (f64, f64);
include!(env!("COUPON_READER"));

const PLAY: f64 = 0.35; // (2.7-2.0)/2
const STROKE: f64 = 0.025;
const EXTRA: f64 = 0.10; // additional XY allocation including placement
const R: f64 = 9.0;
const SIZE: f64 = 0.25;
const REG: f64 = 0.50;
fn close(a: f64, b: f64) {
    assert!((a - b).abs() < 1e-8, "{a} != {b}")
}
fn radius((x, y): Point) -> f64 {
    x.hypot(y)
}
fn weights((x, y): Point) -> [f64; 3] {
    let left = (28. - x) / 55.;
    let w = [(left - y / 11.) / 2., (left + y / 11.) / 2., 1. - left];
    assert!(w.iter().all(|a| *a >= 0.));
    close(w.iter().sum(), 1.);
    w
}
#[derive(Default, Debug)]
struct Face {
    corners: Vec<Point>,
    pads: Vec<Point>,
    // Horizontal courtyard sections at X = -3.35 in datum coordinates.
    levels: Vec<f64>,
}
fn read(tab: &str) -> ([Point; 3], [Face; 2]) {
    let mut faces = [Face::default(), Face::default()];
    let mut holes = vec![];
    for row in tab.lines() {
        let f = row.split_whitespace().collect::<Vec<_>>();
        assert_eq!(f.len(), 6);
        let mm = |i: usize| f[i].parse::<i64>().unwrap() as f64 / 1e6;
        let (x, y, u, v) = (mm(2) - 236., 63. - mm(3), mm(4) - 236., 63. - mm(5));
        if f[1] == "hole" {
            assert_eq!((x, y), (u, v));
            holes.push((x, y));
            continue;
        }
        let face = &mut faces[match f[0] {
            "C16" => 0,
            "U8" => 1,
            _ => panic!(),
        }];
        let box_points = [(x, y), (x, v), (u, y), (u, v)];
        if f[1].starts_with("pad") {
            face.pads.extend(box_points);
            continue;
        }
        match f[1] {
            "rect" => face.corners.extend(box_points),
            "line" => {
                assert!(x == u || y == v);
                face.corners.extend([(x, y), (u, v)])
            }
            _ => panic!(),
        }
        if x.min(u) <= -3.35 && x.max(u) >= -3.35 {
            face.levels.extend([y, v]);
        }
    }
    assert_eq!(holes, [(-27., -11.), (-27., 11.), (28., 0.)]);
    assert_eq!((faces[0].corners.len(), faces[1].corners.len()), (4, 24));
    assert_eq!((faces[0].pads.len(), faces[1].pads.len()), (8, 32));
    (holes.try_into().unwrap(), faces)
}
fn bound(face: &Face) -> (f64, f64, f64) {
    let mut min_w = 1.0_f64;
    let mut max_r = 0.0_f64;
    for &p in face.corners.iter().chain(face.pads.iter()) {
        min_w = weights(p).into_iter().fold(min_w, f64::min);
        max_r = max_r.max(radius(p));
    }
    let pad = face.pads.iter().copied().map(radius).fold(0., f64::max);
    (min_w, max_r + STROKE, pad)
}
fn required(r: f64) -> f64 {
    r + PLAY + EXTRA + SIZE + REG
}
fn gap(part: i32, film: i32) -> i32 {
    1780 - 100 - part - 100 - film
}
// Counter-tilt bound in board-local coordinates. The full E5 depth span
// divided by the smallest possible width of the support triangle bounds
// the norm of the affine depth gradient.
fn stress(face: &Face) -> (f64, f64, f64) {
    let eccentric = 3.;
    let min_width = 22. * 55. / 55f64.hypot(11.) - 2. * eccentric;
    assert!(min_width > 0.);
    let slope = 0.20 / min_width;
    let inset = face
        .corners
        .iter()
        .chain(face.pads.iter())
        .map(|&(x, y)| (x + 27.).min((28. - x - 5. * y.abs()) / 26f64.sqrt()))
        .fold(f64::INFINITY, f64::min)
        - EXTRA
        - STROKE;
    assert!(inset > 0.);
    (inset, slope, slope * (eccentric - inset).max(0.))
}
fn main() {
    let tab = fs::read_to_string(std::env::args().nth(1).unwrap()).unwrap();
    let (holes, [cap, sensor]) = read(&tab);
    let dxf = fs::read_to_string(
        "output/temper-knob-contract/wp2/r5.4-cap-only/build/coupon-5052-shop.dxf",
    )
    .unwrap();
    let (taps, pockets) = coupon(&dxf);
    assert_eq!(taps, [holes[0], holes[1], (29.5, 0.)]);
    let low = cap.levels.iter().copied().fold(f64::INFINITY, f64::min);
    let high = sensor
        .levels
        .iter()
        .copied()
        .fold(f64::NEG_INFINITY, f64::max);
    close(low, 2.02);
    close(high, 1.52);
    let dy = (low - high) / 2.;
    assert!(dy < PLAY);
    println!("At x=-3.350, C16 and U8 courtyard centerlines y={low:.3}/{high:.3} meet at {:.3} under opposite {dy:.3} translations",low-dy);
    for (name, face) in [("C16", cap), ("U8", sensor)] {
        let (inset, slope, loss) = stress(&face);
        let worst = if name == "C16" { 0.48 } else { 0.28 };
        assert!(worst - loss >= 0.28);
        println!("{name} inset {inset:.6}, slope bound {slope:.8}, displaced supports at film 0.200 gap {:.6}", worst-loss);
        let (w, r, pad) = bound(&face);
        assert!(w > 0. && required(r) < R);
        println!("{name} min weight {w:.8}, pad boxes R{pad:.6}, including courtyard stroke R{r:.6}, needs R{:.6}, trial reserve {:.6}",required(r),R-required(r));
    }
    let outer = R + SIZE + REG;
    let mut min_gap = f64::INFINITY;
    for p in &pockets {
        close(radius(*p), 18.);
        min_gap = min_gap.min(radius(*p) - 4.25 - outer);
    }
    let seat_gap = holes
        .into_iter()
        .map(|p| radius(p) - 2.5 - 0.1 - outer)
        .fold(f64::INFINITY, f64::min);
    assert!(min_gap > 0. && seat_gap > 0.);
    println!("Patch reaches R{outer:.3}, nearest of {} maximal pockets {min_gap:.3}, nearest of 3 floating spacers {seat_gap:.3}",pockets.len());
    for h in [0, 200, 480] {
        println!(
            "Film {h} um with adhesive, U8 gap {} um, C16 gap {} um",
            gap(1100, h),
            gap(900, h)
        );
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn displaced_support_planes() {
        let (holes, faces) = read(include_str!("front.tsv"));
        let directions = [(-3., 0.), (3., 0.), (0., -3.), (0., 3.)];
        let shift = |(x, y): Point, (u, v): Point| (x + u, y + v);
        for face in faces {
            let (_, slope, drop) = stress(&face);
            for a in directions {
                for b in directions {
                    for c in directions {
                        let p = shift(holes[0], a);
                        let q = shift(holes[1], b);
                        let r = shift(holes[2], c);
                        let (ax, ay, bx, by) = (q.0 - p.0, q.1 - p.1, r.0 - p.0, r.1 - p.1);
                        let det = ax * by - ay * bx;
                        for mask in 0..8 {
                            let h = |i: usize| if (mask >> i) & 1 == 1 { 1.88 } else { 1.68 };
                            let (dh, dg) = (h(1) - h(0), h(2) - h(0));
                            let (dx, dy) = ((dh * by - dg * ay) / det, (ax * dg - bx * dh) / det);
                            assert!(dx.hypot(dy) <= slope + 1e-9);
                            for &(x, y) in face.corners.iter().chain(face.pads.iter()) {
                                let z = h(0) + dx * (x - p.0) + dy * (y - p.1)
                                    - dx.hypot(dy) * (EXTRA + STROKE);
                                assert!(z >= 1.68 - drop - 1e-9);
                            }
                        }
                    }
                }
            }
        }
    }
    #[test]
    fn all_front_points_and_seat_corners() {
        let (holes, faces) = read(include_str!("front.tsv"));
        for face in faces {
            for p in face.pads.into_iter().chain(face.corners) {
                let w = weights(p);
                let sum = |a: [f64; 3]| (0..3).map(|i| a[i] * w[i]).sum::<f64>();
                close(sum(holes.map(|h| h.0)), p.0);
                close(sum(holes.map(|h| h.1)), p.1);
                for mask in 0..8 {
                    let h = sum(std::array::from_fn(|i| {
                        if (mask >> i) & 1 == 1 {
                            1.88
                        } else {
                            1.68
                        }
                    }));
                    assert!((1.67999999..1.88000001).contains(&h));
                }
            }
        }
    }
    #[test]
    #[should_panic]
    fn reject_extrapolation() {
        weights((28., 0.001));
    }
    #[test]
    fn limiting_translation() {
        let (_, faces) = read(include_str!("front.tsv"));
        let r = bound(&faces[0]).1;
        let p = faces[0]
            .corners
            .iter()
            .copied()
            .max_by(|a, b| radius(*a).total_cmp(&radius(*b)))
            .unwrap();
        let shift = STROKE + PLAY + EXTRA + REG;
        let far = radius((p.0 + shift * p.0 / radius(p), p.1 + shift * p.1 / radius(p)));
        close(far + SIZE, required(r));
        assert!(8. - SIZE < far && far < 9. - SIZE);
    }
    #[test]
    fn thickness_boundary() {
        assert_eq!(gap(1100, 479), 1);
        assert_eq!(gap(1100, 480), 0);
        assert_eq!(gap(900, 480), 200);
    }
}
