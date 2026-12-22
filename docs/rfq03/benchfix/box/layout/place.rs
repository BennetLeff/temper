// Annealed placement on a 0.25 mm grid. argv: geometry.txt out.tsv seconds. Eight seeds in parallel, best kept.
use std::{collections::HashMap, env, fs, time::Instant};
#[derive(Clone)]
struct Part { r: String, b: [f64; 4], pins: Vec<(usize, f64, f64)>, kids: Vec<(String, f64, f64, i32)>, reg: char }
#[derive(Clone, Copy)]
struct Pos { x: f64, y: f64, a: i32 }
fn turn(x: f64, y: f64, a: i32) -> (f64, f64) { match a { 0 => (x, y), 90 => (y, -x), 180 => (-x, -y), _ => (-y, x) } } // KiCad: y down, counter-clockwise
fn bx(p: &Part, q: Pos) -> [f64; 4] { let (a, b) = (turn(p.b[0], p.b[1], q.a), turn(p.b[2], p.b[3], q.a)); [q.x + a.0.min(b.0), q.y + a.1.min(b.1), q.x + a.0.max(b.0), q.y + a.1.max(b.1)] }
const W: f64 = 180.0; const H: f64 = 120.0;
// keep-in rectangles: B = box logic, F = 24 V field side
fn outside(r: char, b: [f64; 4]) -> f64 {
    let ov = |z: [f64; 4]| (b[2].min(z[2]) - b[0].max(z[0])).max(0.0) * (b[3].min(z[3]) - b[1].max(z[1])).max(0.0);
    let area = (b[2] - b[0]) * (b[3] - b[1]);
    let inside = match r { 'F' => ov([44.0, 20.5, 88.0, 29.5]) + ov([88.0, 20.5, 177.0, 39.0]) , 'B' => ov([3.0, 46.5, 168.5, 101.0]) + ov([3.0, 20.5, 40.5, 46.5]), _ => area };
    let m = [(b[0] + b[2]) / 2.0, (b[1] + b[3]) / 2.0]; let far = if r == 'X' { 0.0 } else { (3.0 - m[0]).max(m[0] - 177.0).max(17.0 - m[1]).max(m[1] - 101.0).max(0.0) };
    (area - inside).max(0.0) + far
}
fn main() {
    let a: Vec<String> = env::args().collect(); let secs: f64 = a[3].parse().unwrap();
    let mut nets: HashMap<String, usize> = HashMap::new(); let mut p: Vec<Part> = vec![]; let mut pos: Vec<Pos> = vec![];
    for l in fs::read_to_string(&a[1]).unwrap().lines() {
        let f: Vec<&str> = l.split(' ').collect(); let n = |i: usize| f[i].parse::<f64>().unwrap();
        match f[0] { "p" => { let k = nets.len(); let id = *nets.entry(f[1].into()).or_insert(k); p.last_mut().unwrap().pins.push((id, n(2), n(3))); }
            "c" => p.last_mut().unwrap().kids.push((f[1].into(), n(2), n(3), n(4) as i32)),
            _ => { p.push(Part { r: f[1].into(), b: { let m = if f[0] == "X" { 0.15 } else if n(4) - n(2) > 5.0 { 0.9 } else { 0.35 }; [n(2) - m, n(3) - m, n(4) + m, n(5) + m] }, pins: vec![], kids: vec![], reg: f[0].chars().next().unwrap() }); pos.push(Pos { x: n(6), y: n(7), a: n(8) as i32 }); } }
    }
    let nn = nets.len(); let p = &p; let pos = &pos;
    let best = std::thread::scope(|s| { let hs: Vec<_> = (0..8u64).map(|w| s.spawn(move || {
        let mut z = 0x9E3779B97F4A7C15u64.wrapping_mul(w + 3); let mut rnd = move || { z ^= z << 13; z ^= z >> 7; z ^= z << 17; (z >> 11) as f64 / (1u64 << 53) as f64 };
        let mut q = pos.clone(); let free: Vec<usize> = (0..p.len()).filter(|&i| p[i].reg != 'X').collect();
        for &i in &free { let (x, y) = if p[i].reg == 'F' { (62.0 + 110.0 * rnd(), 19.0 + 18.0 * rnd()) } else { (6.0 + 160.0 * rnd(), 48.0 + 50.0 * rnd()) }; q[i] = Pos { x: (x * 4.0).round() / 4.0, y: (y * 4.0).round() / 4.0, a: 0 }; }
        let mut on: Vec<Vec<(usize, usize)>> = vec![vec![]; nn]; for (i, t) in p.iter().enumerate() { for (k, x) in t.pins.iter().enumerate() { on[x.0].push((i, k)); } }
        let len = |q: &Vec<Pos>, n: usize| { let mut b = [1e9f64, 1e9, -1e9, -1e9]; for &(i, k) in &on[n] { let (x, y) = turn(p[i].pins[k].1, p[i].pins[k].2, q[i].a); let (x, y) = (x + q[i].x, y + q[i].y); b = [b[0].min(x), b[1].min(y), b[2].max(x), b[3].max(y)]; } (b[2] - b[0]) + (b[3] - b[1]) };
        let ov = |q: &Vec<Pos>, i: usize| { let b = bx(&p[i], q[i]); let mut s = 2.0 * outside(p[i].reg, b); for j in 0..p.len() { if j != i { let c = bx(&p[j], q[j]); let w = b[2].min(c[2]) - b[0].max(c[0]); let h = b[3].min(c[3]) - b[1].max(c[1]); if w > 0.0 && h > 0.0 { s += w * h + 0.2; } } } s };
        let inets: Vec<Vec<usize>> = p.iter().map(|t| { let mut v: Vec<usize> = t.pins.iter().map(|x| x.0).collect(); v.sort(); v.dedup(); v }).collect();
        let t0 = Instant::now(); let mut fr = 0.0; let mut it = 0u64;
        loop {
            if it % 512 == 0 { fr = t0.elapsed().as_secs_f64() / secs; if fr >= 1.0 { break; } } it += 1;
            let temp = 25.0 * (0.002f64).powf(fr); let pen = 2.0 + 60.0 * fr * fr; let span = 60.0 * (1.0 - fr).powi(2) + 1.0;
            let i = free[(rnd() * free.len() as f64) as usize]; let kind = rnd();
            let mut mv = vec![i]; let (oi, mut oj) = (q[i], q[i]);
            if kind < 0.25 { let j = free[(rnd() * free.len() as f64) as usize]; if j == i || p[j].reg != p[i].reg { continue; } mv.push(j); oj = q[j]; }
            let cost = |q: &Vec<Pos>, mv: &Vec<usize>| { let mut ns: Vec<usize> = mv.iter().flat_map(|&m| inets[m].iter().copied()).collect(); ns.sort(); ns.dedup(); ns.iter().map(|&n| len(q, n)).sum::<f64>() + pen * mv.iter().map(|&m| ov(q, m)).sum::<f64>() };
            let c0 = cost(&q, &mv);
            if mv.len() == 2 { q[i].x = oj.x; q[i].y = oj.y; q[mv[1]].x = oi.x; q[mv[1]].y = oi.y; }
            else if kind < 0.4 { q[i].a = (q[i].a + 90 * (1 + (rnd() * 3.0) as i32)) % 360; }
            else { q[i].x = ((q[i].x + (rnd() - 0.5) * span) * 4.0).round() / 4.0; q[i].y = ((q[i].y + (rnd() - 0.5) * span) * 4.0).round() / 4.0; }
            let d = cost(&q, &mv) - c0;
            if d > 0.0 && rnd() >= (-d / temp).exp() { q[i] = oi; if mv.len() == 2 { q[mv[1]] = oj; } }
        }
        let wl: f64 = (0..nn).map(|n| len(&q, n)).sum(); let o: f64 = free.iter().map(|&i| ov(&q, i)).sum();
        (o, wl, it, q) })).collect(); let mut r: Vec<_> = hs.into_iter().map(|h| h.join().unwrap()).collect(); r.sort_by(|a, b| (a.0 * 100.0 + a.1).partial_cmp(&(b.0 * 100.0 + b.1)).unwrap()); for x in &r { println!("overlap {:.2} wire {:.0} mm, {} moves", x.0, x.1, x.2); } r.remove(0) });
    let q = best.3; let mut s = String::new();
    for (t, z) in p.iter().zip(&q) { let b = bx(t, *z); if b[0] < 0.0 || b[1] < 0.0 || b[2] > W || b[3] > H { println!("off board {} {b:?}", t.r); }
        s += &format!("{}\t{:.3}\t{:.3}\t{}\n", t.r, z.x, z.y, z.a); for (r, x, y, a) in &t.kids { let (x, y) = turn(*x, *y, z.a); s += &format!("{r}\t{:.3}\t{:.3}\t{}\n", z.x + x, z.y + y, (z.a + a) % 360); } }
    fs::write(&a[2], s).unwrap();
}
