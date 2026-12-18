// Integer-pm search along board Y. The original U674 verifier remains the
// authority for each constructive result. All interval endpoints are inclusive.
use std::io::{self, Read};
type N = i128;
const MM: N = 1_000_000_000;
const NM: N = 1000;
fn ceil_root(x: N) -> N {
    if x == 0 {
        0
    } else {
        (x - 1).isqrt() + 1
    }
}

struct Slice {
    // Each tuple bounds one rotated corner's displacement from its bore.
    disks: Vec<[N; 3]>,
    // Fixed horizontal gap, top and bottom differences, required gap.
    rear: Vec<[N; 4]>,
}

impl Slice {
    fn intervals(&self, reserve: N) -> Vec<(N, N)> {
        let (mut lo, mut hi) = (-1000 * MM, 1000 * MM);
        for &[x, y, r] in &self.disks {
            // Two pm absorb truncating each disk center to integer pm.
            let radius = r - reserve - NM - 2;
            if radius < x.abs() {
                return vec![];
            }
            let reach = (radius * radius - x * x).isqrt();
            lo = lo.max(y - reach);
            hi = hi.min(y + reach);
            if lo > hi {
                return vec![];
            }
        }
        let mut spans = vec![(lo, hi)];
        for &[x, a, b, base] in &self.rear {
            let radius = base + reserve;
            if x >= radius {
                continue;
            }
            let delta = ceil_root(radius * radius - x * x);
            // Component is below at y<=a-delta, or above at y>=b+delta.
            let mut next = Vec::new();
            for (l, h) in spans {
                if l <= a - delta {
                    next.push((l, h.min(a - delta)));
                }
                if h >= b + delta {
                    next.push((l.max(b + delta), h));
                }
            }
            spans = next;
        }
        spans
    }
    fn solve(&self) -> Option<(N, N)> {
        if self.intervals(0).is_empty() {
            return None;
        }
        let (mut ok, mut fail) = (0, self.disks.iter().map(|d| d[2]).min().unwrap());
        while fail - ok > 1 {
            let mid = (fail + ok) / 2;
            if self.intervals(mid).is_empty() {
                fail = mid;
            } else {
                ok = mid;
            }
        }
        let (lo, hi) = self.intervals(ok)[0];
        Some(((lo + hi).div_euclid(2), ok))
    }
}

// Upper bound independent of yaw, translation and the solver's chosen pose.
// The inserted rectangle contains a square. The installed profile contains
// a disk. Bound the distance of that disk from the expanded SMD rectangle.
fn upper([x, y, r, half, reach, err]: [N; 6], [sx, sy]: [N; 2], wx: N, wy: N) -> N {
    assert!(r > 0 && half >= 0 && r * r >= 2 * half * half && reach >= 0);
    let offset = ceil_root(r * r - half * half) - half;
    let dx = ((x - sx).abs() - wx).max(0);
    let dy = ((y - sy).abs() - wy).max(0);
    // Distance to a set is 1-Lipschitz. Add 2 pm for the rounded bore.
    (ceil_root(dx * dx + dy * dy) + offset + 2 - reach).max(0) - MM / 10 - err - NM
}

fn main() {
    let mut buf = String::new();
    io::stdin().read_to_string(&mut buf).unwrap();
    let mut lines = buf.lines();
    fn row<const K: usize>(line: &str) -> [N; K] {
        let v: Vec<N> = line
            .split_whitespace()
            .map(|s| s.parse::<N>().unwrap())
            .collect();
        assert!(v.iter().all(|&n| (-20000 * MM..=20000 * MM).contains(&n)));
        v.try_into().unwrap()
    }
    let [wx, wy, dx] = row(lines.next().unwrap());
    let parts: Vec<[N; 2]> = (0..8).map(|_| row(lines.next().unwrap())).collect();
    let mut slice = Slice {
        disks: vec![],
        rear: vec![],
    };
    for _ in 0..16 {
        let [x, y, r] = row(lines.next().unwrap());
        slice.disks.push([x - dx, y, r]);
    }
    let mut best = (N::MAX, 0, 0);
    for pin in 1..=4 {
        let bore = row(lines.next().unwrap());
        let [l, r, t, b, err] = row(lines.next().unwrap());
        assert!(l < r && t < b && err >= 0);
        for (j, &[x, y]) in parts.iter().enumerate() {
            best = best.min((upper(bore, [x, y], wx, wy), pin, j));
            // Add a pm to both truncated SMD half-sizes for the lower bound.
            let horizontal = (x - wx - 1 - r).max(l - x - wx - 1).max(0);
            slice.rear.push([
                horizontal,
                y - wy - 1 - b,
                y + wy + 1 - t,
                MM + MM / 10 + err + NM,
            ]);
        }
    }
    assert!(lines.next().is_none());
    let (bound, pin, index) = best;
    println!("{bound} {pin} {index}");
    if let Some((y, reserve)) = slice.solve() {
        assert!(bound >= MM + reserve);
        println!("{y} {reserve}");
    }
}

#[test]
fn exactly_matches_lattice() {
    // Exhaust both sides of the separator, including equality, disjoint spans
    // and off-axis circular chords. Use deliberately tiny synthetic units.
    let mut count = 0;
    for x in -6..=6 {
        for xgap in 0..=7 {
            for shift in -8..=8 {
                let s = Slice {
                    disks: vec![[x, 2, NM + 2 + 7], [-1, 0, NM + 2 + 9]],
                    rear: vec![[xgap, shift - 2, shift + 2, 5], [1, 4, 6, 3]],
                };
                for slack in 0..=8 {
                    let spans = s.intervals(slack);
                    let want = |y: N| {
                        let sq = |a: N| a * a;
                        slack <= 7
                            && sq(x) + sq(y - 2) <= sq(7 - slack)
                            && 1 + sq(y) <= sq(9 - slack)
                            && sq(xgap) + sq(((y - shift).abs() - 2).max(0)) >= sq(5 + slack)
                            && 1 + sq(((y - 5).abs() - 1).max(0)) >= sq(3 + slack)
                    };
                    for y in -12..=12 {
                        assert_eq!(spans.iter().any(|&(l, h)| l <= y && y <= h), want(y));
                        count += 1;
                    }
                }
            }
        }
    }
    assert_eq!(count, 397800);
}

#[test]
fn all_angle_bound() {
    // Positions in a radius-5 example, square half side 3 and reach 2.
    // For every translate that fits, check the bound against the full box.
    for x in -8..=8 {
        for y in -8..=8 {
            for dx in -2..=2 {
                for dy in -2..=2 {
                    let sq = |v: N| v * v;
                    if sq(N::abs(dx) + 3) + sq(N::abs(dy) + 3) > 25 {
                        continue;
                    }
                    let gap =
                        (sq((N::abs(x + dx) - 4).max(0)) + sq((N::abs(y + dy) - 5).max(0))).isqrt();
                    assert!(gap - MM / 10 - NM <= upper([x, y, 5, 3, 2, 0], [0, 0], 2, 3));
                }
            }
        }
    }
}
