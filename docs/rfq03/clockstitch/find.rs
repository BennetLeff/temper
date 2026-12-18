// Coordinates in mm. Use all pad bounding boxes as conservative keepouts.
use std::{collections::BTreeMap, fs};
type Pt = (f64, f64);
fn distance(a: Pt, b: Pt) -> f64 {
    (a.0 - b.0).hypot(a.1 - b.1)
}
fn reach(p: Pt, a: Pt, b: Pt) -> f64 {
    let (x, y) = (b.0 - a.0, b.1 - a.1);
    if a == b {
        return distance(p, a);
    }
    let u = (((p.0 - a.0) * x + (p.1 - a.1) * y) / (x * x + y * y)).clamp(0., 1.);
    distance(p, (a.0 + u * x, a.1 + u * y))
}
fn outer(s: &str) -> bool {
    match s {
        "B.Cu" | "In3.Cu" => true,
        "F.Cu" | "In2.Cu" => false,
        _ => panic!("{s}"),
    }
}
fn main() {
    let mut grounds = vec![];
    let mut pads = vec![];
    let mut clock = vec![];
    let mut segments = vec![];
    let mut ends = BTreeMap::new();
    let geo = fs::read_to_string("geometry.tsv").unwrap();
    for line in geo.lines() {
        let f: Vec<_> = line.split_whitespace().collect();
        let n = |i: usize| f[i].parse::<f64>().unwrap() / 1e6;
        let (a, b) = ((n(2), n(3)), (n(4), n(5)));
        if matches!(f[0], "RTD_SCK" | "UI_SCK" | "J7_SCK") {
            let k = (f[0], f[2], f[3]);
            if f[1] == "via" {
                clock.push((k, a));
            } else {
                for i in [2, 4] {
                    ends.entry((f[0], f[i], f[i + 1]))
                        .or_insert_with(Vec::new)
                        .push(f[1]);
                }
            }
        }
        segments.push((a, b, n(6) / 2.));
    }
    let mut vias = 0;
    for line in fs::read_to_string("native.txt").unwrap().lines() {
        let f: Vec<_> = line.split_whitespace().collect();
        let n = |i: usize| f[i].parse::<f64>().unwrap() / 1e6;
        match f[0] {
            "via" => {
                vias += 1;
                if f[1] == "selv_gnd" && f[4] == "1" {
                    grounds.push((n(2), n(3)))
                }
            }
            "box" => pads.push(((n(1), n(2)), (n(3), n(4)))),
            _ => panic!(),
        }
    }
    assert_eq!((pads.len(), clock.len()), (1078, 24));
    assert_eq!(grounds.len(), 413 + vias - 1328);
    let mut targets = vec![];
    println!("net\tx_mm\ty_mm\tfrom\tto\tcross_plane\tground_x_mm\tground_y_mm\tgap_mm");
    for (k, p) in clock {
        let layers = &ends[&k];
        assert_eq!(layers.len(), 2);
        let change = outer(layers[0]) != outer(layers[1]);
        let q = *grounds
            .iter()
            .min_by(|&&a, &&b| distance(a, p).total_cmp(&distance(b, p)))
            .unwrap();
        let gap = distance(p, q);
        println!(
            "{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{gap:.6}",
            k.0, p.0, p.1, layers[0], layers[1], change as u8, q.0, q.1
        );
        if change && gap > 3.0 {
            targets.push((k.0, p));
        }
    }
    let mut out = String::new();
    for &(name, p) in &targets {
        let mut opts = vec![];
        let tracks = segments
            .iter()
            .copied()
            .filter(|&(a, b, r)| reach(p, a, b) < 5.5 + r)
            .collect::<Vec<_>>();
        for i in -90..=90 {
            for j in -90..=90 {
                let q = (p.0 + i as f64 / 20., p.1 + j as f64 / 20.);
                let d = distance(p, q);
                if d > 4.5 {
                    continue;
                }
                let mut min = 10f64;
                for &(a, b, r) in &tracks {
                    min = min.min(reach(q, a, b) - r - 0.30);
                    if min < 0.25 {
                        break;
                    }
                }
                if min < 0.25 {
                    continue;
                }
                for &((x, y), (u, v)) in &pads {
                    let z = (q.0.clamp(x, u), q.1.clamp(y, v));
                    min = min.min(distance(q, z) - 0.30);
                    if min < 0.25 {
                        break;
                    }
                }
                if min >= 0.25 {
                    opts.push((d - min.min(0.5), q, d, min))
                }
            }
        }
        opts.sort_by(|a, b| a.partial_cmp(b).unwrap());
        for (_, q, d, m) in &opts {
            out.push_str(&format!(
                "{name}\t{}\t{}\t{:.3}\t{:.3}\t{d:.6}\t{m:.6}\n",
                p.0, p.1, q.0, q.1
            ));
        }
        eprintln!("{name} {p:?} {} choices", opts.len());
    }
    fs::write("options.tsv", out).unwrap();
}
