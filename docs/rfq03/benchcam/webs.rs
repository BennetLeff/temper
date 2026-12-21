// Axis-aligned KiCad X2 mask flashes only. Represent each as a rectangle
// of corner centres swept by its radius. Handles circles, ovals and slots.
use super::*;
#[derive(Copy, Clone)]
struct Shape {
    ax: i64,
    ay: i64,
    radius: i64,
}
fn nm(s: &str) -> i64 {
    (s.parse::<f64>().unwrap() * 1e6).round() as i64
}
fn tool(s: &str) -> (i64, Shape) {
    let (kind, values) = s.strip_suffix("*%").unwrap().split_once(',').unwrap();
    let (d, t) = kind.split_at(kind.find(|c: char| !c.is_ascii_digit()).unwrap());
    let v: Vec<_> = values.split('X').map(nm).collect();
    let (ax, ay, radius) = match (t, &v[..]) {
        ("R", [w, h]) => (w / 2, h / 2, 0),
        ("C", [diam]) => (0, 0, diam / 2),
        ("O", [w, h]) => ((w - h).max(0) / 2, (h - w).max(0) / 2, *w.min(h) / 2),
        ("RoundRect", [r, x, y, a, b, c, d, e, f, 0]) => {
            assert_eq!(
                [x.abs(), y.abs()].repeat(3),
                [a.abs(), b.abs(), c.abs(), d.abs(), e.abs(), f.abs()]
            );
            (x.abs(), y.abs(), *r)
        }
        _ => panic!("unsupported mask {s}"),
    };
    (num(d), Shape { ax, ay, radius })
}
struct Item<'a> {
    owner: &'a str,
    p: Point,
    shape: Shape,
}
impl Item<'_> {
    fn distance(&self, b: &Self) -> f64 {
        let dx = ((self.p.0 - b.p.0).abs() - self.shape.ax - b.shape.ax).max(0);
        let dy = ((self.p.1 - b.p.1).abs() - self.shape.ay - b.shape.ay).max(0);
        (dx as f64).hypot(dy as f64) - (self.shape.radius + b.shape.radius) as f64
    }
}
fn compare(items: &[Item], name: &str, limit: i64, report: &mut String) {
    let mut min = f64::MAX;
    let mut at = 0;
    let mut below = 0;
    for (i, a) in items.iter().enumerate() {
        for b in &items[..i] {
            let gap = a.distance(b);
            min = min.min(gap);
            if gap.round() as i64 <= limit {
                if (gap.round() as i64) < limit {
                    below += 1;
                } else {
                    at += 1;
                }
                writeln!(
                    report,
                    "{name},{},{:.6},{:.6},{},{:.6},{:.6},{:.6}",
                    a.owner,
                    mm(a.p.0),
                    mm(a.p.1),
                    b.owner,
                    mm(b.p.0),
                    mm(b.p.1),
                    gap / 1e6
                )
                .unwrap();
            }
        }
    }
    assert_eq!(below, 0, "spacing below {name} threshold");
    assert_eq!(at, if name == "Top" { 68 } else { 0 });
    println!(
        "{name} min {:.6} mm, {below} below {:.3}, {at} at limit",
        min / 1e6,
        mm(limit)
    );
}
pub fn check(geo: &str) {
    let (mut all, mut body, mut owners, mut openings) =
        (Set::new(), Set::new(), Set::new(), Set::new());
    let (mut contacts, mut tangent) = (0, 0);
    let mut report =
        String::from("Check,Ref A,X A mm,Y A down mm,Ref B,X B mm,Y B down mm,Gap mm\n");
    for (file, side, n) in [("F_Mask.gts", "Top", 1569), ("B_Mask.gbs", "Bottom", 218)] {
        let data = read(&format!("fab/section-{file}"));
        let mut tools = Map::new();
        let mut active = None;
        let mut owner = None;
        let mut mask = vec![];
        for line in data.lines() {
            if let Some(s) = line.strip_prefix("%ADD") {
                let (id, shape) = tool(s);
                assert!(tools.insert(id, shape).is_none());
            } else if let Some(s) = line.strip_prefix("%TO.C,") {
                owner = Some(s.strip_suffix("*%").unwrap());
            } else if line == "%TD*%" {
                owner = None;
            } else if line.starts_with('D') {
                active = Some(tools[&num(line[1..].strip_suffix('*').unwrap())]);
            } else if line.starts_with('X') {
                let (x, y) = line[1..]
                    .strip_suffix("D03*")
                    .unwrap()
                    .split_once('Y')
                    .unwrap();
                mask.push(Item {
                    owner: owner.unwrap(),
                    p: (num(x), -num(y)),
                    shape: active.unwrap(),
                });
            }
        }
        assert_eq!(mask.len(), n);
        compare(&mask, side, 200000, &mut report);
        let vias: Vec<_> = table(geo).filter(|a| a[0] == "v").collect();
        let mut hits = 0;
        for a in &mask {
            for b in &vias {
                let hole = Item {
                    owner: "via",
                    p: (num(b[1]), num(b[2])),
                    shape: Shape {
                        ax: 0,
                        ay: 0,
                        radius: num(b[3]) / 2,
                    },
                };
                let gap = a.distance(&hole);
                if gap <= 0.0 {
                    assert_eq!(hole.shape.radius, 150000);
                    all.insert(hole.p);
                    if !a.owner.starts_with("TP") {
                        body.insert(hole.p);
                        owners.insert(a.owner.to_owned());
                        openings.insert((side, a.owner.to_owned(), a.p));
                        contacts += 1;
                        if gap == 0.0 {
                            tangent += 1;
                        }
                    }
                    hits += 1;
                    writeln!(
                        report,
                        "{side} via drill at opening,{},{:.6},{:.6},via,{:.6},{:.6},{:.6}",
                        a.owner,
                        mm(a.p.0),
                        mm(a.p.1),
                        mm(hole.p.0),
                        mm(hole.p.1),
                        gap / 1e6
                    )
                    .unwrap();
                }
            }
        }
        assert_eq!(hits, if side == "Top" { 134 } else { 16 });
        println!("{side} mask openings touching via drill: {hits}");
    }
    assert_eq!(
        (
            all.len(),
            body.len(),
            owners.len(),
            openings.len(),
            contacts,
            tangent
        ),
        (143, 124, 71, 108, 130, 4)
    );
    let mut pads = vec![];
    let mut vias = vec![];
    for r in table(geo) {
        if r[0] == "p" && num(r[7]) > 0 {
            pads.push(Item {
                owner: r[1],
                p: (num(r[3]), num(r[4])),
                shape: Shape {
                    ax: 0,
                    ay: (num(r[8]) - num(r[7])) / 2,
                    radius: num(r[7]) / 2,
                },
            });
        }
        if r[0] == "v" {
            vias.push(Item {
                owner: r[5],
                p: (num(r[1]), num(r[2])),
                shape: Shape {
                    ax: 0,
                    ay: 0,
                    radius: num(r[3]) / 2,
                },
            });
        }
    }
    compare(&pads, "Pad holes", 450000, &mut report);
    compare(&vias, "Via holes", 200000, &mut report);
    write("Inspection.csv", report).unwrap();
}
