include!("shapes.rs");
type XY = Point;
include!("inverse.rs");
const ERR: f64 = 0.01; // nm outward allowance around nonzero rotations
const MAX: i64 = 50_000; // microdegrees
#[derive(Clone, Copy, Debug)]
struct Pose {
    x: i64,
    y: i64,
    a: i64,
}
#[derive(Clone, Copy)]
struct Box3 {
    lo: Pose,
    hi: Pose,
}
impl Box3 {
    fn center(self) -> Pose {
        let m = |a, b| a + (b - a) / 2;
        Pose {
            x: m(self.lo.x, self.hi.x),
            y: m(self.lo.y, self.hi.y),
            a: m(self.lo.a, self.hi.a),
        }
    }
    fn near(self) -> Pose {
        Pose {
            x: 0.clamp(self.lo.x, self.hi.x),
            y: 0.clamp(self.lo.y, self.hi.y),
            a: self.center().a,
        }
    }
    fn split(self) -> Option<[Self; 2]> {
        let (x, y, a) = (
            self.hi.x - self.lo.x,
            self.hi.y - self.lo.y,
            self.hi.a - self.lo.a,
        );
        let m = self.center();
        let mut left = self;
        let mut right = self;
        if x <= 1 && y <= 1 && a <= 1 {
            return None;
        }
        if a > 1 && a * 2 >= x.max(y) {
            left.hi.a = m.a;
            right.lo.a = m.a
        } else if x >= y {
            left.hi.x = m.x;
            right.lo.x = m.x
        } else {
            left.hi.y = m.y;
            right.lo.y = m.y
        }
        Some([left, right])
    }
}
#[derive(Debug)]
struct Hole {
    at: Point,
    dx: f64,
    dy: f64,
    // Bound each component of the arc derivative in nm per microdegree.
    sx: f64,
    sy: f64,
    nominal: bool,
    local: Vec<Shape>,
}
fn squared(m: Shape, x: f64, y: f64) -> f64 {
    let core = |d: f64, w: i64| (d - w as f64 * 0.5 + m.r as f64).max(0.);
    core(x, m.w).powi(2) + core(y, m.h).powi(2)
}
impl Hole {
    fn new(at: Point, local: Vec<Shape>) -> Self {
        let dx = (at.0 - PIVOT.0) as f64;
        let dy = (at.1 - PIVOT.1) as f64;
        let unit = 1e-6f64.to_radians();
        let arc = dx.hypot(dy) * MAX as f64 * unit;
        Self {
            at,
            dx,
            dy,
            sx: (dy.abs() + arc) * unit,
            sy: (dx.abs() + arc) * unit,
            nominal: local.iter().any(|m| m.touches(at, 300000)),
            local,
        }
    }
    fn location(&self, (c, s): (f64, f64)) -> (f64, f64) {
        (
            self.dx * c - self.dy * s + PIVOT.0 as f64,
            self.dx * s + self.dy * c + PIVOT.1 as f64,
        )
    }
    fn touches(&self, p: Pose, cs: (f64, f64)) -> bool {
        let (x, y) = self.location(cs);
        self.local.iter().any(|m| {
            squared(
                *m,
                (x - (m.at.0 + p.x) as f64).abs(),
                (y - (m.at.1 + p.y) as f64).abs(),
            ) <= (150000. + m.r as f64 - if p.a == 0 { 0. } else { ERR }).powi(2)
        })
    }
    fn possible(&self, b: Box3, cs: (f64, f64)) -> bool {
        let (x, y) = self.location(cs);
        let da = ((b.hi.a - b.lo.a + 1) / 2) as f64;
        let sep = |delta: f64, lo: i64, hi: i64, speed: f64| {
            (delta - hi as f64).max(lo as f64 - delta) - da * speed
        };
        self.local.iter().any(|m| {
            squared(
                *m,
                sep(x - m.at.0 as f64, b.lo.x, b.hi.x, self.sx),
                sep(y - m.at.1 as f64, b.lo.y, b.hi.y, self.sy),
            ) <= (150000. + m.r as f64 + ERR).powi(2)
        })
    }
}
fn rotation(a: i64) -> (f64, f64) {
    inverse(1., 0., a as f64 * 1e-6)
}
impl Pose {
    fn valid(self, r: i64) -> bool {
        self.x * self.x + self.y * self.y <= r * r
    }
}
struct Peak {
    r: i64,
    top: [usize; 2],
    pose: [Pose; 2],
    pending: [usize; 2],
    cells: usize,
}
impl Peak {
    fn update(&mut self, items: &[&Hole], p: Pose) {
        if !p.valid(self.r) {
            return;
        }
        let cs = rotation(p.a);
        let mut hit = [0, 0];
        for h in items {
            if h.touches(p, cs) {
                hit[0] += 1;
                hit[1] += usize::from(!h.nominal)
            }
        }
        for (k, n) in hit.into_iter().enumerate() {
            if n > self.top[k] {
                self.pose[k] = p;
                self.top[k] = n
            }
        }
    }
    fn visit(&mut self, items: &[&Hole], b: Box3) {
        let p = b.near();
        if !p.valid(self.r) {
            return;
        }
        self.cells += 1;
        let cs = rotation(p.a);
        let v: Vec<_> = items
            .iter()
            .copied()
            .filter(|h| h.possible(b, cs))
            .collect();
        let n = v.iter().filter(|h| !h.nominal).count();
        if v.len() <= self.top[0] && n <= self.top[1] {
            return;
        }
        self.update(&v, p);
        self.update(&v, b.center());
        if v.len() <= self.top[0] && n <= self.top[1] {
            return;
        }
        if let Some(children) = b.split() {
            for child in children {
                self.visit(&v, child)
            }
        } else {
            self.pending[0] = self.pending[0].max(v.len());
            self.pending[1] = self.pending[1].max(n)
        }
    }
    fn solve(holes: &[Hole], r: i64, lo: i64, hi: i64) -> Self {
        assert!(-MAX <= lo && lo <= hi && hi <= MAX && r <= 50000);
        let center = Pose { x: 0, y: 0, a: lo };
        let mut best = Self {
            r,
            top: [0, 0],
            pose: [center; 2],
            pending: [0, 0],
            cells: 0,
        };
        let active: Vec<_> = holes.iter().collect();
        let b = Box3 {
            lo: Pose {
                x: -r,
                y: -r,
                a: lo,
            },
            hi: Pose { x: r, y: r, a: hi },
        };
        for a in [lo, hi, b.center().a] {
            for i in -5..=5 {
                for j in -5..=5 {
                    best.update(
                        &active,
                        Pose {
                            x: i * r / 5,
                            y: j * r / 5,
                            a,
                        },
                    )
                }
            }
        }
        best.visit(&active, b);
        best
    }
}
impl Peak {
    fn assert_resolved(&self) {
        for i in 0..2 {
            assert!(
                self.top[i] >= self.pending[i],
                "unresolved {:?} {:?}",
                self.pending,
                self.top
            );
        }
    }
}
fn threshold(group: &[Hole], target: usize, angle: bool) {
    let step = 50;
    let (mut lo, mut hi) = (0, 50000 / step);
    let test = |q: i64| {
        if angle {
            Peak::solve(group, 50000, -q * step, q * step)
        } else {
            Peak::solve(group, q * step, -MAX, MAX)
        }
    };
    while hi - lo > 1 {
        let mid = (lo + hi) / 2;
        let p = test(mid);
        if p.top[0] >= target {
            hi = mid
        } else {
            assert!(
                p.pending[0] < target,
                "inconclusive {target} at {} for {angle}",
                mid * step
            );
            lo = mid
        }
    }
    let (a, b) = (test(lo), test(hi));
    assert!(
        a.top[0] < target
            && a.pending[0] <= a.top[0]
            && b.top[0] >= target
            && b.pending[0] <= b.top[0],
        "endpoints {target} {angle}"
    );
    let w = b.pose[0];
    println!(
        "{}\t{target}\t{}\t{}\t{}\t{}\t{}\t{}\t{}",
        if angle { "angle_udeg" } else { "radial_nm" },
        lo * step,
        a.top[0],
        hi * step,
        b.top[0],
        w.a,
        w.x,
        w.y
    );
}
use std::collections::BTreeMap;
fn locks(src: &str) -> BTreeMap<Point, bool> {
    let mut map = BTreeMap::new();
    let nm = |s: &str| {
        let v = s.parse::<f64>().unwrap() * 1e6;
        assert!((v.round() - v).abs() < 1e-5);
        v.round() as i64
    };
    for block in src.split("\n\t(via\n").skip(1) {
        let row = block.split_once("\n\t)").unwrap().0;
        let line = row
            .lines()
            .next()
            .unwrap()
            .trim()
            .strip_prefix("(at ")
            .unwrap()
            .strip_suffix(')')
            .unwrap();
        let (x, y) = line.split_once(' ').unwrap();
        let point = (nm(x), nm(y));
        assert!(row.contains("(drill 0.3)"));
        assert!(map
            .insert(point, row.lines().any(|l| l.trim() == "(locked yes)"))
            .is_none());
    }
    assert_eq!(
        (map.len(), map.values().filter(|v| **v).count()),
        (1328, 468)
    );
    map
}
fn match_native<'a>(
    raw: &'a str,
    board: &str,
    holes: &BTreeSet<Point>,
) -> (
    BTreeMap<Point, (&'a str, bool)>,
    BTreeMap<(&'a str, Point), (&'a str, &'a str)>,
) {
    let mut locked = locks(board);
    let mut native = BTreeMap::new();
    let mut pads = BTreeMap::new();
    for line in raw.lines() {
        let r: Vec<_> = line.split('\t').collect();
        let p: Point = (r[2].parse().unwrap(), r[3].parse().unwrap());
        match r[0] {
            "hole" => assert!(native
                .insert(p, (r[1], locked.remove(&p).unwrap()))
                .is_none()),
            "smd" | "contact" => assert!(pads.insert((r[7], p), (r[8], r[1])).is_none()),
            _ => panic!("unknown input"),
        }
    }
    assert!(locked.is_empty());
    assert_eq!(pads.len(), 1009);
    let mut result = BTreeMap::new();
    for &at in holes {
        let mut possible = native.keys().copied().filter(|&p| near(at, p));
        let p = possible.next().unwrap();
        assert!(possible.next().is_none());
        result.insert(at, native[&p]);
    }
    let keys: BTreeSet<_> = native
        .keys()
        .map(|&p| *holes.iter().find(|&&h| near(h, p)).unwrap())
        .collect();
    assert_eq!(&keys, holes);
    (result, pads)
}
// Every angle maps the translation disk to the same disk. Distance from
// a rounded mask opening changes by at most the via arc length.
fn reachable(h: &Hole, m: Shape, lo: i64, hi: i64) -> bool {
    let mid = lo + (hi - lo) / 2;
    let (x, y) = h.location(rotation(mid));
    let gap = squared(m, (x - m.at.0 as f64).abs(), (y - m.at.1 as f64).abs()).sqrt()
        - (m.r as f64 + 200000.);
    if gap < -ERR {
        return true;
    }
    if gap > ERR + h.dx.hypot(h.dy) * ((hi - mid) as f64 * 1e-6).to_radians() {
        return false;
    }
    assert!(hi - lo > 1, "unresolved individual pair {:?}", h.at);
    reachable(h, m, lo, mid) || reachable(h, m, mid, hi)
}
fn main() {
    let art = fs::read_to_string("rim.art").unwrap();
    let mut masks = BTreeSet::new();
    let mut holes = BTreeSet::new();
    for line in art.lines() {
        let v: Vec<_> = line.split('\t').collect();
        match v[..] {
            ["Mask", side @ ("F" | "B"), part, _, _, _, _, _] => {
                assert!(masks.insert((side, part, shape(&v, 3))))
            }
            ["ViaDrill", "Plated", x, y, "300000"] => {
                assert!(holes.insert((x.parse::<i64>().unwrap(), y.parse::<i64>().unwrap())))
            }
            ["ComponentDrill", ..] | ["Paste", ..] => (),
            _ => panic!("unknown row"),
        }
    }
    assert_eq!((holes.len(), masks.len()), (1328, 1129));
    let raw = fs::read_to_string("rim.nm").unwrap();
    let board = fs::read_to_string("controller.kicad_pcb").unwrap();
    let (via, pads) = match_native(&raw, &board, &holes);
    let contacts = fs::read_to_string("contacts.tsv").unwrap();
    let nominal_set: BTreeSet<_> = contacts
        .lines()
        .skip(1)
        .map(|line| {
            let v: Vec<_> = line.split('\t').collect();
            (
                v[3],
                (v[1].parse::<i64>().unwrap(), v[2].parse::<i64>().unwrap()),
                v[4],
                v[5],
            )
        })
        .collect();
    assert_eq!(nominal_set.len(), 166);
    let mut at_rest = BTreeSet::new();
    let mut exposure =
        String::from("x_nm\ty_nm\tnet\tlocked\talready_hit\tpad\thit_total_max\thit_added_max\n");
    println!("face\tlo_udeg\thi_udeg\tradial_nm\tgoal\ttotal\tadded\tlost\tadded_locked\tangle_udeg\tu_nm\tv_nm");
    let mut front = vec![];
    for side in ["F", "B"] {
        let mut group = vec![];
        for &at in &holes {
            let radial = ((at.0 - PIVOT.0) as f64).hypot((at.1 - PIVOT.1) as f64);
            let budget = ((0.05f64.to_radians() * radial).ceil() as i64) + 50001;
            let local: Vec<_> = masks
                .iter()
                .filter(|(face, _, m)| *face == side && m.expanded(budget).touches(at, 300000))
                .map(|t| t.2)
                .collect();
            if !local.is_empty() {
                group.push(Hole::new(at, local))
            }
        }
        let nominal = group.iter().filter(|h| h.nominal).count();
        assert_eq!(nominal, if side == "F" { 166 } else { 0 });
        for (lo, hi, r) in [
            (0, 0, 0),
            (0, 0, 25000),
            (0, 0, 50000),
            (-50000, -50000, 50000),
            (50000, 50000, 50000),
            (-50000, 50000, 0),
            (-50000, 50000, 25000),
            (-25000, 25000, 50000),
            (-10000, 10000, 50000),
            (-50000, 50000, 50000),
        ] {
            let p = Peak::solve(&group, r, lo, hi);
            p.assert_resolved();
            for (idx, w) in p.pose.into_iter().enumerate() {
                let active: Vec<_> = group
                    .iter()
                    .filter(|h| h.touches(w, rotation(w.a)))
                    .collect();
                let added: Vec<_> = active.iter().filter(|h| !h.nominal).collect();
                let locked = added.iter().filter(|h| via[&h.at].1).count();
                assert_eq!(p.top[idx], [active.len(), added.len()][idx]);
                assert!(w.valid(r) && (lo..=hi).contains(&w.a));
                println!(
                    "{side}\t{lo}\t{hi}\t{r}\t{}\t{}\t{}\t{}\t{locked}\t{}\t{}\t{}",
                    ["total", "added"][idx],
                    active.len(),
                    added.len(),
                    nominal + added.len() - active.len(),
                    w.a,
                    w.x,
                    w.y
                );
            }
            if side == "F" && lo == 0 && hi == 0 {
                assert_eq!(
                    p.top,
                    match r {
                        0 => [166, 0],
                        25000 => [169, 3],
                        50000 => [172, 6],
                        _ => unreachable!(),
                    }
                )
            }
            if (lo, hi, r) == (-50000, 50000, 50000) {
                for h in &group {
                    let (net, lock) = via[&h.at];
                    for &m in &h.local {
                        if !reachable(h, m, lo, hi) {
                            continue;
                        }
                        let (id, pad_net) = pads[&(side, m.at)];
                        assert_eq!(net, pad_net, "different net on {id}");
                        if m.touches(h.at, 300000) {
                            assert!(at_rest.insert((side, h.at, id, net)));
                            continue;
                        }
                        let [a, b] = p.pose.map(|w| {
                            let (x, y) = h.location(rotation(w.a));
                            u8::from(
                                squared(
                                    m,
                                    (x - (m.at.0 + w.x) as f64).abs(),
                                    (y - (m.at.1 + w.y) as f64).abs(),
                                ) <= (150000. + m.r as f64 - ERR).powi(2),
                            )
                        });
                        exposure.push_str(&format!(
                            "{}\t{}\t{net}\t{}\t{}\t{id}\t{a}\t{b}\n",
                            h.at.0,
                            h.at.1,
                            u8::from(lock),
                            u8::from(h.nominal)
                        ));
                    }
                }
            }
        }
        if side == "F" {
            front = group;
        } else {
            assert!(group.is_empty());
        }
    }
    assert_eq!(at_rest, nominal_set);
    println!("variable\ttarget\tlow\tlow_total\thigh\thigh_total\twitness_udeg\tu_nm\tv_nm");
    for a in [true, false] {
        for target in [173, 200, 220] {
            threshold(&front, target, a)
        }
    }
    fs::write("exposure.tsv", exposure).unwrap();
}

#[cfg(test)]
mod tests {
    use super::*;
    fn disk(at: Point) -> Shape {
        Shape {
            at,
            w: 100000,
            h: 100000,
            r: 50000,
        }
    }
    #[test]
    fn pcbnew_asymmetric_inverse() {
        // KiCad 10.0.5 oracle corpus, (10,4) mm at +45 degrees.
        let (x, y) = inverse(9.899495, -4.242641, 45.);
        assert!((x - 10.).abs() < 1e-6 && (y - 4.).abs() < 1e-6);
        let (x, y) = inverse(0., -15., 90.);
        assert!((x - 15.).abs() < 1e-10 && y.abs() < 1e-10);
    }
    #[test]
    fn signed_rotation_and_off_axis() {
        let at = (PIVOT.0 + 80_000_000, PIVOT.1 + 30_000_000);
        let h = Hole::new(at, vec![disk((at.0 - 26000, at.1 + 240000))]);
        let yes = Peak::solve(std::slice::from_ref(&h), 0, 50000, 50000);
        let no = Peak::solve(&[h], 0, -50000, -50000);
        yes.assert_resolved();
        no.assert_resolved();
        assert_eq!((yes.top, no.top), ([1, 1], [0, 0]));
    }
    #[test]
    fn interior_angle_only() {
        // Near-tangent at an intermediate positive angle with both ends clear.
        let at = (PIVOT.0 + 100_000_000, PIVOT.1);
        let h = Hole::new(at, vec![disk((at.0 + 199000, at.1 + 42000))]);
        for a in [-MAX, 0, MAX] {
            let test = Peak::solve(std::slice::from_ref(&h), 0, a, a);
            test.assert_resolved();
            assert_eq!(test.top, [0, 0]);
        }
        let arc = Peak::solve(&[h], 0, -MAX, MAX);
        arc.assert_resolved();
        assert_eq!(arc.top, [1, 1]);
    }
    #[test]
    fn distinct_hole_at_two_openings() {
        let h = Hole::new(
            PIVOT,
            vec![
                disk((PIVOT.0 - 200000, PIVOT.1)),
                disk((PIVOT.0 + 200000, PIVOT.1)),
            ],
        );
        let p = Peak::solve(&[h], 50000, -MAX, MAX);
        p.assert_resolved();
        assert_eq!(p.top, [1, 0]);
    }
    #[test]
    fn rounded_corner_equivalence() {
        let h = Hole::new(
            PIVOT,
            vec![Shape {
                at: (PIVOT.0 + 170000, PIVOT.1 + 180000),
                r: 50000,
                w: 200000,
                h: 140000,
            }],
        );
        assert!(h.nominal);
        for x in [-1, 0, 1] {
            let p = Pose { x, y: 0, a: 0 };
            assert_eq!(h.touches(p, rotation(0)), x <= 0);
            assert_eq!(
                h.touches(p, rotation(0)),
                h.local[0].touches((PIVOT.0 - x, PIVOT.1), 300000)
            );
        }
    }
}
