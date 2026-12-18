// All inputs are in the unit's top view, with Y increasing downwards.
use std::collections::BTreeMap;
#[derive(Clone)]
struct Board {
    job: &'static str,
    x: f64,
    y: f64,
    width: i32,
    height: f64,
    count: usize,
    holes: usize,
    mask: usize,
}
const UNITS: [Board; 3] = [
    Board {
        job: "r8",
        x: 20.,
        y: 20.,
        width: 206,
        height: 76.,
        count: 343,
        holes: 1386,
        mask: 1129,
    },
    Board {
        job: "ui",
        x: 20.,
        y: 20.,
        width: 170,
        height: 81.,
        count: 47,
        holes: 164,
        mask: 226,
    },
    Board {
        job: "tab",
        x: 204.,
        y: 47.,
        width: 64,
        height: 32.,
        count: 6,
        holes: 26,
        mask: 38,
    },
];
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
enum Kind {
    Part,
    Mask,
    Bore,
    Via,
    Opening,
}
use Kind::*;
#[derive(Clone)]
struct Obstacle {
    kind: Kind,
    label: String,
    shape: Flash,
}
fn rect(l: f64, t: f64, r: f64, b: f64) -> Flash {
    assert!(l <= r && t <= b);
    Flash {
        x: (l + r) / 2.,
        y: (t + b) / 2.,
        s: Shape {
            a: (r - l) / 2.,
            b: (b - t) / 2.,
            r: 0.,
        },
        id: String::new(),
        pin: String::new(),
        net: String::new(),
    }
}
fn rows(s: &str) -> impl Iterator<Item = Vec<&str>> {
    s.lines().skip(1).map(|l| l.split('\t').collect())
}
impl Board {
    fn obstacles(&self) -> Vec<Obstacle> {
        let job = self.job;
        let mut out = Vec::new();
        let fab = fs::read_to_string("all-placements.tsv").unwrap();
        let step = fs::read_to_string("bodies.tsv").unwrap();
        let mut drawings: BTreeMap<_, _> = rows(&fab)
            .filter(|r| r[0] == job)
            .map(|r| ((r[1], r[2]), r))
            .collect();
        assert_eq!(drawings.len(), self.count);
        for s in rows(&step).filter(|r| r[0] == job) {
            let f = drawings.remove(&(s[1], s[2])).unwrap();
            let mut shape = rect(
                n(s[3]).min(n(f[6])),
                n(s[4]).min(n(f[7])),
                n(s[5]).max(n(f[8])),
                n(s[6]).max(n(f[9])),
            );
            if job == "r8" && matches!(s[1], "C45" | "D5" | "R75") {
                shape.s.b += 0.05;
            }
            out.push(Obstacle {
                kind: Part,
                label: format!("{} {}", s[1], s[2]),
                shape,
            });
        }
        assert!(drawings.is_empty());
        let bores = bores(job);
        assert_eq!(bores.len(), self.holes);
        for h in bores {
            out.push(Obstacle {
                kind: if h.id == "via" { Via } else { Bore },
                label: format!("{} {:.3}/{:.3}", h.id, h.x, h.y),
                shape: h,
            });
        }
        for side in [true, false] {
            for m in flashes(job, side, "Mask", &mut vec![]) {
                out.push(Obstacle {
                    kind: Mask,
                    label: format!("{} {}", if side { "F" } else { "B" }, m.id),
                    shape: m,
                });
            }
        }
        assert_eq!(out.iter().filter(|o| o.kind == Mask).count(), self.mask);
        if job == "r8" {
            for (x, y) in [
                (24., 92.),
                (32., 36.),
                (123., 92.),
                (133., 24.),
                (222., 30.),
                (222., 92.),
            ] {
                let mut shape = rect(x, y, x, y);
                shape.s = Shape::circle(4.);
                out.push(Obstacle {
                    kind: Opening,
                    label: format!("cutout {x}/{y}"),
                    shape,
                });
            }
        } else if job == "ui" {
            out.push(Obstacle {
                kind: Opening,
                label: "window".into(),
                shape: rect(32., 62., 54., 74.),
            });
            out.push(Obstacle {
                kind: Opening,
                label: "notch".into(),
                shape: rect(20., 54.3, 23.7, 57.7),
            });
        }
        out
    }
    fn segment(&self, x: f64, top: bool, width: f64) -> Flash {
        let y = self.y + if top { 0. } else { self.height };
        let half = width / 2. + 1.;
        rect(self.x + x - half, y, self.x + x + half, y)
    }
}
