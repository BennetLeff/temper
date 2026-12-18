include!("datum.rs");
include!("native.rs");

fn nm(s: &str) -> i64 {
    let n = s.parse::<f64>().unwrap() * 1e6;
    assert!((n - n.round()).abs() < 1e-5);
    n.round() as i64
}
fn via_blocks(src: &str) -> BTreeMap<Point, &str> {
    let mut blocks = BTreeMap::new();
    for block in src.split("\n\t(via\n").skip(1) {
        let body = block.split_once("\n\t)").unwrap().0;
        let (x, y) = body
            .lines()
            .next()
            .unwrap()
            .trim()
            .strip_prefix("(at ")
            .unwrap()
            .strip_suffix(')')
            .unwrap()
            .split_once(' ')
            .unwrap();
        assert!(blocks.insert((nm(x), nm(y)), body).is_none());
    }
    blocks
}
fn pads(src: &str) -> BTreeSet<&str> {
    src.split("\n\t\t(pad ")
        .skip(1)
        .map(|v| v.split_once("\n\t\t)").unwrap().0)
        .filter(|b| !b.contains("(layers \"F.Paste\")"))
        .collect()
}
fn drills(art: &str) -> BTreeSet<Point> {
    let mut result = BTreeSet::new();
    for line in art.lines().filter(|v| v.starts_with("ViaDrill")) {
        let fields: Vec<_> = line.split('\t').collect();
        let ["ViaDrill", "Plated", x, y, "300000"] = fields[..] else {
            panic!("wrong via tool")
        };
        assert!(
            result.insert((x.parse().unwrap(), y.parse().unwrap())),
            "duplicate drill"
        );
    }
    result
}
fn inventory(a: &str, b: &str, sites: &BTreeSet<Point>) -> BTreeMap<(String, Point), String> {
    let first = fs::read_to_string("before/controller.kicad_pcb").unwrap();
    let last = fs::read_to_string("after/controller.kicad_pcb").unwrap();
    let mut remaining = via_blocks(&last);
    let old = via_blocks(&first);
    assert_eq!((old.len(), remaining.len()), (1328, 1335));
    let mut native = fs::read_to_string("before.nm").unwrap();
    for &(x, y) in sites {
        let body = remaining.remove(&(x, y)).expect("missing native addition");
        for field in [
            "(size 0.6)",
            "(drill 0.3)",
            "(layers \"F.Cu\" \"B.Cu\")",
            "(net \"selv_gnd\")",
        ] {
            assert!(
                body.lines().any(|s| s.trim() == field),
                "wrong stitch identity"
            );
        }
        native += &format!("hole\tselv_gnd\t{x}\t{y}\n");
    }
    assert_eq!(remaining, old);
    let contacts = pads(&first);
    assert!(contacts.len() >= 1009);
    assert_eq!(contacts, pads(&last));
    let holes = drills(a);
    let mut all = holes.clone();
    for &p in sites {
        assert!(all.insert(p));
    }
    assert_eq!(drills(b), all, "wrong Excellon additions");
    let common = |s: &str| {
        s.lines()
            .filter(|l| !l.starts_with("ViaDrill"))
            .collect::<Vec<_>>()
            .join("\n")
    };
    assert_eq!(common(a), common(b), "mask or component change");
    let src = fs::read_to_string("before.nm").unwrap();
    let (_, ids) = match_native(&src, &first, &holes);
    fs::write("rim.nm", native).unwrap();
    ids.into_iter()
        .map(|((side, p), (id, _))| ((side.to_owned(), p), id.to_owned()))
        .collect()
}

