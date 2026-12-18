// Bound a whole common-translation disk, including points between grid samples.
// Coordinates are nm. Touching includes tangency. Refuse unresolved subcells.
include!("shapes.rs");
#[derive(Clone, Copy)]
struct Cell {
    lo: Point,
    hi: Point,
}
impl Cell {
    fn clamp(self, p: Point) -> Point {
        (
            p.0.clamp(self.lo.0, self.hi.0),
            p.1.clamp(self.lo.1, self.hi.1),
        )
    }
    fn cut(self) -> [Self; 2] {
        let mut left = self;
        let mut right = self;
        let (x, y) = (self.hi.0 - self.lo.0, self.hi.1 - self.lo.1);
        assert!(
            x > 1 || y > 1,
            "unresolved translation cell {:?} {:?}",
            self.lo,
            self.hi
        );
        if x >= y {
            left.hi.0 = self.lo.0 + x / 2;
            right.lo.0 = left.hi.0
        } else {
            left.hi.1 = self.lo.1 + y / 2;
            right.lo.1 = left.hi.1
        }
        [left, right]
    }
}
struct Hit {
    at: Point,
    nominal: bool,
    masks: Vec<Shape>,
}
impl Hit {
    fn touches(&self, m: Shape, d: Point) -> bool {
        m.touches((self.at.0 - d.0, self.at.1 - d.1), 300000)
    }
    fn possible(&self, c: Cell) -> bool {
        self.masks.iter().any(|&m| {
            let q = c.clamp((self.at.0 - m.at.0, self.at.1 - m.at.1));
            self.touches(m, q)
        })
    }
}
fn norm2(p: Point) -> i64 {
    p.0 * p.0 + p.1 * p.1
}
#[derive(Default, Clone, Copy)]
struct Record {
    score: usize,
    point: Point,
    added: usize,
    total: usize,
}
#[derive(Default)]
struct Search {
    best: [Record; 2],
    pending: [usize; 2],
    visited: usize,
}
impl Search {
    fn sample(&mut self, active: &[&Hit], p: Point) {
        let mut added = 0;
        let mut total = 0;
        for h in active {
            if h.masks.iter().any(|&m| h.touches(m, p)) {
                total += 1;
                added += usize::from(!h.nominal);
            }
        }
        for (best, score) in self.best.iter_mut().zip([added, total]) {
            if score > best.score {
                *best = Record {
                    score,
                    point: p,
                    added,
                    total,
                }
            }
        }
    }
    fn visit(&mut self, items: &[&Hit], cell: Cell, r: i64) {
        let p = cell.clamp((0, 0));
        if norm2(p) > r * r {
            return;
        }
        self.visited += 1;
        let active: Vec<_> = items.iter().copied().filter(|h| h.possible(cell)).collect();
        let added = active.iter().filter(|h| !h.nominal).count();
        if added <= self.best[0].score && active.len() <= self.best[1].score {
            return;
        }
        self.sample(&active, p);
        let center = (
            cell.lo.0 + (cell.hi.0 - cell.lo.0) / 2,
            cell.lo.1 + (cell.hi.1 - cell.lo.1) / 2,
        );
        if norm2(center) <= r * r {
            self.sample(&active, center)
        }
        if added <= self.best[0].score && active.len() <= self.best[1].score {
            return;
        }
        if cell.hi.0 - cell.lo.0 <= 1 && cell.hi.1 - cell.lo.1 <= 1 {
            self.pending[0] = self.pending[0].max(added);
            self.pending[1] = self.pending[1].max(active.len());
            return;
        }
        for c in cell.cut() {
            self.visit(&active, c, r)
        }
    }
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
            _ => panic!("unexpected row"),
        }
    }
    assert_eq!((holes.len(), masks.len()), (1328, 1129));
    println!("face\tradius_nm\tobjective\tnominal\tadded\tlost\ttotal\tdx_nm\tdy_nm\tcells");
    for side in ["F", "B"] {
        let mut hits = Vec::new();
        for &at in &holes {
            let local: Vec<Shape> = masks
                .iter()
                .filter(|(s, _, m)| *s == side && m.expanded(100000).touches(at, 300000))
                .map(|(_, _, m)| *m)
                .collect();
            if !local.is_empty() {
                hits.push(Hit {
                    at,
                    nominal: local.iter().any(|m| m.touches(at, 300000)),
                    masks: local,
                });
            }
        }
        let nominal = hits.iter().filter(|h| h.nominal).count();
        let active: Vec<_> = hits.iter().collect();
        for r in [
            25000i64, 50000, 60000, 65000, 66000, 66500, 67000, 68000, 70000, 74000, 75000, 100000,
        ] {
            let mut search = Search::default();
            search.visit(
                &active,
                Cell {
                    lo: (-r, -r),
                    hi: (r, r),
                },
                r,
            );
            for (upper, record) in search.pending.iter().zip(search.best) {
                assert!(
                    *upper <= record.score,
                    "unresolved bound {upper} vs {}",
                    record.score
                )
            }
            for (label, record) in ["added", "total"].into_iter().zip(search.best) {
                let Record {
                    point: (x, y),
                    added,
                    total,
                    ..
                } = record;
                let lost = nominal + added - total;
                println!(
                    "{side}\t{r}\t{label}\t{nominal}\t{added}\t{lost}\t{total}\t{x}\t{y}\t{}",
                    search.visited
                );
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn disc(x: i64, y: i64) -> Shape {
        Shape {
            at: (x, y),
            w: 100000,
            h: 100000,
            r: 50000,
        }
    }
    #[test]
    fn rounded_corner_and_sign() {
        let hit = Hit {
            at: (0, 0),
            nominal: false,
            masks: vec![disc(-120000, -160001)],
        };
        let c = Cell {
            lo: (-5, -10),
            hi: (0, 0),
        };
        assert!(!hit.possible(c));
        assert!(hit.possible(Cell { hi: (0, 1), ..c }));
    }
    #[test]
    fn continuous_peak_between_microns() {
        // Both discs cover the drill only for 399..401 nm of common X travel.
        let a = Hit {
            at: (0, 0),
            nominal: false,
            masks: vec![disc(-200399, 0)],
        };
        let b = Hit {
            at: (0, 0),
            nominal: true,
            masks: vec![disc(199599, 0)],
        };
        let mut search = Search::default();
        search.visit(
            &[&a, &b],
            Cell {
                lo: (-1000, -1000),
                hi: (1000, 1000),
            },
            1000,
        );
        assert_eq!(search.best[1].score, 2);
        assert!((399..=401).contains(&search.best[1].point.0));
        assert!(search.pending[1] <= 2);
    }
    #[test]
    fn one_hole_two_openings() {
        let a = Hit {
            at: (0, 0),
            nominal: true,
            masks: vec![disc(-1000, 0), disc(1000, 0)],
        };
        let mut search = Search::default();
        search.visit(
            &[&a],
            Cell {
                lo: (-50000, -50000),
                hi: (50000, 50000),
            },
            50000,
        );
        assert_eq!((search.best[0].score, search.best[1].score), (0, 1));
    }
}
