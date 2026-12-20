// Split every segment at crossings of the saved filled ground outline.
// A projection onto ground is only a geometric observation, especially on F.Cu.
use std::{collections::BTreeMap, env, fs};
type Pt = (f64, f64);
fn sub(p: Pt, q: Pt) -> Pt {
    (p.0 - q.0, p.1 - q.1)
}
fn cross(a: Pt, b: Pt) -> f64 {
    a.0 * b.1 - a.1 * b.0
}
fn length(a: Pt, b: Pt, ring: &[Pt]) -> (f64, f64) {
    let d = sub(b, a);
    let mm = d.0.hypot(d.1);
    assert!(mm > 0.);
    // Intersect the infinite line a + t*d with a closed, fractured ring.
    // Half-open crossing handles shared vertices, duplicate cuts cancel.
    let mut ts = vec![];
    for (&p, &q) in ring.iter().zip(ring.iter().cycle().skip(1)) {
        let u = cross(d, sub(p, a));
        let v = cross(d, sub(q, a));
        if (u > 0.) != (v > 0.) {
            ts.push((cross(sub(p, a), sub(q, p)) / (v - u)).clamp(0., 1.));
        }
    }
    ts.sort_by(f64::total_cmp);
    assert_eq!(ts.len() % 2, 0);
    let covered = ts.chunks_exact(2).map(|t| t[1] - t[0]).sum::<f64>();
    (mm, mm * (1. - covered).clamp(0., 1.))
}
fn main() {
    let rect = [(0., 0.), (2., 0.), (2., 1.), (0., 1.)];
    assert_eq!(length((-1., 0.4), (3., 0.4), &rect), (4., 2.));
    assert_eq!(length((1., 2.), (1., -2.), &rect), (4., 3.));
    let hole = [
        (0., 0.),
        (2., 0.),
        (2., 2.),
        (0., 2.),
        (0., 1.),
        (0.5, 1.),
        (0.5, 1.5),
        (1.5, 1.5),
        (1.5, 0.5),
        (0.5, 0.5),
        (0.5, 1.),
        (0., 1.),
    ];
    assert_eq!(length((0., 1.25), (2., 1.25), &hole), (2., 1.));
    println!("board\tnet\tlayer\ttotal_mm\toutside_In2_ground_mm");
    for dir in env::args().skip(1) {
        let polys = fs::read_to_string(format!("{dir}/polys")).unwrap();
        let rings: Vec<_> = polys
            .lines()
            .filter_map(|r| r.strip_prefix("zone\tselv_gnd\t6\t"))
            .collect();
        assert_eq!(rings.len(), 1);
        let ring: Vec<Pt> = rings[0]
            .split_whitespace()
            .map(|p| {
                let (x, y) = p.split_once(',').unwrap();
                (
                    x.parse::<f64>().unwrap() / 1e6,
                    y.parse::<f64>().unwrap() / 1e6,
                )
            })
            .collect();
        let tracks = fs::read_to_string(format!("{dir}/placed")).unwrap();
        let mut results = BTreeMap::new();
        for line in tracks.lines().filter(|r| r.starts_with("T ")) {
            let t: Vec<_> = line.split_whitespace().collect();
            if !matches!(
                t[1],
                "pwm_ha" | "pwm_la" | "pwm_hb" | "pwm_lb" | "g_ha" | "g_la" | "g_hb" | "g_lb"
            ) || t[2] == "X"
            {
                continue;
            }
            assert!(matches!(t[2], "F" | "B"));
            let f = |i: usize| t[i].parse().unwrap();
            let (mm, bare) = length((f(3), f(4)), (f(5), f(6)), &ring);
            let pair = results.entry((t[1], t[2])).or_insert((0., 0.));
            pair.0 += mm;
            pair.1 += bare;
        }
        for ((name, layer), (total, bare)) in results {
            println!("{dir}\t{name}\t{layer}\t{total:.3}\t{bare:.3}");
        }
    }
}
