// Two signal layers, through vias, fixed placement. KiCad owns fill and final DRC.
use std::{
    cmp::Reverse,
    collections::{BTreeMap, BinaryHeap},
    fs,
};
const W: usize = 2901;
const NN: usize = W * 1401;
type Pt = (f64, f64);
type Site = (usize, usize);
fn point(i: usize) -> Pt {
    ((i % W) as f64 / 10., (i % NN / W) as f64 / 10. + 50.)
}
fn id(p: Pt) -> usize {
    (p.0 * 10.).round() as usize + W * ((p.1 - 50.) * 10.).round() as usize
}
fn len(a: usize, b: usize) -> usize {
    let x = (a % W).abs_diff(b % W);
    let y = (a % NN / W).abs_diff(b % NN / W);
    10 * x.max(y) + 4 * x.min(y)
}
fn group(n: &str) -> usize {
    match n {
        "obs_hvin" | "obs_hldo" | "obs_in" | "obs_div_a" | "obs_div_b" | "obs_div_c" | "bus_p"
        | "hv_ret" => 2,
        "fet_bias_a" | "fet_bias_b" | "fet_g_a" | "fet_g_b" | "field_24" | "field_k"
        | "field_led" | "field_ref" | "field_ret" | "mirror_led_a" | "mirror_led_b" | "nc_a"
        | "nc_b" | "sink_a" | "sink_b" => 1,
        _ => 0,
    }
}
fn region(group: usize, p: Pt) -> bool {
    let (x, y) = p;
    if !(1.0..=289.).contains(&x) || !(56.0..=189.).contains(&y) {
        return false;
    }
    match group {
        2 => x >= 224.0 && (y >= 148.0 || (x >= 253.0 && y >= 105.6)),
        1 => (139.0..=189.0).contains(&x) && y >= 162.2,
        _ => {
            x <= 215.0
                && (y >= 127. || (x <= 82.0 && y >= 61. && !(x >= 38. && x <= 57. && y < 126.)))
                && (y <= 139. || x <= 133. || x >= 195. || y <= 156.8)
        }
    }
}
struct Board {
    occ: Vec<u16>,
    via: Vec<u16>,
    dist: Vec<usize>,
    prev: Vec<usize>,
    touched: Vec<usize>,
    routes: Vec<String>,
}
fn own(v: &mut u16, n: u16) {
    if *v == 0 {
        *v = n
    } else if *v != n {
        *v = u16::MAX
    }
}
fn free(v: u16, n: u16) -> bool {
    v == 0 || v == n
}
impl Board {
    fn mark(&mut self, n: u16, l: usize, a: Pt, b: Pt, size: Pt, pad: bool) {
        let (w, h) = size;
        if a.1.max(b.1) + h < 49. {
            return;
        }
        let dx = b.0 - a.0;
        let dy = b.1 - a.1;
        for y in (((a.1.min(b.1) - h - 50.8) * 10.) as usize)
            ..=(((a.1.max(b.1) + h - 49.2) * 10.) as usize).min(1400)
        {
            for x in (((a.0.min(b.0) - w - 0.8) * 10.) as usize)
                ..=(((a.0.max(b.0) + w + 0.8) * 10.) as usize).min(W - 1)
            {
                let i = y * W + x;
                let (u, v) = point(i);
                let rx = u - a.0;
                let ry = v - a.1;
                let d = if pad {
                    (rx.abs() - w).max(0.).hypot((ry.abs() - h).max(0.))
                } else {
                    let s = ((rx * dx + ry * dy) / (dx * dx + dy * dy).max(1e-10)).clamp(0., 1.);
                    (rx - s * dx).hypot(ry - s * dy) - w
                };
                if d < 0.312 {
                    if l == 0 || l == 2 {
                        own(&mut self.occ[i], n)
                    }
                    if l == 1 || l == 2 {
                        own(&mut self.occ[i + NN], n)
                    }
                }
                if d < 0.52 {
                    own(&mut self.via[i], if pad || l == 2 { u16::MAX } else { n })
                }
            }
        }
    }
    fn add(&mut self, n: u16, name: &str, a: usize, b: usize) {
        let l = if a / NN != b / NN { 2 } else { a / NN };
        let p = point(a);
        let q = point(b);
        self.routes.push(format!(
            "{} {} {:.1} {:.1} {:.1} {:.1}",
            name,
            ["F", "B", "V"][l],
            p.0,
            p.1,
            q.0,
            q.1
        ));
        self.mark(
            n,
            l,
            p,
            q,
            if l == 2 { (0.3, 0.3) } else { (0.1, 0.1) },
            false,
        )
    }
    fn find(&mut self, n: u16, name: &str, from: Site, to: Option<Site>) -> bool {
        for i in self.touched.drain(..) {
            self.dist[i] = usize::MAX
        }
        let group = group(name);
        let mut q = BinaryHeap::new();
        for l in 0..2 {
            let i = from.0 + l * NN;
            if (from.1 == l || from.1 == 2) && free(self.occ[i], n) {
                self.dist[i] = 0;
                self.prev[i] = i;
                self.touched.push(i);
                q.push(Reverse((0, 0, i)))
            }
        }
        let mut count = 0;
        while let Some(Reverse((_, g, i))) = q.pop() {
            if g > self.dist[i] {
                continue;
            }
            count += 1;
            if count > 2500000 {
                break;
            }
            let via = free(self.via[i % NN], n)
                && free(self.occ[i % NN], n)
                && free(self.occ[i % NN + NN], n);
            let done = if let Some((t, l)) = to {
                t == i % NN && (l == 2 || l == i / NN)
            } else {
                let (x, y) = point(i);
                via && y >= 133.0 && x < 213.5 && (x < 133.0 || x > 195. || y < 156.5) && g < 350
            };
            if done {
                if to.is_none() {
                    self.add(n, name, i, i + NN)
                }
                let mut hi = i;
                let mut j = i;
                while self.prev[j] != j {
                    let k = self.prev[j];
                    let m = self.prev[k];
                    if m == k || k as isize - j as isize != m as isize - k as isize {
                        self.add(n, name, hi, k);
                        hi = k;
                    }
                    j = k;
                }
                return true;
            }
            if to.is_none() && g >= 350 {
                continue;
            }
            for (k, delta) in [
                1,
                -1,
                W as isize,
                -(W as isize),
                W as isize + 1,
                W as isize - 1,
                1 - W as isize,
                -1 - W as isize,
                if i >= NN { -(NN as isize) } else { NN as isize },
            ]
            .iter()
            .enumerate()
            {
                if k == 8 && (!via || to.is_none()) {
                    continue;
                }
                let j = (i as isize + delta) as usize;
                if group == 0
                    && point(j).1 < if point(j).0 < 29. { 123. } else { 126.8 }
                    && !name.ends_with("-driver_dis")
                {
                    continue;
                }
                if !region(group, point(j)) || !free(self.occ[j], n) {
                    continue;
                }
                let step = if k == 8 {
                    340
                } else if k >= 4 {
                    14
                } else {
                    10
                };
                let bend = if i == self.prev[i] || i as isize - self.prev[i] as isize == *delta {
                    0
                } else {
                    12
                };
                let cost = g + step + bend;
                if cost >= self.dist[j] {
                    continue;
                }
                if self.dist[j] == usize::MAX {
                    self.touched.push(j)
                }
                self.dist[j] = cost;
                self.prev[j] = i;
                q.push(Reverse((
                    cost + to.map_or(0, |(t, _)| len(j, t) * 11 / 10),
                    cost,
                    j,
                )));
            }
        }
        eprintln!("explored {count}");
        false
    }
}
fn main() {
    let mut b = Board {
        occ: vec![0; 2 * NN],
        via: vec![0; NN],
        dist: vec![usize::MAX; 2 * NN],
        prev: vec![0; 2 * NN],
        touched: vec![],
        routes: vec![],
    };
    let mut nets = BTreeMap::new();
    let mut sites: BTreeMap<&str, Vec<Site>> = BTreeMap::new();
    let geo = fs::read_to_string("geo").unwrap();
    for row in geo.lines() {
        let f: Vec<_> = row.split_whitespace().collect();
        if !matches!(f[0], "P" | "T") {
            continue;
        }
        let name = f[1];
        let next = nets.len() as u16 + 1;
        let n = *nets.entry(name).or_insert(next);
        let x = |i: usize| f[i].parse::<f64>().unwrap();
        let layer = |s: &str| match s {
            "F" => 0,
            "B" => 1,
            "X" => 2,
            _ => 3,
        };
        if f[0] == "P" {
            let pt = (x(4), x(5));
            let l = if f[2] == "R76.2" { 2 } else { layer(f[3]) };
            b.mark(n, l, pt, pt, (x(6) * 0.5, x(7) * 0.5), true);
            if (f[8] == "1" && !matches!(name, "l_filt" | "bridge_feed"))
                || matches!(
                    f[2],
                    "J4.1"
                        | "J4.5"
                        | "J4.6"
                        | "J4.7"
                        | "J4.8"
                        | "J4.9"
                        | "U25.4"
                        | "TP18.1"
                        | "TP19.1"
                        | "R73.2"
                        | "R76.2"
                        | "TP12.1"
                        | "C42.1"
                        | "C42.2"
                        | "D3.1"
                        | "D17.2"
                )
            {
                if matches!(f[2], "U71.2" | "U71.4" | "U71.7") {
                    let v = id((226.2, pt.1));
                    b.add(n, name, id(pt), v);
                    b.add(n, name, v, v + NN);
                    sites.entry(name).or_default().push((v, 1));
                } else {
                    sites.entry(name).or_default().push((id(pt), l));
                }
            }
        } else {
            let a = (x(3), x(4));
            let c = (x(5), x(6));
            let l = layer(f[2]);
            b.mark(n, l, a, c, (x(7) * 0.5, x(7) * 0.5), false);
            if c.1 == 140. && matches!(name, "permit_safe" | "g_ha" | "g_la" | "g_hb" | "g_lb") {
                sites.entry(name).or_default().push((id(c), l))
            }
        }
    }
    for (name, ends) in &sites {
        for &(i, l) in ends {
            if !(0..2).any(|z| (l == 2 || l == z) && free(b.occ[i + z * NN], nets[name])) {
                eprintln!("blocked {} {:?}", name, point(i));
            }
        }
    }
    let mut count = 0;
    for name in ["v3v3", "selv_gnd"] {
        for p in sites.remove(name).unwrap() {
            if p.1 != 2 && !b.find(nets[name], name, p, None) {
                eprintln!("no via {name} {:?}", point(p.0));
                count += 1
            }
        }
    }
    // Keep the bus pickup away from PS1 AC pads and clear of the diode mid-node.
    let taps = sites.remove("bus_p").unwrap();
    assert_eq!(taps.len(), 2);
    let run = [
        (254., 106.),
        (262., 114.),
        (262., 144.),
        (267., 149.),
        (267., 154.),
    ];
    for pair in run.windows(2) {
        b.add(nets["bus_p"], "bus_p", id(pair[0]), id(pair[1]));
    }
    // Keep the long shunt-return pickup on B.Cu under the divider.
    let out = sites.get_mut("hv_ret").unwrap();
    let start = id((283.2, 106.));
    assert!(out.contains(&(start, 2)));
    out.retain(|p| p.0 != start);
    let back = [
        (283.2, 106.),
        (283.2, 117.7),
        (247.9, 153.),
        (238.8, 153.),
        (233.8, 158.),
    ];
    for p in back.windows(2) {
        b.add(nets["hv_ret"], "hv_ret", id(p[0]) + NN, id(p[1]) + NN)
    }
    let end = id((233.8, 158.));
    b.add(nets["hv_ret"], "hv_ret", end, end + NN);
    out.push((end, 0));
    let mut jobs = vec![];
    for (name, mut nodes) in sites {
        let mut set = vec![nodes.pop().unwrap()];
        while !nodes.is_empty() {
            let (dist, a, j) = set
                .iter()
                .flat_map(|&a| {
                    nodes
                        .iter()
                        .enumerate()
                        .map(move |(j, t)| (len(a.0, t.0), a, j))
                })
                .min()
                .unwrap();
            let d = nodes.remove(j);
            set.push(d);
            let key = match name {
                "bias_bad" => 0,
                "cmd" | "final_quiet4" | "final_quiet3" | "pwm_hb" | "allow" => 1,
                "obs_in" | "obs_hldo" | "obs_diag_n" | "ct_high" | "quiet" | "local_ok" => 1,
                "bus_p" => 0,
                "hv_ret" if dist > 1000 => 3,
                "leg_a-driver_dis" | "leg_b-driver_dis" => 1,
                _ => 2,
            };
            jobs.push((key, dist, name, a, d));
        }
    }
    jobs.sort();
    for (_, _, name, mut a, mut d) in jobs {
        if name == "leg_b-driver_dis" || name == "local_ok" {
            std::mem::swap(&mut a, &mut d)
        }
        if !b.find(nets[name], name, a, Some(d)) {
            eprintln!("fail {name} {:?} to {:?}", point(a.0), point(d.0));
            count += 1
        }
    }
    assert_eq!(count, 0, "Unrouted branches");
    println!(
        "{} track/via records, {count} failed branches",
        b.routes.len()
    );
    fs::write("route.tsv", b.routes.join("\n") + "\n").unwrap();
}
