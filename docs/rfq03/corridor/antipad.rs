//! C34 via openings against F/In2 paths and front lands. No fill polygons,
//! zone overrides or sampling grid. Exact predicates in doubled nanometres.
use std::{cmp::Ordering, collections::BTreeSet, fs};
type Point = (i128, i128);
fn xy(x: &str, y: &str) -> Point {
    (
        2 * x.parse::<i128>().unwrap(),
        2 * y.parse::<i128>().unwrap(),
    )
}

#[derive(Clone, Copy)]
enum Copper {
    Track {
        a: Point,
        b: Point,
        width: i128,
    },
    Land {
        center: Point,
        w: i128,
        h: i128,
        round: i128,
    },
}

#[derive(Clone, Copy)]
struct Distance {
    square: i128,
    divisor: i128,
    // Offset from centerline or rounded rectangle core to the copper edge.
    offset: i128,
}
impl Distance {
    fn test(self, gap: i128) -> Ordering {
        // A 0.600 mm via plus the full 0.200 mm radial clearance.
        let need = 2 * (500_000 + gap) + self.offset;
        self.square.cmp(&(need * need * self.divisor))
    }
    fn mm(self) -> f64 {
        ((self.square as f64 / self.divisor as f64).sqrt() - self.offset as f64 - 1_000_000.) / 2e6
    }
}
impl Copper {
    fn distance(self, (x, y): Point) -> Distance {
        match self {
            Self::Land {
                center: (cx, cy),
                w,
                h,
                round,
            } => {
                let u = ((x - cx).abs() - w + 2 * round).max(0);
                let v = ((y - cy).abs() - h + 2 * round).max(0);
                Distance {
                    square: u * u + v * v,
                    divisor: 1,
                    offset: 2 * round,
                }
            }
            Self::Track {
                a: (a, b),
                b: (c, d),
                width,
            } => {
                let (dx, dy) = (c - a, d - b);
                let length = dx * dx + dy * dy;
                assert!(length > 0);
                let dot = (x - a) * dx + (y - b) * dy;
                let (square, divisor) = if dot <= 0 {
                    ((x - a).pow(2) + (y - b).pow(2), 1)
                } else if dot >= length {
                    ((x - c).pow(2) + (y - d).pow(2), 1)
                } else {
                    (((x - a) * dy - (y - b) * dx).pow(2), length)
                };
                Distance {
                    square,
                    divisor,
                    offset: width,
                }
            }
        }
    }
}

fn main() {
    let source = fs::read_to_string("analog.txt").unwrap();
    let analog: BTreeSet<_> = source.lines().collect();
    let pads = fs::read_to_string("hole-check/trial.nm").unwrap();
    let drill = fs::read_to_string("hole-check/export.nm").unwrap();
    let centers: Vec<_> = drill
        .lines()
        .map(|l| {
            let (x, y) = l.split_once('\t').unwrap();
            xy(x, y)
        })
        .collect();
    assert_eq!(centers.len(), 1328);
    println!(
        "case\tnet\tfeature\tx_nm\ty_nm\tvia_net\tvia_x_nm\tvia_y_nm\tgap_mm\trelation_to_125um"
    );
    for case in ["extended", "fixed", "revised", "rounded"] {
        let rounded = case == "rounded";
        let folder = if rounded { "revised" } else { case };
        let data = fs::read_to_string(format!("{folder}/geometry.tsv")).unwrap();
        let mut features = vec![];
        let mut holes = vec![];
        for line in data.lines() {
            let r: Vec<_> = line.split('\t').collect();
            let (net, layer, a, b) = (r[0], r[1], xy(r[2], r[3]), xy(r[4], r[5]));
            if layer == "via" {
                assert!(a == b && r[6] == "600000" && r[7] == "300000");
                if net == "selv_gnd" {
                    continue;
                }
                let p = if rounded {
                    let mut near = centers
                        .iter()
                        .copied()
                        .filter(|p| (p.0 - a.0).abs() <= 1000 && (p.1 - a.1).abs() <= 1000);
                    let p = near.next().unwrap();
                    assert!(near.next().is_none());
                    p
                } else {
                    a
                };
                holes.push((net, p));
            } else if analog.contains(net) && matches!(layer, "F.Cu" | "In2.Cu") {
                features.push((
                    net,
                    layer,
                    a,
                    Copper::Track {
                        a,
                        b,
                        width: r[6].parse().unwrap(),
                    },
                ));
            }
        }
        let count = features.len();
        assert_eq!(count, if case == "extended" { 766 } else { 719 });
        // All poses and lands are fixed across the three boards. The drill adapter
        // checks shape types, rectilinear rotations and zero offsets.
        for line in pads.lines() {
            let r: Vec<_> = line.split('\t').collect();
            if r[0] == "hole" || !analog.contains(r[1]) || r[7] != "F" {
                continue;
            }
            let center = xy(r[2], r[3]);
            features.push((
                r[1],
                r[8],
                center,
                Copper::Land {
                    center,
                    w: r[4].parse().unwrap(),
                    h: r[5].parse().unwrap(),
                    round: r[6].parse().unwrap(),
                },
            ));
        }
        assert_eq!(features.len() - count, 76);
        let mut misses = vec![];
        let mut pairs = 0;
        for (name, kind, (x, y), shape) in features {
            for &(net, p) in &holes {
                if net == name {
                    continue;
                }
                pairs += 1;
                let d = shape.distance(p);
                if d.test(150_000) == Ordering::Greater {
                    continue;
                }
                let verdict = match d.test(125_000) {
                    Ordering::Less => {
                        misses.push((kind, net));
                        "below"
                    }
                    Ordering::Equal => "at",
                    Ordering::Greater => "above",
                };
                println!(
                    "{case}\t{name}\t{kind}\t{}\t{}\t{net}\t{}\t{}\t{:.9}\t{verdict}",
                    x / 2,
                    y / 2,
                    p.0 / 2,
                    p.1 / 2,
                    d.mm()
                );
            }
        }
        eprintln!(
            "{case}: {pairs} pairs against {} non-ground vias, {} shortfalls",
            holes.len(),
            misses.len()
        );
        match case {
            "extended" => assert!(!misses.is_empty()),
            "fixed" => assert_eq!(misses, [("C117.2", "rtd2_force_n")]),
            _ => assert!(misses.is_empty(), "{misses:?}"),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn horizontal_tangent_and_end_cap() {
        let t = Copper::Track {
            a: (0, 0),
            b: (4_000_000, 0),
            width: 150_000,
        };
        assert_eq!(
            t.distance((500_000, 1_400_000)).test(125_000),
            Ordering::Equal
        );
        assert_eq!(
            t.distance((500_000, 1_399_998)).test(125_000),
            Ordering::Less
        );
        assert_eq!(t.distance((-1_400_002, 0)).test(125_000), Ordering::Greater);
    }
    #[test]
    fn diagonal_projection() {
        let t = Copper::Track {
            a: (0, 0),
            b: (6_000_000, 8_000_000),
            width: 150_000,
        };
        assert_eq!(
            t.distance((3_000_000 + 1_120_000, 4_000_000 - 840_000))
                .test(125_000),
            Ordering::Equal
        );
    }
    #[test]
    fn rounded_corner() {
        let p = Copper::Land {
            center: (0, 0),
            w: 1_000_000,
            h: 2_000_000,
            round: 250_000,
        };
        assert_eq!(
            p.distance((500_000 + 1_050_000, 1_500_000 + 1_400_000))
                .test(125_000),
            Ordering::Equal
        );
    }
}
