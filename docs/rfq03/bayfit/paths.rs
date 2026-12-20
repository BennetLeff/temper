// Centerline paths through actual F/B segments. Vias change layers, no barrel
// length or IC delay included. J4 is plated so either launch layer is allowed.
use std::{cmp::Reverse, collections::BinaryHeap, env, fs};
#[derive(Clone, Copy)]
struct Pt {
    x: f64,
    y: f64,
    l: u8,
}
fn length(a: Pt, b: Pt) -> u64 {
    ((a.x - b.x).hypot(a.y - b.y) * 1e6).round() as u64
}
fn path(src: &str, net: &str, from: &str, to: &str) -> (f64, usize) {
    let mut nodes = Vec::new();
    let mut start = None;
    let mut end = None;
    let mut edges = vec![];
    for line in src.lines() {
        let t: Vec<_> = line.split_whitespace().collect();
        if t[1] != net {
            continue;
        }
        let pt = |i: usize, l| Pt {
            x: t[i].parse().unwrap(),
            y: t[i + 1].parse().unwrap(),
            l,
        };
        let i = nodes.len();
        match t[0] {
            "P" if t[2] == from || t[2] == to => {
                let port = if t[2] == from { &mut start } else { &mut end };
                assert!(port.replace(i).is_none());
                let p = pt(4, b'F');
                nodes.push(p);
                if t[3] == "X" {
                    nodes.push(Pt { l: b'B', ..p });
                    edges.push((i, i + 1, 0, 0));
                } else {
                    assert_eq!(t[3], "F");
                }
            }
            "T" => {
                assert!(matches!(t[2], "F" | "B" | "X"));
                let via = t[2] == "X";
                let a = pt(3, if via { b'F' } else { t[2].as_bytes()[0] });
                let b = pt(5, if via { b'B' } else { a.l });
                assert_eq!(via, length(a, b) == 0);
                nodes.extend([a, b]);
                edges.push((i, i + 1, length(a, b), usize::from(via)));
            }
            _ => (),
        }
    }
    let mut g = vec![vec![]; nodes.len()];
    let mut link = |i: usize, j: usize, l: u64, v: usize| {
        g[i].push((j, l, v));
        g[j].push((i, l, v));
    };
    for (i, j, l, v) in edges {
        link(i, j, l, v);
        // Explicit T junctions on a straight segment.
        if l == 0 {
            continue;
        }
        let a = nodes[i];
        let b = nodes[j];
        for (k, &p) in nodes.iter().enumerate() {
            if p.l != a.l || i == k || j == k {
                continue;
            }
            let (d, e) = (length(a, p), length(b, p));
            if d + e <= l + 1
                && ((a.x - p.x) * (b.y - a.y) - (a.y - p.y) * (b.x - a.x)).abs() < 1e-7
            {
                link(i, k, d, 0);
                link(j, k, e, 0);
            }
        }
    }
    for (i, &a) in nodes.iter().enumerate() {
        for (j, &b) in nodes[..i].iter().enumerate() {
            // At most the half diagonal of the 0.1 mm snap grid. Even the
            // narrowest track radius here exceeds this joining tolerance.
            if a.l == b.l && length(a, b) <= 70_711 {
                link(i, j, length(a, b), 0);
            }
        }
    }
    let mut dist = vec![(u64::MAX, usize::MAX); nodes.len()];
    let mut q = BinaryHeap::from([Reverse((0u64, 0usize, start.unwrap()))]);
    while let Some(Reverse((l, v, i))) = q.pop() {
        if dist[i] <= (l, v) {
            continue;
        }
        dist[i] = (l, v);
        if Some(i) == end {
            return (l as f64 / 1e6, v);
        }
        for &(j, d, n) in &g[i] {
            if (l + d, v + n) < dist[j] {
                q.push(Reverse((l + d, v + n, j)));
            }
        }
    }
    panic!("No centerline {net} {from} to {to}");
}
fn main() {
    println!("board\tchannel\tinput\tgate\tdriver\traw_mm\traw_vias\tgated_mm\tgated_vias\tsum_mm\tsum_vias");
    for dir in env::args().skip(1) {
        let src = fs::read_to_string(format!("{dir}/placed")).unwrap();
        for (n, j, k, d) in [
            ("ha", 5, 62, "U1.1"),
            ("la", 6, 63, "U1.2"),
            ("hb", 7, 64, "U2.1"),
            ("lb", 8, 65, "U2.2"),
        ] {
            let (a, v) = path(
                &src,
                &format!("pwm_{n}"),
                &format!("J4.{j}"),
                &format!("U{k}.1"),
            );
            let (b, w) = path(&src, &format!("g_{n}"), &format!("U{k}.4"), d);
            println!(
                "{dir}\t{n}\tJ4.{j}\tU{k}\t{d}\t{a:.2}\t{v}\t{b:.2}\t{w}\t{:.2}\t{}",
                a + b,
                v + w
            );
        }
    }
}
