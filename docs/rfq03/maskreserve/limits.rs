// Include the exact U319 continuous XY bounds. Expansion by delta/2 grows
// the physical hole while retaining the same nominal 300 um contact predicate.
fn bounds(hits: &[&Hit], r: i64) -> Search {
    let mut s = Search::default();
    for p in [(r, 0), (-r, 0), (0, r), (0, -r)] {
        s.sample(hits, p);
    }
    s.visit(
        hits,
        Cell {
            lo: (-r, -r),
            hi: (r, r),
        },
        r,
    );
    s
}
fn solve(hits: &[&Hit], r: i64) -> [Record; 2] {
    let s = bounds(hits, r);
    for (limit, winner) in s.pending.iter().zip(s.best) {
        assert!(
            *limit <= winner.score,
            "unresolved at {r} nm, {limit} vs {}",
            winner.score
        );
    }
    s.best
}
fn threshold(hits: &[&Hit], goal: usize) -> (i64, Record, i64, Record) {
    // Nested disks allow bisection. Use coarser endpoints for the dense 300-hit threshold.
    let step = if goal == 300 { 250 } else { 50 };
    let (mut lo, mut hi) = (0, 100000 / step);
    let (mut low, mut high) = (solve(hits, 0)[1], solve(hits, 100000)[1]);
    assert!(low.total < goal && high.total >= goal);
    while hi - lo > 1 {
        let mid = (lo + hi) / 2;
        let search = bounds(hits, mid * step);
        let bound = search.best[1];
        assert!(
            bound.total >= goal || search.pending[1] < goal,
            "cannot bracket {goal} at {} nm",
            mid * step
        );
        if bound.total >= goal {
            hi = mid;
            high = bound;
        } else {
            lo = mid;
            low = bound;
        }
    }
    assert!(
        bounds(hits, lo * step).pending[1] <= low.total
            && bounds(hits, hi * step).pending[1] <= high.total,
        "unresolved endpoint {goal} at {} or {} nm",
        lo * step,
        hi * step
    );
    (lo * step, low, hi * step, high)
}
fn main() {
    let art = fs::read_to_string("rim.art").unwrap();
    let data = fs::read_to_string("geometry.tsv").unwrap();
    let mut masks = BTreeSet::new();
    let mut centers = BTreeSet::new();
    let mut locked = BTreeSet::new();
    let mut actual = BTreeSet::<Point>::new();
    for row in data.lines() {
        let f: Vec<_> = row.split('\t').collect();
        if f[1] != "via" {
            continue;
        }
        let native = |i: usize| f[i].parse::<i64>().unwrap();
        let hit = (native(2), native(3));
        assert!(centers.insert(hit));
        if f[8] == "1" {
            assert!(locked.insert(hit));
        }
    }
    for row in art.lines() {
        let f: Vec<_> = row.split('\t').collect();
        match f[..] {
            ["Mask", side @ ("F" | "B"), part, _, _, _, _, _] => {
                assert!(masks.insert((side, part, shape(&f, 3))))
            }
            ["ViaDrill", "Plated", x, y, "300000"] => {
                assert!(actual.insert((x.parse().unwrap(), y.parse().unwrap())))
            }
            ["ComponentDrill", ..] | ["Paste", ..] => (),
            _ => panic!("unknown plot row"),
        }
    }
    assert_eq!((actual.len(), masks.len(), locked.len()), (1328, 1129, 468));
    let native_locked = locked;
    let mut locked = BTreeSet::new();
    assert_eq!(centers.len(), 1328);
    for &p in &actual {
        let mut close = centers
            .iter()
            .copied()
            .filter(|q| (q.0 - p.0).abs() <= 500 && (q.1 - p.1).abs() <= 500);
        let q = close.next().unwrap();
        assert!(close.next().is_none());
        assert!(centers.remove(&q));
        if native_locked.contains(&q) {
            assert!(locked.insert(p));
        }
    }
    assert_eq!(locked.len(), 468);

    let mut output=String::from("side\tdiameter_nm\tradius_nm\tobjective\tadded\tlost\ttotal\tlocked_added_at_witness\tdx_nm\tdy_nm\n");
    let mut steps = String::from(
        "diameter_nm\tlocked_target\tlow_nm\tmaximum_low\thigh_nm\tmaximum_high\tdx_nm\tdy_nm\n",
    );
    let control = std::env::args().nth(1).as_deref() == Some("control");
    let mut budget = String::from(
        "diameter_nm\ttarget_total\tlow_nm\tmaximum_low\thigh_nm\tmaximum_high\tdx_nm\tdy_nm\n",
    );
    for diameter in [300000, 310000, 325000] {
        if diameter > 300000 && control {
            break;
        }

        let grow = (diameter - 300000) / 2;
        for side in ["F", "B"] {
            let mut hits = Vec::new();
            for &at in &actual {
                let near: Vec<_> = masks
                    .iter()
                    .filter(|(face, _, m)| {
                        *face == side && m.expanded(100000).touches(at, diameter)
                    })
                    .map(|(_, _, m)| *m)
                    .collect();
                if !near.is_empty() {
                    hits.push(Hit {
                        at,
                        nominal: near.iter().any(|m| m.touches(at, 300000)),
                        masks: near.into_iter().map(|m| m.expanded(grow)).collect(),
                    });
                }
            }
            let nominal = hits.iter().filter(|h| h.nominal).count();
            assert_eq!(nominal, if side == "F" { 166 } else { 0 });
            let all: Vec<_> = hits.iter().collect();
            let constrained: Vec<_> = all
                .iter()
                .copied()
                .filter(|h| !h.nominal && locked.contains(&h.at))
                .collect();
            for radius in [
                0, 25000, 50000, 55000, 60000, 65000, 66000, 66500, 67000, 68000, 70000, 74000,
                75000, 100000,
            ] {
                for (name, hit) in ["added", "total"].into_iter().zip(solve(&all, radius)) {
                    let (x, y) = hit.point;
                    let count = constrained
                        .iter()
                        .filter(|h| h.masks.iter().any(|&m| h.touches(m, (x, y))))
                        .count();
                    let (added, total) = (hit.added, hit.total);
                    let lost = nominal + added - total;
                    output.push_str(&format!("{side}\t{diameter}\t{radius}\t{name}\t{added}\t{lost}\t{total}\t{count}\t{x}\t{y}\n"));
                }
            }
            if side == "F" && !control {
                for goal in [173, 200, 300] {
                    let (lo, l, hi, h) = threshold(&all, goal);
                    let (x, y) = h.point;
                    budget.push_str(&format!(
                        "{diameter}\t{goal}\t{lo}\t{}\t{hi}\t{}\t{x}\t{y}\n",
                        l.total, h.total
                    ));
                }

                for goal in [1, 2, 10, 50, 100, 130, 190] {
                    let (lo, l, hi, h) = threshold(&constrained, goal);
                    let (x, y) = h.point;
                    steps.push_str(&format!(
                        "{diameter}\t{goal}\t{lo}\t{}\t{hi}\t{}\t{x}\t{y}\n",
                        l.total, h.total
                    ));
                }
            }
        }
    }
    fs::write("steps.tsv", steps).unwrap();
    fs::write("limits.tsv", output).unwrap();
    fs::write("budget.tsv", budget).unwrap();
}
#[cfg(test)]
mod scenarios {
    use super::*;
    #[test]
    fn inflated_mask_equals_increased_diameter() {
        let m = Shape {
            at: (0, 0),
            w: 800000,
            h: 400000,
            r: 50000,
        };
        for grow in [5000, 12500] {
            for p in [(600001, 0), (410000, 330000), (500000, 221000), (0, 0)] {
                assert_eq!(
                    m.expanded(grow).touches(p, 300000),
                    m.touches(p, 300000 + 2 * grow)
                );
            }
        }
    }
    #[test]
    fn cardinal_tangency() {
        let m = Shape {
            at: (0, 0),
            w: 800000,
            h: 400000,
            r: 50000,
        };
        let h = Hit {
            at: (568000, 0),
            nominal: false,
            masks: vec![m],
        };
        let (lo, l, hi, r) = threshold(&[&h], 1);
        assert_eq!(
            (lo, l.total, hi, r.total, r.point),
            (17950, 0, 18000, 1, (18000, 0))
        );
    }
}
