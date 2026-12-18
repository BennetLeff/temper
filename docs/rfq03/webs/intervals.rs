// Single controller in its own frame. Intersect allowed center intervals with
// the image of the previous reachable set under a 25..60 mm pitch.
include!("legacy.rs");
type Span = (f64, f64);
fn union(mut spans: Vec<Span>) -> Vec<Span> {
    spans.sort_by(|a, b| a.0.total_cmp(&b.0));
    let mut out: Vec<Span> = Vec::new();
    for (a, b) in spans {
        if a > b {
            continue;
        }
        if let Some(last) = out.last_mut() {
            if last.1 >= a {
                last.1 = last.1.max(b);
                continue;
            }
        }
        out.push((a, b));
    }
    out
}
fn intersect(a: &[Span], b: &[Span]) -> Vec<Span> {
    union(
        a.iter()
            .flat_map(|&(l, r)| b.iter().map(move |&(x, y)| (l.max(x), r.min(y))))
            .collect(),
    )
}
fn possible_windows(
    b: &Board,
    obs: &[Obstacle],
    upper: bool,
    late: usize,
    web: f64,
    loss: f64,
) -> Vec<Span> {
    let mut ok = vec![(8., f64::from(b.width) - 8.)];
    let edge = b.segment(0., upper, web).y;
    for o in obs {
        if bit(b.job, o) & late != 0 {
            continue;
        }
        let f = &o.shape;
        let dy = ((f.y - edge).abs() - f.s.b).max(0.);
        let radius = f.s.r + floor(o.kind, false) + loss;
        if dy >= radius {
            continue;
        }
        let w = f.s.a + web / 2. + 1. + (radius * radius - dy * dy).sqrt();
        let mid = f.x - b.x;
        ok = intersect(
            &ok,
            &[(f64::NEG_INFINITY, mid - w), (mid + w, f64::INFINITY)],
        );
    }
    ok
}
fn minimum_count(width: f64, windows: &[Span]) -> Option<usize> {
    let mut reach = intersect(windows, &[(8., 30.)]);
    for count in 1..=(width / 25.) as usize + 1 {
        if reach.is_empty() {
            break;
        }
        if reach.iter().any(|&(_, r)| r >= width - 30.) {
            return Some(count);
        }
        let next: Vec<_> = reach.into_iter().map(|(x, y)| (x + 25., y + 60.)).collect();
        reach = intersect(&next, windows);
    }
    None
}
fn examine(b: &Board, obs: &[Obstacle], name: &str) {
    for w in [4., 4.5, 5., 6.] {
        // Independent half-mm lattice. Compare closed intervals to direct edge distances.
        let top = one_edge(b, obs, w, false, true);
        let bottom = one_edge(b, obs, w, false, false);
        for late in (0usize..512).filter(|m| m.count_ones() <= 2) {
            let a = possible_windows(b, obs, true, late, w, 0.20);
            let z = possible_windows(b, obs, false, late, w, 0.20);
            for (spans, grid) in [(&a, &top), (&z, &bottom)] {
                for p in grid {
                    let x = f64::from(p.x) / 2.;
                    let allowed = spans.iter().any(|&(l, r)| l - 1e-9 <= x && x <= r + 1e-9);
                    assert_eq!(
                        allowed,
                        p.score(late) >= 0.20 - 1e-9,
                        "{name} {w} {late} {x}"
                    );
                }
            }
            let count = |windows: &[Span]| {
                minimum_count(f64::from(b.width), windows)
                    .map_or("-".to_string(), |n| n.to_string())
            };
            let aligned = intersect(&a, &z);
            println!(
                "{name}\t{w:.1}\t{}\t{}\t{}\t{}",
                delayed(late),
                count(&a),
                count(&z),
                count(&aligned)
            );
        }
    }
}
fn witness(b: &Board, obs: &[Obstacle], name: &str, out: &mut String) {
    let late = 1 << HEADERS.iter().position(|r| *r == "J10").unwrap();
    // Independent center errors spend clearance at both ends of a pitch.
    // Loss of 0.20 mm stays in addition to the center error.
    let e = 0.075;
    let width = f64::from(b.width);
    let robust = |w, error: f64| {
        let allowed: Vec<_> = possible_windows(b, obs, true, late, w, 0.20)
            .into_iter()
            .map(|(l, r)| (l + error, r - error))
            .collect();
        let mut reach = intersect(&allowed, &[(8. + error, 30. - error)]);
        for _ in 0..=b.width / 25 {
            if reach.iter().any(|&(_, r)| r >= width - 30. + error) {
                return true;
            }
            let next: Vec<_> = reach
                .into_iter()
                .map(|(l, r)| (l + 25. + 2. * error, r + 60. - 2. * error))
                .collect();
            reach = intersect(&next, &allowed);
        }
        false
    };
    assert!(robust(4., e));
    assert!(!robust(4., 0.081));
    assert!(!robust(4.5, e));
    // Keep a 5 mm web where possible. Only the third upper location needs narrowing.
    for (upper, plan) in [
        (true, [(24., 5.), (56.5, 5.), (116.23, 4.), (176.08, 5.)]),
        (false, [(24., 5.), (75., 5.), (133., 5.), (186.5, 5.)]),
    ] {
        let mut prev = None;
        for (x, w) in plan {
            if let Some(p) = prev {
                assert!((25.0 + 2. * e..=60. - 2. * e + 1e-9).contains(&(x - p)));
            } else {
                assert!((8.0 + e..=30. - e).contains(&x));
            }
            prev = Some(x);
            let edge = if upper { "upper" } else { "lower" };
            let seg = b.segment(x, upper, w);
            // Swept envelope covers every X between the two extreme poses.
            let swept = b.segment(x, upper, w + 2. * e);
            for o in obs.iter().filter(|o| bit(b.job, o) & late == 0) {
                assert!(
                    swept.gap(&o.shape) >= floor(o.kind, false) + 0.20,
                    "insufficient reserve {name} {edge} {x} {}",
                    o.label
                );
            }
            let mut margin = f64::INFINITY;
            write!(out, "{name}\t{edge}\t{x:.2}\t{w:.1}").unwrap();
            for kind in [Part, Mask, Via, Bore, Opening] {
                let (d, label) = obs
                    .iter()
                    .filter(|o| o.kind == kind && bit(b.job, o) & late == 0)
                    .map(|o| (seg.gap(&o.shape), &o.label))
                    .min_by(|a, b| a.0.total_cmp(&b.0))
                    .unwrap();
                write!(out, "\t{d:.6}\t{label}").unwrap();
                margin = margin.min(d - floor(kind, false));
            }
            writeln!(out, "\t{margin:.6}").unwrap();
            assert!(margin >= 0.2, "{name} {edge} {x} {margin}");
        }
        assert!((8.0 + e..=30. - e).contains(&(width - prev.unwrap())));
    }
}
// Only eight centered rectangular parts flip. Exchange box axes on quarter turns.
// Leave the original Y allowance on the three previously expanded boxes and
// use the new Y direction for C45's allowance. J3 translates without rotating.
fn shifted(obs: &mut [Obstacle], name: &str) {
    let mut old = Map::new();
    let mut new = Map::new();
    for line in fs::read_to_string("poses.tsv").unwrap().lines() {
        let p: Vec<_> = line.split('\t').collect();
        let target = match p[0] {
            "R8" => &mut old,
            job if job == name => &mut new,
            "j7" | "combined" | "rear" => continue,
            _ => panic!(),
        };
        assert!(target
            .insert(
                p[1].to_string(),
                (n(p[2]) / 1e6, n(p[3]) / 1e6, n(p[4]), p[5] == "1")
            )
            .is_none());
    }
    assert!(old.keys().eq(new.keys()) && old.len() == 347);
    let mut changes = Set::new();
    for (id, pose) in old {
        if pose == new[&id] {
            continue;
        }
        let (x, y, a, back) = pose;
        let (u, v, c, reverse) = new[&id];
        assert!(!back);
        let item = obs
            .iter_mut()
            .find(|o| o.kind == Part && o.label == format!("{id} Top"))
            .unwrap();
        let f = &mut item.shape;
        if id == "J3" {
            let dy = if name != "j7" { 0.118 } else { 0.040 };
            assert!(!reverse && x == u && a == c && (v - y - dy).abs() < 1e-8);
            f.y += v - y;
        } else {
            assert!(reverse && [0., 90.].contains(&a) && [0., 180.].contains(&c));
            assert!((x - f.x).abs() < 1e-6 && (y - f.y).abs() < 1e-6);
            if a == 90. {
                let extra = if matches!(id.as_str(), "C45" | "D5") {
                    0.05
                } else {
                    0.
                };
                (f.s.a, f.s.b) = (f.s.b - extra, f.s.a + extra);
            }
            f.x = u;
            f.y = v;
            item.label = format!("{id} Bottom");
        }
        changes.insert(id);
    }
    assert_eq!(
        changes,
        ["J3", "C42", "C43", "C44", "C45", "D2", "D3", "D4", "D5"]
            .map(String::from)
            .into_iter()
            .collect()
    );
}