// Query the full rigid registration region at each budget. A hit must have
// a witness, while a miss must eliminate all remaining search cells.
fn bracket(at: Point, masks: &[Shape], marks: &[Point]) -> (i64, i64, Pose, Point) {
    let upper = masks
        .iter()
        .map(|m| ((m.distance2(at) as f64).sqrt() * 0.5).ceil() as i64 - m.r - 150000)
        .min()
        .unwrap()
        + 1;
    let local: Vec<_> = masks
        .iter()
        .copied()
        .filter(|m| m.expanded(upper + 300000).touches(at, 300000))
        .collect();
    assert!(marks
        .iter()
        .all(
            |p| ((p.0 - at.0) as f64).hypot((p.1 - at.1) as f64) * 0.05_f64.to_radians() + 50001.
                < 300000.
        ));
    let run = |w| {
        let g = Hole::new(at, local.iter().map(|m| m.expanded(w)).collect());
        Search::solve(&[g], marks, 50000)
    };
    let (mut lo, mut hi) = (0, upper);
    while hi - lo > 100 {
        let mid = (hi + lo) / 2;
        let s = run(mid);
        if s.peak[0] > 0 {
            hi = mid;
        } else if s.unresolved[0] == 0 {
            lo = mid;
        } else {
            lo = mid - 20;
            hi = mid + 20;
            break;
        }
    }
    let miss = run(lo);
    let hit = run(hi);
    assert_eq!((miss.peak[0], miss.unresolved[0], hit.peak[0]), (0, 0, 1));
    let pose = hit.witness[0];
    assert!(report(marks, pose).0.iter().all(|&r| r <= 50000. + ERR));
    let reached = local
        .iter()
        .find(|m| count(&[Hole::new(at, vec![m.expanded(hi)])], pose).0 == 1)
        .unwrap();
    (lo, hi, pose, reached.at)
}
// Check the exact threshold for U4.33. At any common y within the marks,
// rigid X displacement is nonincreasing with x (slope cos(theta)-1).
// Thus a point to the right of the mark segment moves right by at most
// the larger of the two mark residuals. Exclude all other openings at
// this site with the full registration-region solver.
fn tangent(masks: &[Shape], marks: &[Point]) {
    let at = (218200000, 50700000);
    let m = Shape {
        at: (216750000, 50580000),
        w: 1500000,
        h: 900000,
        r: 0,
    };
    assert_eq!(masks.iter().filter(|&&s| s == m).count(), 1);
    for mark in [(25450000, 25450000), (211950000, 89950000)] {
        assert!(marks.contains(&mark) && mark.0 < m.at.0 - m.w / 2);
    }
    assert!(25450000 < m.at.1 - m.h / 2 && m.at.1 + m.h / 2 < 89950000);
    assert_eq!(at.0 - (m.at.0 + m.w / 2 + 50000 + 150000), 500000);
    let translation = Pose {
        x: 50000,
        y: 0,
        a: 0,
    };
    assert!(Limit::new(marks, 50000).valid(translation));
    assert!(Hole::new(at, vec![m.expanded(500000)]).touches(translation, rotation(0)));
    let others: Vec<_> = masks
        .iter()
        .filter(|&&s| s != m)
        .map(|s| s.expanded(500000))
        .collect();
    let probe = Search::solve(&[Hole::new(at, others)], marks, 50000);
    assert_eq!((probe.peak[0], probe.unresolved[0]), (0, 0));
}
fn main() {
    let before = fs::read_to_string("before.art").unwrap();
    let after = fs::read_to_string("after.art").unwrap();
    let sites: BTreeSet<_> = include_str!("sites.tsv")
        .lines()
        .map(|l| {
            let v: Vec<_> = l.split('\t').collect();
            (nm(v[3]), nm(v[4]))
        })
        .collect();
    assert_eq!(sites.len(), 7);
    let ids = inventory(&before, &after, &sites);
    let mut marks = vec![];
    let mut front = vec![];
    let mut back = vec![];
    for line in after.lines().filter(|l| l.starts_with("Mask\t")) {
        let fields: Vec<_> = line.split('\t').collect();
        let m = shape(&fields, 3);
        if fields[2].starts_with("FID") {
            marks.push(m.at)
        }
        match fields[1] {
            "F" => front.push(m),
            "B" => back.push(m),
            _ => panic!(),
        }
    }
    assert_eq!((front.len(), back.len(), marks.len()), (1053, 76, 3));
    tangent(&front, &marks);
    println!("face\tx_nm\ty_nm\tclear_local_nm\thit_local_nm\tref_at_hit\tmask_x_nm\tmask_y_nm\tangle_udeg\tu_nm\tv_nm");
    for (face, mask, points) in [("F", front, marks), ("B", back, vec![PIVOT])] {
        for &(x, y) in &sites {
            let (lo, hi, p, pad) = bracket((x, y), &mask, &points);
            assert!(hi - lo <= 100);
            if face == "F" && x == 218200000 {
                assert!(lo < 500000 && hi >= 500000)
            } else {
                assert!(lo > 500000)
            }
            let ref_id = after
                .lines()
                .filter(|l| l.starts_with("Mask\t"))
                .map(|l| l.split('\t').collect::<Vec<_>>())
                .find(|r| r[1] == face && shape(r, 3).at == pad)
                .unwrap()[2];
            let id = ids
                .get(&(face.to_owned(), pad))
                .map(String::as_str)
                .unwrap_or(ref_id);
            println!(
                "{face}\t{x}\t{y}\t{lo}\t{hi}\t{id}\t{}\t{}\t{}\t{}\t{}",
                pad.0, pad.1, p.a, p.x, p.y
            );
        }
    }
}
