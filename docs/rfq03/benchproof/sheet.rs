// Cell-centred finite volume model in mm, mOhm and A.
// Only a through hole or an identified solder land can be a terminal.
// Each barrel ring is equipotential on one layer, not shorted across layers.
use std::{collections::BTreeMap, env, fs};
extern "C" {
    fn solve_sheet(
        n: i32,
        count: i32,
        row: *const i32,
        col: *const i32,
        val: *const f64,
        rhs: *mut f64,
    ) -> i32;
}
const RHO: f64 = 0.017241;
const CU: [f64; 4] = [0.070, 0.061, 0.061, 0.070];
const GAP: [f64; 3] = [0.501, 0.561, 0.501]; // adjacent foil midplanes
const NONE: usize = usize::MAX;
#[derive(Default)]
struct Network {
    parent: Vec<usize>,
    links: Vec<(usize, usize, f64, usize, usize)>,
    tile: usize,
    // On HV_RET only. Store endpoints before the conductance matrix is reduced.
    sections: BTreeMap<usize, Vec<(usize, usize, usize, f64)>>,
    pitch: f64,
}
impl Network {
    fn locate(&mut self, x: f64, y: f64) {
        self.tile = (x / 5.) as usize + 58 * (y / 5.) as usize;
    }
    fn add(&mut self) -> usize {
        let n = self.parent.len();
        self.parent.push(n);
        n
    }
    fn root(&mut self, mut i: usize) -> usize {
        while i != self.parent[i] {
            self.parent[i] = self.parent[self.parent[i]];
            i = self.parent[i];
        }
        i
    }
    fn join(&mut self, i: usize, j: usize) {
        let (a, b) = (self.root(i), self.root(j));
        self.parent[a.max(b)] = a.min(b)
    }
    fn connect(&mut self, i: usize, j: usize, g: f64, layer: usize) {
        assert!(g > 0.);
        self.links.push((i, j, g, layer, self.tile));
    }
    fn solve(mut self, start: usize, end: usize) -> (f64, [f64; 5], usize, Vec<f64>) {
        // Collapse perfect conductors, then remove floating components.
        let roots: Vec<_> = (0..self.parent.len()).map(|i| self.root(i)).collect();
        let (src, sink) = (roots[start], roots[end]);
        assert_ne!(src, sink, "shorted terminals");
        for k in 0..self.links.len() {
            let (i, j, _, _, _) = self.links[k];
            self.join(i, j);
        }
        let component = self.root(src);
        assert_eq!(component, self.root(sink), "open path");
        let mut map = vec![NONE; roots.len()];
        let mut n = 0;
        for &i in &roots {
            if i != sink && map[i] == NONE && self.root(i) == component {
                map[i] = n;
                n += 1;
            }
        }
        map[sink] = n;
        let mut diag = vec![0.; n + 1];
        let (mut row, mut col, mut val) = (vec![], vec![], vec![]);
        self.links.retain_mut(|(i, j, g, _, _)| {
            *i = map[roots[*i]];
            *j = map[roots[*j]];
            if *i == *j {
                return false;
            }
            assert!(*i <= n && *j <= n);
            diag[*i] += *g;
            diag[*j] += *g;
            if *i != n && *j != n {
                row.push((*i).max(*j) as i32);
                col.push((*i).min(*j) as i32);
                val.push(-*g);
            }
            true
        });
        for (i, &g) in diag[..n].iter().enumerate() {
            row.push(i as i32);
            col.push(i as i32);
            val.push(g);
        }
        let mut v = vec![0.; n + 1];
        v[map[src]] = 1.;
        // SAFETY: equal triplet lengths are constructed together above. Every
        // row/column is below n. The last element of v is fixed ground.
        let ok = unsafe {
            solve_sheet(
                n.try_into().unwrap(),
                val.len().try_into().unwrap(),
                row.as_ptr(),
                col.as_ptr(),
                val.as_ptr(),
                v.as_mut_ptr(),
            )
        };
        assert_eq!(ok, 1);
        if !self.sections.is_empty() {
            use std::fmt::Write;
            let mut record = String::from("X_mm\tY_start_mm\tY_end_mm\twidth_mm\tA_to_left\n");
            let step = self.pitch;
            let voltage = |id: usize| v.get(map[roots[id]]).copied().unwrap_or(0.);
            for (x, edges) in &self.sections {
                let mut total = 0.;
                for lane in edges.chunk_by(|a, b| a.0 + 1 == b.0) {
                    let current: f64 = lane
                        .iter()
                        .map(|&(_, i, j, g)| g * (voltage(j) - voltage(i)))
                        .sum();
                    total += current;
                    if current.abs() > 1e-6 {
                        writeln!(
                            record,
                            "{:.3}\t{:.3}\t{:.3}\t{:.3}\t{:.5}",
                            *x as f64 * step,
                            lane[0].0 as f64 * step,
                            (lane.last().unwrap().0 + 1) as f64 * step,
                            lane.len() as f64 * step,
                            20. * current
                        )
                        .unwrap();
                    }
                }
                // No HV_RET through holes or other conducting layers crossing these cuts.
                assert!(
                    (total - 1.).abs() < 1e-7,
                    "incomplete return section {x} {total}"
                );
            }
            assert_eq!(self.sections.len(), 5);
            fs::write(env::var("RETURN_SECTIONS").unwrap(), record).unwrap();
        }
        let mut loss = [0.; 5];
        let mut residual = vec![0.; n + 1];
        let mut tiles = vec![0.; 58 * 38];
        for (i, j, g, l, k) in self.links {
            let dv = v[i] - v[j];
            loss[l] += g * dv * dv;
            tiles[k] += g * dv * dv;
            residual[i] += g * dv;
            residual[j] -= g * dv;
        }
        residual[map[src]] -= 1.;
        residual[n] += 1.;
        assert!(residual.iter().all(|r| r.abs() < 1e-7));
        let r = v[map[src]];
        assert!(r > 0. && (loss.iter().sum::<f64>() - r).abs() < 1e-7 * r);
        assert!((tiles.iter().sum::<f64>() - r).abs() < 1e-7 * r);
        (r, loss, n, tiles)
    }
}
fn nm(t: &str) -> f64 {
    t.parse::<f64>().unwrap() / 1e6
}
fn layer(l: &str) -> usize {
    match l {
        "0" => 0,
        "4" => 1,
        "6" => 2,
        "2" => 3,
        _ => panic!(),
    }
}
struct Polygon<'a> {
    id: &'a str,
    layer: usize,
    pts: Vec<(f64, f64)>,
}
struct Hole<'a> {
    id: &'a str,
    x: f64,
    y: f64,
    w: f64,
    h: f64,
}
impl Hole<'_> {
    fn dist(&self, x: f64, y: f64) -> f64 {
        let r = self.w.min(self.h) * 0.5;
        let a = ((x - self.x).abs() - self.w * 0.5 + r).max(0.);
        let b = ((y - self.y).abs() - self.h * 0.5 + r).max(0.);
        (a * a + b * b).sqrt() - r
    }
    fn perimeter(&self) -> f64 {
        std::f64::consts::PI * self.w.min(self.h) + 2. * (self.w - self.h).abs()
    }
}
#[derive(Default)]
struct Board<'a> {
    shapes: Vec<Polygon<'a>>,
    holes: Vec<Hole<'a>>,
}
impl<'a> Board<'a> {
    fn read(polys: &'a str, drills: &'a str, net: &str) -> Self {
        let mut b = Self::default();
        for line in polys.lines() {
            let mut t = line.split('\t');
            let id = t.next().unwrap();
            if t.next() != Some(net) {
                continue;
            }
            let l = layer(t.next().unwrap());
            let pts = t
                .map(|xy| {
                    let (x, y) = xy.split_once(',').unwrap();
                    (nm(x), nm(y))
                })
                .collect();
            b.shapes.push(Polygon { id, layer: l, pts });
        }
        for line in drills.lines() {
            let t: Vec<_> = line.split('\t').collect();
            if t[0] != net {
                continue;
            }
            b.holes.push(Hole {
                id: t[1],
                x: nm(t[2]),
                y: nm(t[3]),
                w: nm(t[4]),
                h: nm(t[5]),
            });
        }
        assert!(!b.shapes.is_empty());
        b
    }
}
impl Board<'_> {
    fn measure(&self, step: f64, a: &str, b: &str, wall: f64) -> (f64, [f64; 5], usize, Vec<f64>) {
        let mut g = Network::default();
        let source = g.add();
        let sink = g.add();
        let mut terms: BTreeMap<_, _> = a
            .split(',')
            .map(|n| (n, (source, 0)))
            .chain(b.split(',').map(|n| (n, (sink, 0))))
            .collect();
        let mut bars: Vec<[usize; 4]> = vec![];
        for h in &self.holes {
            g.locate(h.x, h.y);
            let ring = std::array::from_fn(|_| g.add());
            for (j, sep) in GAP.iter().enumerate() {
                g.connect(ring[j], ring[j + 1], h.perimeter() * wall / (RHO * sep), 4);
            }
            if let Some((port, hits)) = terms.get_mut(h.id) {
                g.join(*port, ring[0]);
                *hits += 1;
            }
            bars.push(ring);
        }
        let ix = |x: f64| ((x / step - 0.5).ceil()) as usize;
        let mm = |i: usize| (i as f64 + 0.5) * step;
        let cuts = if a == "J10.1" && b == "R5.4" && env::var_os("RETURN_SECTIONS").is_some() {
            g.pitch = step;
            vec![ix(75.), ix(78.), ix(81.9), ix(84.), ix(87.)]
        } else {
            vec![]
        };
        let stride = ix(291.);
        let nrows = ix(191.);
        for (l, thick) in CU.iter().enumerate() {
            // Rasterize the union, including tracks and pads, even-odd fill.
            let mut grid = vec![NONE; stride * nrows];
            for p in self.shapes.iter().filter(|p| p.layer == l) {
                let mut crossings = vec![Vec::new(); nrows];
                for (&(x, y), &(u, v)) in p.pts.iter().zip(p.pts.iter().cycle().skip(1)) {
                    for j in ix(y.min(v))..ix(y.max(v)) {
                        crossings[j].push(x + (mm(j) - y) * (u - x) / (v - y))
                    }
                }
                let smt = terms.contains_key(p.id) && !self.holes.iter().any(|h| h.id == p.id);
                for (j, mut cuts) in crossings.into_iter().enumerate() {
                    if cuts.is_empty() {
                        continue;
                    }
                    cuts.sort_by(f64::total_cmp);
                    assert_eq!(cuts.len() % 2, 0);
                    for pair in cuts.chunks_exact(2) {
                        for i in ix(pair[0])..ix(pair[1]) {
                            assert!(i > 0 && j > 0 && i + 1 < stride && j + 1 < nrows);
                            let n = &mut grid[stride * j + i];
                            if *n == NONE {
                                *n = g.add();
                            }
                            if smt {
                                let (port, hits) = terms.get_mut(p.id).unwrap();
                                g.join(*n, *port);
                                *hits += 1;
                            }
                        }
                    }
                }
            }
            for (h, rings) in self.holes.iter().zip(&bars) {
                let mut count = 0;
                let bounds = |x: f64, w: f64| ix(x - w / 2. - step)..ix(x + w / 2. + step);
                for j in bounds(h.y, h.h) {
                    for i in bounds(h.x, h.w) {
                        let v = &mut grid[stride * j + i];
                        if *v == NONE {
                            continue;
                        }
                        let d = h.dist(mm(i), mm(j));
                        if d < 0. {
                            *v = NONE;
                        } else if d <= step * 0.8 {
                            g.join(*v, rings[l]);
                            count += 1;
                        }
                    }
                }
                if terms.contains_key(h.id) && l == 0 {
                    assert!(count > 0, "missing annulus {}", h.id);
                }
            }
            for (k, &v) in grid.iter().enumerate() {
                if v == NONE {
                    continue;
                }
                for (other, x, y) in [
                    (grid[k + 1], mm(k % stride) + step * 0.5, mm(k / stride)),
                    (
                        grid[k + stride],
                        mm(k % stride),
                        mm(k / stride) + step * 0.5,
                    ),
                ] {
                    g.locate(x, y);
                    if other != NONE {
                        if l == 1
                            && !cuts.is_empty()
                            && other == grid[k + 1]
                            && cuts.contains(&(k % stride + 1))
                        {
                            g.sections.entry(k % stride + 1).or_default().push((
                                k / stride,
                                v,
                                other,
                                thick / RHO,
                            ));
                        }
                        g.connect(v, other, thick / RHO, l)
                    }
                }
            }
        }
        for (pin, (_, hits)) in terms {
            assert!(hits > 0, "unresolved terminal {pin}");
        }
        g.solve(source, sink)
    }
}
fn rectangle() {
    // Closed forms for a rectangular sheet and a plated barrel.
    let mut g = Network::default();
    let (cols, rows) = (101, 20);
    for j in 0..rows {
        for i in 0..cols {
            let v = g.add();
            if j > 0 {
                g.connect(v, v - cols, CU[0] / RHO, 0);
                if i == 0 || i == cols - 1 {
                    g.join(v, v - cols);
                }
            }
            if i > 0 {
                g.connect(v, v - 1, CU[0] / RHO, 0);
            }
        }
    }
    let r = g.solve(0, cols - 1).0;
    assert!((r - 5. * RHO / CU[0]).abs() < 1e-9);
    let mut g = Network::default();
    let ends: [usize; 4] = std::array::from_fn(|_| g.add());
    for i in 0..3 {
        g.connect(
            ends[i],
            ends[i + 1],
            std::f64::consts::PI * 0.3 * 0.02 / RHO / GAP[i],
            4,
        )
    }
    let rv = g.solve(0, 3).0;
    assert!((rv - RHO * 1.563 / (std::f64::consts::PI * 0.3 * 0.02)).abs() < 1e-10);
}
fn main() {
    rectangle();
    let args: Vec<_> = env::args().collect();
    let polys = fs::read_to_string(format!("{}/polys", args[1])).unwrap();
    let drills = fs::read_to_string(format!("{}/drills", args[1])).unwrap();
    let step: f64 = args[2].parse().unwrap();
    let wall: f64 = args[3].parse::<f64>().unwrap() / 1000.;
    assert!(step > 0. && step <= 0.2 && wall > 0.);
    println!("net\tfrom\tto\tA_rms\tmOhm20\tF_mOhm\tIn1_mOhm\tIn2_mOhm\tB_mOhm\tbarrel_mOhm\tW20\tW100\tW100_thin\tnodes");
    for row in include_str!("paths.tsv").lines().skip(1) {
        let t: Vec<_> = row.split_whitespace().collect();
        let net = t[0];
        if args.len() > 4 && !args[4..].iter().any(|q| q == net) {
            continue;
        }
        let board = Board::read(&polys, &drills, net);
        let (r, loss, n, tiles) = board.measure(step, t[1], t[2], wall);
        let p = r * t[3].parse::<f64>().unwrap().powi(2) / 1000.;
        if let Ok(dest) = env::var("SHEET_MAP_DIR") {
            use std::fmt::Write;
            let mut map = String::new();
            for (k, v) in tiles.iter().enumerate() {
                let mw = 1000. * p * v / r;
                if mw >= 0.001 {
                    writeln!(map, "{}\t{}\t{mw:.4}", (k % 58) * 5, (k / 58) * 5).unwrap();
                }
            }
            fs::write(format!("{dest}/{net}-{}-{}.tsv", t[1], t[2]), map).unwrap();
        }
        let hot = p * (1. + 80. * 0.00393);
        print!("{row}\t{r:.5}");
        for v in loss {
            print!("\t{v:.5}");
        }
        println!("\t{p:.4}\t{hot:.4}\t{:.4}\t{n}", hot / 0.9);
    }
}