fn main() {
    original_plan();
    let b = &UNITS[0];
    let mut out=String::from("board\tedge\tx_from_left_mm\twidth_mm\tbody_mm\tbody\tmask_mm\tmask\tvia_mm\tvia\tbore_mm\tbore\topening_mm\topening\tbudget_mm\n");
    let obs = b.obstacles();
    println!("board\tweb_mm\tlate_headers\tmin_upper\tmin_lower\tmin_aligned");
    examine(b, &obs, "R8");
    witness(b, &obs, "R8", &mut out);
    fs::rename("r8/cam", "r8/archive").unwrap();
    for job in ["j7", "combined", "rear"] {
        fs::rename(job, "r8/cam").unwrap();
        let mut candidate = b.clone();
        candidate.holes = 1388;
        let mut trial = candidate.obstacles();
        shifted(&mut trial, job);
        examine(&candidate, &trial, job);
        witness(&candidate, &trial, job, &mut out);
        fs::rename("r8/cam", job).unwrap();
    }
    fs::write("sites.tsv", out).unwrap();
}
#[test]
fn endpoints() {
    assert_eq!(intersect(&[(8., 12.)], &[(12., 14.)]), [(12., 12.)]);
    assert_eq!(
        minimum_count(206., &[(8., 30.), (56., 56.), (116., 116.), (176., 176.)]),
        Some(4)
    );
    assert_eq!(
        minimum_count(
            206.,
            &[(8., 30.), (56., 56.), (116., 116.), (176.001, 176.001)]
        ),
        None
    );
}
