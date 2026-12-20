// Inspect actual post-fill polygons along a fixed cut. Filled zone only, no pad/track credit.
use std::{env, fs};
struct Zone {
    net: String,
    pts: Vec<(f64, f64)>,
}
fn read(name: &str) -> Vec<Zone> {
    fs::read_to_string(name)
        .unwrap()
        .lines()
        .filter(|l| l.starts_with("zone\t"))
        .map(|l| {
            let mut cols = l.split('\t');
            cols.next();
            let net = cols.next().unwrap().to_string();
            cols.next();
            let pts = cols
                .map(|p| {
                    let (x, y) = p.split_once(',').unwrap();
                    (
                        x.parse::<f64>().unwrap() / 1e6,
                        y.parse::<f64>().unwrap() / 1e6,
                    )
                })
                .collect();
            Zone { net, pts }
        })
        .collect()
}
fn width(zones: &[Zone], net: &str, x: f64, y0: f64, y1: f64, flip: bool) -> f64 {
    let mut total = 0.;
    for z in zones.iter().filter(|z| z.net == net) {
        let mut crossings = vec![];
        let pts = &z.pts;
        for i in 0..pts.len() {
            let (mut u, mut v) = pts[i];
            let (mut a, mut b) = pts[(i + 1) % pts.len()];
            if flip {
                std::mem::swap(&mut u, &mut v);
                std::mem::swap(&mut a, &mut b);
            }
            if (u > x) != (a > x) {
                crossings.push(v + (x - u) * (b - v) / (a - u));
            }
        }
        crossings.sort_by(f64::total_cmp);
        assert_eq!(crossings.len() % 2, 0);
        for pair in crossings.chunks_exact(2) {
            total += (pair[1].min(y1) - pair[0].max(y0)).max(0.)
        }
    }
    total
}
fn main() {
    let files: Vec<_> = env::args().skip(1).map(|p| read(&p)).collect();
    for (net, flip, begin, end, lo, hi) in [
        ("n_filt", false, 126., 209., 24., 37.),
        ("sw_a", false, 117., 147., 37., 52.),
        ("hv_ret", false, 140., 150., 0., 13.2),
        ("hv_ret", true, 14., 26., 145., 162.),
        ("rect_n", false, 110., 117., 0., 14.),
        ("rect_p", false, 110., 117., 14., 25.),
        ("bus_p", true, 25., 39., 115., 161.),
    ] {
        print!(
            "{net} {} {begin}..{end} cross {lo}..{hi}:",
            if flip { "y" } else { "x" }
        );
        for f in &files {
            let (mut min, mut location) = (f64::INFINITY, 0.);
            for k in 0..(((end - begin) * 20.) as usize) {
                let at = begin + (k as f64 + 0.5) / 20.;
                let w = width(f, net, at, lo, hi, flip);
                if w < min {
                    min = w;
                    location = at;
                }
            }
            print!(" {min:.3} mm at {location:.3}.");
        }
        println!();
    }
}
