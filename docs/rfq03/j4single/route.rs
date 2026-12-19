// Local two-layer escape search. KiCad's refilled board remains the geometry oracle.
use std::{
    cmp::Reverse,
    collections::{BTreeMap, BinaryHeap},
    fs,
};
const W: usize = 480;
const H: usize = 640;
const N: usize = W * H;
type Pt = (f64, f64);
fn xy(i: usize) -> Pt {
    ((i % W) as f64 / 10., (i % N / W) as f64 / 10. + 121.)
}
fn id((x, y): Pt, l: usize) -> usize {
    (x * 10.).round() as usize + W * ((y - 121.) * 10.).round() as usize + N * l
}
struct Grid {
    block: Vec<u64>,
    via: Vec<bool>,
    names: BTreeMap<String, u64>,
}
impl Grid {
    fn mask(&mut self, n: &str) -> u64 {
        let bit = 1u64.checked_shl(self.names.len() as u32).unwrap();
        *self.names.entry(n.to_string()).or_insert(bit)
    }
    fn paint(&mut self, n: &str, l: &str, a: Pt, c: Pt, wh: Pt, pad: bool) {
        let mask = self.mask(
            if n == "v3v3"
                || n == "selv_gnd"
                || n.starts_with("j4_")
                || [
                    "permit_safe",
                    "bias_good",
                    "permit",
                    "bias_bad_raw",
                    "bias_bad",
                    "bus_fault",
                ]
                .contains(&n)
            {
                n
            } else {
                "other"
            },
        );
        let dx = c.0 - a.0;
        let dy = c.1 - a.1;
        let x0 = ((a.0.min(c.0) - wh.0 - 0.8) * 10.).floor().max(0.) as usize;
        let x1 = (((a.0.max(c.0) + wh.0 + 0.8) * 10.).ceil() as usize).min(W - 1);
        let y0 = ((a.1.min(c.1) - wh.1 - 121.8) * 10.).floor().max(0.) as usize;
        let y1 = (((a.1.max(c.1) + wh.1 - 120.2) * 10.).ceil() as usize).min(H - 1);
        for y in y0..=y1 {
            for x in x0..=x1 {
                let i = y * W + x;
                let (px, py) = xy(i);
                let rx = px - a.0;
                let ry = py - a.1;
                let r = if pad {
                    ((rx.abs() - wh.0).max(0.)).hypot((ry.abs() - wh.1).max(0.))
                } else {
                    let t = ((rx * dx + ry * dy) / (dx * dx + dy * dy).max(1e-10)).clamp(0., 1.);
                    (rx - t * dx).hypot(ry - t * dy) - wh.0
                };
                if r < 0.516 {
                    self.via[i] = true
                }
                if r < 0.311 {
                    if l == "F" || l == "X" {
                        self.block[i] |= mask
                    }
                    if l == "B" || l == "X" {
                        self.block[i + N] |= mask
                    }
                }
            }
        }
    }
    fn find(&self, n: &str, start: usize, goal: Option<usize>) -> Option<Vec<usize>> {
        let mask = self.names[n];
        let mut dist = vec![u32::MAX; 2 * N];
        let mut prev = vec![usize::MAX; 2 * N];
        let mut heap = BinaryHeap::new();
        dist[start] = 0;
        heap.push(Reverse((0, 0, start)));
        while let Some(Reverse((_, cost, i))) = heap.pop() {
            if cost != dist[i] {
                continue;
            }
            if goal.map_or(!self.via[i % N] && i / N == 0, |g| i == g) {
                let mut path = vec![i];
                while *path.last().unwrap() != start {
                    path.push(prev[*path.last().unwrap()]);
                }
                path.reverse();
                return Some(path);
            }
            let w = W as isize;
            for d in [
                -w - 1,
                -w,
                -w + 1,
                -1,
                1,
                w - 1,
                w,
                w + 1,
                if i < N { N as isize } else { -(N as isize) },
            ] {
                let j = (i as isize + d) as usize;
                let via = d.unsigned_abs() == N;
                if j % W < 12
                    || j % W > 465
                    || j % N / W < 12
                    || j % N / W > 629
                    || self.block[j] & !mask != 0
                    || (via && (goal.is_none() || self.via[i % N]))
                {
                    continue;
                }
                let bend = prev[i] != usize::MAX && i as isize - prev[i] as isize != d;
                let step = if via {
                    520
                } else if d.abs() == 1 || d.abs() == w {
                    10
                } else {
                    14
                };
                let nd = cost + step + if bend { 22 } else { 0 };
                if nd < dist[j] {
                    prev[j] = i;
                    dist[j] = nd;
                    let h = goal.map_or(0, |g| {
                        let a = (j % W).abs_diff(g % W);
                        let b = (j % N / W).abs_diff(g % N / W);
                        (10 * a.max(b) + 4 * a.min(b) + if j / N != g / N { 520 } else { 0 }) as u32
                    });
                    heap.push(Reverse((nd + h, nd, j)));
                }
            }
        }
        None
    }
    fn draw(&mut self, n: &str, path: &[usize], plane: bool) {
        let mut begin = path[0];
        for k in 1..path.len() {
            let i = path[k];
            if k + 1 == path.len()
                || i as isize - path[k - 1] as isize != path[k + 1] as isize - i as isize
            {
                if i / N != begin / N {
                    self.hole(n, i)
                } else {
                    let (a, c) = (xy(begin), xy(i));
                    let l = if i < N { "F" } else { "B" };
                    println!("{n} {l} {} {} {} {}", a.0, a.1, c.0, c.1);
                    self.paint(n, l, a, c, (0.1, 0.1), false)
                }
                begin = i
            }
        }
        if plane {
            self.hole(n, *path.last().unwrap())
        }
    }
    fn hole(&mut self, n: &str, i: usize) {
        let p = xy(i);
        println!("{n} V {} {} {} {}", p.0, p.1, p.0, p.1);
        self.paint(n, "X", p, p, (0.3, 0.3), false)
    }
}
fn main() {
    let mut g = Grid {
        block: vec![0; 2 * N],
        via: vec![false; N],
        names: BTreeMap::new(),
    };
    let mut pins = BTreeMap::<String, Vec<(String, usize)>>::new();
    let nm = |s: &str| s.parse::<f64>().unwrap() / 1e6;
    for line in fs::read_to_string("geom").unwrap().lines() {
        let v: Vec<_> = line.split_whitespace().collect();
        match v[0] {
            "P" => {
                let a = (nm(v[4]), nm(v[5]));
                g.paint(v[1], v[8], a, a, (nm(v[6]) / 2., nm(v[7]) / 2.), true);
                if v[9] == "1" {
                    pins.entry(v[1].into())
                        .or_default()
                        .push((format!("{}.{}", v[2], v[3]), id(a, 0)))
                }
            }
            "T" => g.paint(
                v[1],
                v[2],
                (nm(v[3]), nm(v[4])),
                (nm(v[5]), nm(v[6])),
                (nm(v[7]) / 2., 0.),
                false,
            ),
            _ => panic!("{line}"),
        }
    }
    for (n, x, y, l) in [
        ("bias_good", 34.5, 180.1, 0),
        ("bias_bad_raw", 14.6, 141.4, 1),
        ("bias_bad", 13.9, 129.8, 1),
        ("bus_fault", 35.8, 139., 1),
        ("permit_safe", 44.3, 148., 1),
        ("permit", 44.3, 154., 1),
    ] {
        pins.get_mut(n).unwrap().push(("Z".into(), id((x, y), l)))
    }
    let mut failed = 0;
    for n in "v3v3 selv_gnd j4_cx j4_rx j4_rc j4_clk j4_drive j4_mid j4_alive j4_clrn j4_por j4_clean j4_latched j4_cmd bias_good bias_bad bias_bad_raw bus_fault permit_safe permit".split_whitespace(){
  let mut ends=pins.remove(n).unwrap();ends.sort();
  if n=="v3v3"||n=="selv_gnd"{
   for (tag,i) in ends{if let Some(path)=g.find(n,i,None){g.draw(n,&path,true)}else{eprintln!("failed {tag}");failed+=1}}
   continue
  }
  let mut tree=vec![ends.remove(0).1];
  while !ends.is_empty(){
   let (_,idx,start)=ends.iter().enumerate().flat_map(|(k,(_,p))|tree.iter().map(move |&s|{
    let a=xy(*p);let c=xy(s);(((a.0-c.0).hypot(a.1-c.1)*100.) as usize,k,s)
   })).min().unwrap();
   let (tag,target)=ends.remove(idx);
   if let Some(path)=g.find(n,target,Some(start)){
    g.draw(n,&path,false);tree.extend(path)
   }else{eprintln!("failed {n} {tag} {:?} -> {:?}",xy(target),xy(start));failed+=1}
  }
 }
    assert!(pins.keys().all(|n| n.ends_with("_nc")));
    assert_eq!(failed, 0)
}
