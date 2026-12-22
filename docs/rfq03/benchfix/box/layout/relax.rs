//! Pushes routed copper apart until every gap is wide enough, without changing which way anything goes.
//! relax in.txt out.txt [gap mm] [rounds: repair only, no smoothing]    in: O x0 y0 x1 y1 layers net | T x y x y layer width net | V x y net | N id name
use std::collections::HashMap;
type P = [f64; 2];
struct Edge { a: usize, b: usize, l: u8, w: f64, n: usize }
const VR: f64 = 0.3;

fn find(u: &mut Vec<usize>, mut i: usize) -> usize {
    while u[i] != i { u[i] = u[u[i]]; i = u[i] }
    i
}
/// Closest points of two segments: distance vector from q to p, and the two parameters.
fn near(a: P, b: P, c: P, d: P) -> (f64, P, f64, f64) {
    let on = |p: P, a: P, b: P| { let (x, y) = (b[0] - a[0], b[1] - a[1]); let l = x * x + y * y; if l < 1e-12 { 0.0 } else { (((p[0] - a[0]) * x + (p[1] - a[1]) * y) / l).clamp(0.0, 1.0) } };
    let at = |a: P, b: P, t: f64| [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
    let mut best = (1e9, [0.0, 0.0], 0.0, 0.0);
    let mut put = |s: f64, t: f64| { let (p, q) = (at(a, b, s), at(c, d, t)); let v = [p[0] - q[0], p[1] - q[1]]; let l = v[0].hypot(v[1]); if l < best.0 { best = (l, v, s, t) } };
    put(0.0, on(a, c, d)); put(1.0, on(b, c, d)); put(on(c, a, b), 0.0); put(on(d, a, b), 1.0);
    let (r, s) = ([b[0] - a[0], b[1] - a[1]], [d[0] - c[0], d[1] - c[1]]);
    let k = r[0] * s[1] - r[1] * s[0];
    if k.abs() > 1e-12 {
        let q = [c[0] - a[0], c[1] - a[1]];
        let (t, u) = ((q[0] * s[1] - q[1] * s[0]) / k, (q[0] * r[1] - q[1] * r[0]) / k);
        if (0.0..=1.0).contains(&t) && (0.0..=1.0).contains(&u) {
            // Crossing: go back the shorter way along the other one.
            let m = s[0].hypot(s[1]); return (0.0, [-s[1] / m, s[0] / m], t, u);
        }
    }
    best
}
/// Signed distance from a segment to a box, the push direction and the place on the segment.
fn boxed(a: P, b: P, o: &[f64; 4]) -> (f64, P, f64) {
    let n = (((b[0] - a[0]).hypot(b[1] - a[1]) / 0.04) as usize).max(1);
    let mut best = (1e9, [0.0, 0.0], 0.0);
    for i in 0..=n {
        let t = i as f64 / n as f64; let p = [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
        let (dx, dy) = (if p[0] < o[0] { p[0] - o[0] } else if p[0] > o[2] { p[0] - o[2] } else { 0.0 }, if p[1] < o[1] { p[1] - o[1] } else if p[1] > o[3] { p[1] - o[3] } else { 0.0 });
        let r = if dx != 0.0 || dy != 0.0 { let l = dx.hypot(dy); (l, [dx / l, dy / l], t) } else {
            let e = [(p[0] - o[0], [-1.0, 0.0]), (o[2] - p[0], [1.0, 0.0]), (p[1] - o[1], [0.0, -1.0]), (o[3] - p[1], [0.0, 1.0])];
            let m = e.iter().min_by(|x, y| x.0.total_cmp(&y.0)).unwrap(); (-m.0, m.1, t) };
        if r.0 < best.0 { best = r }
    }
    best
}
fn main() {
    let a: Vec<String> = std::env::args().collect(); let gap: f64 = a.get(3).map_or(0.15, |s| s.parse().unwrap());
    let (mut obs, mut names, mut pos, mut net, mut via, mut key) = (vec![], HashMap::new(), Vec::<P>::new(), Vec::<usize>::new(), Vec::<bool>::new(), HashMap::<(i64, i64, usize), usize>::new());
    let mut raw = vec![];
    let mut node = |x: f64, y: f64, n: usize, v: bool, pos: &mut Vec<P>, net: &mut Vec<usize>, via: &mut Vec<bool>| {
        let k = ((x * 1000.0).round() as i64, (y * 1000.0).round() as i64, n);
        let i = *key.entry(k).or_insert_with(|| { pos.push([x, y]); net.push(n); via.push(false); pos.len() - 1 }); via[i] |= v; i };
    for l in std::fs::read_to_string(&a[1]).unwrap().lines() {
        let f: Vec<&str> = l.split(' ').collect(); let n = |i: usize| f[i].parse::<f64>().unwrap();
        match f[0] {
            "O" => obs.push(([n(1), n(2), n(3), n(4)], n(5) as u8, n(6) as usize)),
            "T" => { let i = node(n(1), n(2), n(7) as usize, false, &mut pos, &mut net, &mut via); let j = node(n(3), n(4), n(7) as usize, false, &mut pos, &mut net, &mut via); raw.push(Edge { a: i, b: j, l: n(5) as u8, w: n(6), n: n(7) as usize }) }
            "V" => { node(n(1), n(2), n(3) as usize, true, &mut pos, &mut net, &mut via); }
            _ => { names.insert(n(1) as usize, f[2].to_string()); }
        }
    }
    // Same net: vias closer than their holes allow become one via; loose points on a via join it.
    let mut u: Vec<usize> = (0..pos.len()).collect();
    for i in 0..pos.len() { if via[i] { for j in 0..pos.len() { if i != j && net[i] == net[j] {
        let d = (pos[i][0] - pos[j][0]).hypot(pos[i][1] - pos[j][1]);
        if d < if via[j] { 0.56 } else { 0.03 } { let (x, y) = (find(&mut u, i), find(&mut u, j)); if x != y { u[y] = x; } }
    } } } }
    for i in 0..pos.len() { let r = find(&mut u, i); if via[i] { via[r] = true } }
    let mut edges = vec![];
    for mut e in raw {
        e.a = find(&mut u, e.a); e.b = find(&mut u, e.b); if e.a == e.b { continue }
        let d = (pos[e.a][0] - pos[e.b][0]).hypot(pos[e.a][1] - pos[e.b][1]); let k = (d / 0.8).ceil() as usize; let mut p = e.a;
        for i in 1..k { let t = i as f64 / k as f64; pos.push([pos[e.a][0] + (pos[e.b][0] - pos[e.a][0]) * t, pos[e.a][1] + (pos[e.b][1] - pos[e.a][1]) * t]); net.push(e.n); via.push(false); edges.push(Edge { a: p, b: pos.len() - 1, l: e.l, w: e.w, n: e.n }); p = pos.len() - 1 }
        edges.push(Edge { a: p, b: e.b, l: e.l, w: e.w, n: e.n });
    }
    // The same stretch listed twice is one stretch.
    let mut seen = std::collections::HashSet::new(); edges.retain(|e| seen.insert((e.a.min(e.b), e.a.max(e.b), e.l)));
    let (mut deg, mut lay) = (vec![0; pos.len()], vec![0u8; pos.len()]);
    for e in &edges { for i in [e.a, e.b] { deg[i] += 1; lay[i] |= e.l } }
    let live: Vec<usize> = (0..pos.len()).filter(|&i| deg[i] > 0).collect();
    let fixed: Vec<bool> = (0..pos.len()).map(|i| obs.iter().any(|o| o.2 == net[i] && o.1 & lay[i] != 0 && pos[i][0] > o.0[0] - 1e-3 && pos[i][0] < o.0[2] + 1e-3 && pos[i][1] > o.0[1] - 1e-3 && pos[i][1] < o.0[3] + 1e-3)).collect();
    // Stubs that lead nowhere go.
    loop {
        let mut d = vec![0; pos.len()]; for e in &edges { d[e.a] += 1; d[e.b] += 1 }
        let n = edges.len(); edges.retain(|e| [e.a, e.b].iter().all(|&i| d[i] > 1 || fixed[i])); if edges.len() == n { break }
    }
    // Everything is a capsule: tracks, and vias as zero-length ones on both layers.
    let mut items: Vec<(usize, usize, u8, f64, usize)> = edges.iter().map(|e| (e.a, e.b, e.l, e.w / 2.0, e.n)).collect();
    for &i in &live { if via[i] { items.push((i, i, 3, VR, net[i])) } }
    let nb: Vec<Vec<usize>> = { let mut v = vec![vec![]; pos.len()]; for e in &edges { v[e.a].push(e.b); v[e.b].push(e.a) } v };
    let (mut left, mut worst, mut pairs, mut obst) = (0, 0.0, vec![], vec![]);
    for it in 0..a.get(4).map_or(4000, |s| s.parse().unwrap()) {
        if it % 50 == 0 { // neighbours within reach until the next refresh
            let bb: Vec<[f64; 4]> = items.iter().map(|e| { let (p, q) = (pos[e.0], pos[e.1]); [p[0].min(q[0]) - 0.7, p[1].min(q[1]) - 0.7, p[0].max(q[0]) + 0.7, p[1].max(q[1]) + 0.7] }).collect();
            let hit = |a: &[f64; 4], b: &[f64; 4]| a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3];
            let mut ord: Vec<usize> = (0..items.len()).collect(); ord.sort_by(|a, b| bb[*a][0].total_cmp(&bb[*b][0])); pairs.clear(); obst.clear();
            for (s, &k) in ord.iter().enumerate() {
                for &m in &ord[s + 1..] { if bb[m][0] > bb[k][2] { break } let holes = items[k].0 == items[k].1 && items[m].0 == items[m].1; if (items[k].4 != items[m].4 || holes) && items[k].2 & items[m].2 != 0 && hit(&bb[k], &bb[m]) { pairs.push((k, m)) } }
                for (n, o) in obs.iter().enumerate() { if (o.2 != items[k].4 || o.1 == 1 && items[k].0 == items[k].1 && !fixed[items[k].0]) && o.1 & items[k].2 != 0 && hit(&bb[k], &o.0) { obst.push((k, n)) } }
            }
        }
        let mut push = vec![[0.0f64; 3]; pos.len()]; left = 0; worst = 0.0;
        let mut add = |i: usize, w: f64, v: P, d: f64| if w > 0.02 && !fixed[i] { push[i][0] += v[0] * d * w; push[i][1] += v[1] * d * w; push[i][2] += w };
        let mut thin = vec![];
        for &(k, m) in &pairs { let (e, f) = (items[k], items[m]);
            let (d, v, s, t) = near(pos[e.0], pos[e.1], pos[f.0], pos[f.1]); let need = if e.4 == f.4 { 0.57 } else { e.3 + f.3 + gap };
            if d < need - 1e-4 { left += 1; worst = f64::max(worst, need - d); thin.push(k); thin.push(m); let l = v[0].hypot(v[1]).max(1e-9); let v = [v[0] / l, v[1] / l]; let h = (need - d) * 0.55;
                add(e.0, 1.0 - s, v, h); if e.0 != e.1 { add(e.1, s, v, h) } add(f.0, 1.0 - t, [-v[0], -v[1]], h); if f.0 != f.1 { add(f.1, t, [-v[0], -v[1]], h) } }
        }
        for &(k, n) in &obst { let (e, o) = (items[k], &obs[n]); let (p, q) = (pos[e.0], pos[e.1]);
            let (d, v, t) = boxed(p, q, &o.0); let need = if o.2 == e.4 { 0.25 } else { e.3 + gap }; // a via also stays out of its own net's solder pads
            if d < need - 1e-4 { left += 1; worst = f64::max(worst, need - d); add(e.0, 1.0 - t, v, (need - d) * 1.05); if e.0 != e.1 { add(e.1, t, v, (need - d) * 1.05) } }
        }
        if it % 200 == 0 || left == 0 { println!("{it} {left} too close, worst {worst:.3}") }
        if left == 0 { break }
        // Still stuck late on: a wide track gives way where it is squeezed.
        if it > 1800 && it % 20 == 0 { for k in thin { if items[k].0 != items[k].1 && items[k].3 > 0.15 { items[k].3 = (items[k].3 * 0.9).max(0.15) } } }
        for &i in &live { if push[i][2] > 0.0 { let k = push[i][2].max(1.0); pos[i][0] += push[i][0] / k; pos[i][1] += push[i][1] / k }
            else if a.len() < 5 && it < 1500 && !fixed[i] && !via[i] && nb[i].len() == 2 { let m = [(pos[nb[i][0]][0] + pos[nb[i][1]][0]) / 2.0, (pos[nb[i][0]][1] + pos[nb[i][1]][1]) / 2.0]; pos[i][0] += (m[0] - pos[i][0]) * 0.05; pos[i][1] += (m[1] - pos[i][1]) * 0.05 } }
    }
    // Pull the string tight: drop a bend wherever the straight line is still clear of everything.
    let clear = |a: P, b: P, l: u8, w: f64, n: usize, pos: &Vec<P>, items: &Vec<(usize, usize, u8, f64, usize)>| {
        let bb = [a[0].min(b[0]) - 0.7, a[1].min(b[1]) - 0.7, a[0].max(b[0]) + 0.7, a[1].max(b[1]) + 0.7];
        obs.iter().all(|o| o.2 == n || o.1 & l == 0 || o.0[0] > bb[2] || o.0[2] < bb[0] || o.0[1] > bb[3] || o.0[3] < bb[1] || boxed(a, b, &o.0).0 >= w / 2.0 + gap - 1e-4)
        && items.iter().all(|e| { let (p, q) = (pos[e.0], pos[e.1]); e.4 == n || e.2 & l == 0 || p[0].min(q[0]) > bb[2] || p[0].max(q[0]) < bb[0] || p[1].min(q[1]) > bb[3] || p[1].max(q[1]) < bb[1] || near(a, b, p, q).0 >= w / 2.0 + e.3 + gap - 1e-4 }) };
    let mut dead = vec![false; items.len()];
    for round in 0..6 {
        let mut at: HashMap<usize, Vec<usize>> = HashMap::new();
        for (k, e) in items.iter().enumerate() { if !dead[k] && e.0 != e.1 { at.entry(e.0).or_default().push(k); at.entry(e.1).or_default().push(k) } }
        let mut n = 0;
        for i in 0..pos.len() { if fixed[i] || via[i] { continue } let Some(v) = at.get(&i) else { continue };
            if v.len() != 2 || items[v[0]].2 != items[v[1]].2 { continue } let (e, f) = (items[v[0]], items[v[1]]);
            let (x, y) = (if e.0 == i { e.1 } else { e.0 }, if f.0 == i { f.1 } else { f.0 }); if x == y { continue }
            if clear(pos[x], pos[y], e.2, e.3.max(f.3) * 2.0, e.4, &pos, &items) { let (k, m) = (v[0], v[1]);
                items[k] = (x, y, e.2, e.3.max(f.3), e.4); dead[m] = true; items[m].2 = 0; n += 1; for q in at.get_mut(&y).unwrap() { if *q == m { *q = k } } at.remove(&i); }
        }
        println!("straightened {round}: {n}"); if n == 0 { break }
    }
    // Supply and coil nets become as wide as the room beside them allows.
    const WIDE: [&str; 13] = ["24V", "24V_IN", "24V_F", "RLY+", "RLY-", "BOARD_3V3", "FIELD_IN", "COIL_A+", "COIL_B+", "SINK_A", "SINK_B", "K3_CHAIN", "NC_A"];
    for k in 0..items.len() { let e = items[k]; if dead[k] || e.0 == e.1 || !WIDE.contains(&names[&e.4].trim_start_matches('/')) { continue }
        for w in [1.0, 0.8, 0.6, 0.5, 0.4, 0.3] { if w / 2.0 > e.3 && clear(pos[e.0], pos[e.1], e.2, w + 0.1, e.4, &pos, &items) { items[k].3 = w / 2.0; break } } }
    let edges: Vec<Edge> = items.iter().enumerate().filter(|(k, e)| !dead[*k] && e.0 != e.1 && (pos[e.0][0] - pos[e.1][0]).hypot(pos[e.0][1] - pos[e.1][1]) > 1e-4).map(|(_, e)| Edge { a: e.0, b: e.1, l: e.2, w: e.3 * 2.0, n: e.4 }).collect();
    let mut lay = vec![0u8; pos.len()]; for e in &edges { lay[e.a] |= e.l; lay[e.b] |= e.l }
    let mut out = String::new();
    for e in &edges { out += &format!("T {:.4} {:.4} {:.4} {:.4} {} {} {}\n", pos[e.a][0], pos[e.a][1], pos[e.b][0], pos[e.b][1], e.l, e.w, names[&e.n]) }
    for &i in &live { if via[i] && lay[i] == 3 { out += &format!("V {:.4} {:.4} {}\n", pos[i][0], pos[i][1], names[&net[i]]) } }
    std::fs::write(&a[2], out).unwrap(); println!("{left} left, worst {worst:.3}"); std::process::exit((left > 0) as i32)
}
