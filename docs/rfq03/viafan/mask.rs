// Use the existing X2 shape reader and exact doubled-nm contact predicate.
include!("shapes.rs");
fn main() {
    let art = fs::read_to_string("rim.art").unwrap();
    let mut masks = BTreeSet::new();
    let mut holes = BTreeSet::new();
    for line in art.lines() {
        let r: Vec<_> = line.split('\t').collect();
        match r[..] {
            ["Mask", side @ ("F" | "B"), part, _, _, _, _, _] => {
                assert!(masks.insert((side, part, shape(&r, 3))));
            }
            ["ViaDrill", "Plated", x, y, "300000"] => {
                assert!(holes.insert((x.parse::<i64>().unwrap(), y.parse::<i64>().unwrap())));
            }
            ["ComponentDrill", ..] | ["Paste", ..] => (),
            _ => panic!("unexpected artwork {line}"),
        }
    }
    assert_eq!((holes.len(), masks.len()), (1328, 1129));
    let input = fs::read_to_string("moves.tsv").unwrap();
    let mut moved = BTreeMap::new();
    for line in input.lines() {
        let f: Vec<_> = line.split('\t').collect();
        let target = (f[4].parse().unwrap(), f[5].parse().unwrap());
        let hits: Vec<_> = holes.iter().copied().filter(|&p| near(p, target)).collect();
        assert_eq!(hits.len(), 1);
        assert!(moved.insert(hits[0], f[0]).is_none());
    }
    assert_eq!(moved.len(), 27);
    println!(
        "x_nm\ty_nm\tmove\tface\tnearest_part\tmask_x_nm\tmask_y_nm\tgap_um\twithin_50\twithin_100"
    );
    let mut report =
        String::from("face\tradius_um\tposes\tmaximize\tdx_um\tdy_um\tadded\tlost\ttotal\n");
    for side in ["F", "B"] {
        common(side, &holes, &masks, &mut report);
        let mut counts = [0; 3];
        for &p in &holes {
            let changed = moved.get(&p);
            let flashes = masks.iter().filter(|(face, _, _)| *face == side);
            let (_, part, s) = flashes
                .min_by(|(_, _, a), (_, _, b)| gap(*a, p).total_cmp(&gap(*b, p)))
                .unwrap();
            if s.touches(p, 300000) {
                assert!(changed.is_none());
                counts[0] += 1;
                continue;
            }
            let c = |radial| s.expanded(radial).touches(p, 300000);
            let (a, b) = (usize::from(c(50000)), usize::from(c(100000)));
            counts[1] += a;
            counts[2] += b;
            if changed.is_some() {
                assert!(!c(160000), "moved via too close {p:?}");
            }
            if changed.is_some() || b == 1 {
                println!(
                    "{}\t{}\t{}\t{side}\t{part}\t{}\t{}\t{:.6}\t{a}\t{b}",
                    p.0,
                    p.1,
                    changed.unwrap_or(&"-"),
                    s.at.0,
                    s.at.1,
                    gap(*s, p) / 1000.
                );
            }
        }
        eprintln!(
            "{side} nominal {}, additional at 50 um {}, at 100 um {}",
            counts[0], counts[1], counts[2]
        );
        assert_eq!(counts[0], if side == "F" { 166 } else { 0 });
    }
    fs::write("grid.tsv", report).unwrap();
}
// Screen a common XY displacement on the whole layer, retaining all
// possible competing openings for each hit within the largest search disk.
fn common(
    side: &str,
    holes: &BTreeSet<Point>,
    masks: &BTreeSet<(&str, &str, Shape)>,
    report: &mut String,
) {
    let mut active = Vec::new();
    for &p in holes {
        let nearby: Vec<_> = masks
            .iter()
            .filter(|(face, _, s)| *face == side && s.expanded(100000).touches(p, 300000))
            .map(|(_, _, s)| *s)
            .collect();
        if !nearby.is_empty() {
            let hit = nearby.iter().any(|s| s.touches(p, 300000));
            active.push((p, nearby, hit));
        }
    }
    for r in [50i64, 100] {
        let mut n = 0;
        let mut best = [None, None];
        for x in -r..=r {
            for y in -r..=r {
                if x * x + y * y > r * r {
                    continue;
                }
                n += 1;
                let (mut added, mut lost, mut total) = (0, 0, 0);
                for &((u, v), ref shapes, hit) in &active {
                    let now = shapes
                        .iter()
                        .any(|s| s.touches((u - x * 1000, v - y * 1000), 300000));
                    added += usize::from(!hit && now);
                    lost += usize::from(hit && !now);
                    total += usize::from(now);
                }
                assert_eq!(total + lost, added + if side == "F" { 166 } else { 0 });
                for (slot, value) in best.iter_mut().zip([added, total]) {
                    let score = (value, -(x * x + y * y), added, lost, total, x, y);
                    if slot.is_none_or(|prev| score > prev) {
                        *slot = Some(score);
                    }
                }
            }
        }
        for (label, res) in ["added", "total"].iter().zip(best) {
            let (_, _, added, lost, total, x, y) = res.unwrap();
            report.push_str(&format!(
                "{side}\t{r}\t{n}\t{label}\t{x}\t{y}\t{added}\t{lost}\t{total}\n"
            ));
        }
    }
}
fn gap(s: Shape, p: Point) -> f64 {
    (s.distance2(p) as f64).sqrt() / 2. - s.r as f64 - 150000.
}
#[test]
fn edge_contact() {
    let s = Shape {
        at: (0, 0),
        w: 800000,
        h: 400000,
        r: 50000,
    };
    assert!(s.touches((600000, 0), 400000));
    assert!(!s.touches((600001, 0), 400000));
    assert_eq!(gap(s, (600000, 0)), 50000.);
    assert!(s.touches((500000, 350000), 400000));
    assert!(!s.touches((500001, 350000), 400000));
    assert_eq!(
        s.expanded(50000).touches((500000, 350000), 300000),
        s.touches((500000, 350000), 400000)
    );
}
