include!("datum.rs");
include!("native.rs");
const MAX_LOCAL: i64 = 50_000;
fn enlarge(base: &[Hole], extra: i64) -> Vec<Hole> {
    assert!((0..=MAX_LOCAL).contains(&extra));
    base.iter()
        .map(|h| {
            let mut grown = Hole::new(h.at, h.local.iter().map(|m| m.expanded(extra)).collect());
            grown.nominal = h.nominal;
            grown
        })
        .collect()
}
fn main() {
    let mut masks = vec![];
    let mut holes = BTreeSet::new();
    let mut marks = vec![];
    for line in fs::read_to_string("rim.art").unwrap().lines() {
        let row: Vec<_> = line.split('\t').collect();
        match row[..] {
            ["Mask", side @ ("F" | "B"), id, _, _, _, _, _] => {
                let m = shape(&row, 3);
                if id.starts_with("FID") {
                    assert_eq!(
                        (side, m.w, m.h, m.r),
                        ("F", 2_000_000, 2_000_000, 1_000_000)
                    );
                    marks.push((id.to_owned(), m.at));
                }
                masks.push((side == "F", m));
            }
            ["ViaDrill", "Plated", x, y, "300000"] => {
                assert!(holes.insert((x.parse::<i64>().unwrap(), y.parse::<i64>().unwrap())))
            }
            ["ComponentDrill", ..] | ["Paste", ..] => (),
            _ => panic!(),
        }
    }
    assert_eq!((marks.len(), masks.len(), holes.len()), (3, 1129, 1328));
    marks.sort();
    let native = fs::read_to_string("rim.nm").unwrap();
    for (id, p) in &marks {
        let line = native
            .lines()
            .find(|v| v.ends_with(&format!("\t{id}.")))
            .unwrap();
        let v: Vec<_> = line.split('\t').collect();
        let m = shape(&v, 2);
        assert_eq!((m.w, m.h, m.r), (1_000_000, 1_000_000, 500_000));
        assert!(near(*p, m.at), "off-center native fiducial");
        assert_eq!(m.at, *p, "off-center native fiducial");
    }
    let f: Vec<_> = marks.iter().map(|x| x.1).collect();
    assert_eq!(
        marks.iter().map(|(id, _)| id.as_str()).collect::<Vec<_>>(),
        ["FID1", "FID2", "FID3"]
    );
    // A rigid displacement at a hole differs from a mark residual by at
    // most the arc length over their separation. Bound the filter globally.
    assert!(holes.iter().all(|p| f.iter().chain([&PIVOT]).all(|q| {
        let d = ((p.0 - q.0) as f64).hypot((p.1 - q.1) as f64);
        d * 0.05_f64.to_radians() + 60_000. + ERR < 300_000.
    })));
    let board = fs::read_to_string("controller.kicad_pcb").unwrap();
    let (via, pads) = match_native(&native, &board, &holes);
    let mut exposure = String::from(
        "face\tbudget_nm\tx_nm\ty_nm\tnet\tlocked\tpad\tmiss_nm\thit_nm\tangle_udeg\tu_nm\tv_nm\tat_peak_total_nm\n",
    );
    println!("face\tbudget_nm\tgoal\tlower\tupper\ttotal\tadded\tlost\tlocked_added\tneed_local\tangle_udeg\tu_nm\tv_nm\tmax_residual_nm");
    // Fixed endpoint probes, including both sides of the transitions and
    // unresolved cells retained with conservative upper counts.
    let front = [
        0, 4_999, 5_000, 5_010, 10_000, 15_000, 16_000, 16_300, 16_400, 16_500, 17_000, 20_000,
        24_000, 25_000,
    ];
    let rear = [0, 25_000, 34_650, 34_660, 34_670, 36_270, 36_280, 50_000];
    for (face, points, probes) in [("F", &f[..], &front[..]), ("B", &[PIVOT][..], &rear[..])] {
        let mut base = vec![];
        for &at in &holes {
            let local: Vec<_> = masks
                .iter()
                .filter(|(front, m)| {
                    *front == (face == "F") && m.expanded(300_000 + MAX_LOCAL).touches(at, 300_000)
                })
                .map(|a| a.1)
                .collect();
            if !local.is_empty() {
                base.push(Hole::new(at, local))
            }
        }
        let nominal = base.iter().filter(|h| h.nominal).count();
        assert_eq!(nominal, if face == "F" { 166 } else { 0 });
        if face == "F" {
            tradeoff(&base, points)
        }
        let mut peaks = BTreeMap::new();
        let mut bounds = BTreeMap::new();
        let mut additions = BTreeSet::new();
        for &w in probes {
            let g = enlarge(&base, w);
            let s = Search::solve(&g, points, 50_000);
            if w == 0 {
                assert_eq!(s.peak, if face == "F" { [172, 6] } else { [0, 0] })
            }
            for (i, p) in s.witness.iter().copied().enumerate() {
                let (total, added) = count(&g, p);
                let lower = s.peak[i];
                assert_eq!(lower, [total, added][i]);
                let upper = lower.max(s.unresolved[i]);
                assert!(s.limits.valid(p) && p.a.abs() <= MAX);
                let cs = rotation(p.a);
                let residual = report(points, p).0.into_iter().fold(0., f64::max);
                assert!(residual <= 50_000. + ERR);
                let mut locked = 0;
                let mut need = 0;
                for (h, original) in g.iter().zip(&base) {
                    if h.touches(p, cs) {
                        if !original.touches(p, cs) {
                            assert!(!original.possible(Box3 { lo: p, hi: p }, cs));
                            need += 1;
                        }
                        if !h.nominal {
                            locked += usize::from(via[&h.at].1);
                            additions.insert(h.at);
                        }
                    }
                }
                let goal = ["total", "added"][i];
                if i == 0 {
                    bounds.insert(w, (lower, upper));
                    peaks.insert(w, p);
                }
                println!("{face}\t{w}\t{goal}\t{lower}\t{upper}\t{total}\t{added}\t{}\t{locked}\t{need}\t{}\t{}\t{}\t{residual:.3}", nominal+added-total,p.a,p.x,p.y);
            }
        }
        let transitions: &[(i64, i64, usize)] = if face == "F" {
            &[(4999, 5010, 173), (16300, 16400, 250), (24000, 25000, 350)]
        } else {
            &[(34650, 34670, 1), (36270, 36280, 2)]
        };
        for &(lo, hi, target) in transitions {
            assert!(bounds[&lo].1 < target && bounds[&hi].0 >= target)
        }
        // Solve independently for every pair involving a previously clear
        // via, including pairs missing from every peak witness.
        let w = *probes.last().unwrap();
        let mut reachable = BTreeSet::new();
        let mut local_only = BTreeMap::new();
        for h in enlarge(&base, w).into_iter().filter(|h| !h.nominal) {
            for &m in &h.local {
                let pair = Hole::new(h.at, vec![m]);
                let s = Search::solve(std::slice::from_ref(&pair), points, 50_000);
                assert!(s.unresolved[0] <= s.peak[0]);
                if s.peak[0] == 0 {
                    continue;
                }
                assert!(
                    reachable.insert(h.at),
                    "multiple reachable pads on same added via"
                );
                let p = s.witness[0];
                assert!(s.limits.valid(p) && pair.touches(p, rotation(p.a)));
                let (net, locked) = via[&h.at];
                let (pad, pad_net) = pads[&(face, m.at)];
                assert_eq!(net, pad_net, "via and pad net differ");
                let (miss, hit, p) = first_pair(h.at, m, points, w, p);
                if hit > 0 {
                    assert!(locked);
                    *local_only.entry(net).or_insert(0) += 1;
                }
                let budgets: Vec<_> = peaks
                    .iter()
                    .filter_map(|(&d, &q)| {
                        let at_probe = Hole::new(h.at, vec![m.expanded(d - w)]);
                        at_probe.touches(q, rotation(q.a)).then(|| d.to_string())
                    })
                    .collect();
                exposure += &format!(
                    "{face}\t{w}\t{}\t{}\t{net}\t{locked}\t{pad}\t{miss}\t{hit}\t{}\t{}\t{}\t{}\n",
                    h.at.0,
                    h.at.1,
                    p.a,
                    p.x,
                    p.y,
                    if budgets.is_empty() {
                        "-".into()
                    } else {
                        budgets.join(",")
                    }
                );
            }
        }
        assert!(additions.is_subset(&reachable));
        assert_eq!(
            local_only,
            if face == "F" {
                BTreeMap::from([("selv_gnd", 121), ("v3v3", 75)])
            } else {
                BTreeMap::from([("selv_gnd", 2)])
            }
        );
        let locked = reachable.iter().filter(|at| via[at].1).count();
        assert_eq!(
            (reachable.len(), locked),
            if face == "F" { (207, 198) } else { (2, 2) }
        );
    }
    fs::write("exposure.tsv", exposure).unwrap();
}

// Each added budget or mark radius enlarges the feasible set. At the
// lower endpoint prove the maximum, at the upper end give a counterexample.
fn tradeoff(base: &[Hole], marks: &[Point]) {
    let mut out=String::from("local_nm\tgoal\tlo_mark_nm\tlo_count\thi_mark_nm\thi_count\thi_angle_udeg\thi_u_nm\thi_v_nm\n");
    for (local, lo_total, hi_total, lo_added) in [
        (5000, 49_900, 50_100, 48_000),
        (10000, 45_700, 45_800, 44_100),
        (17000, 35_900, 36_000, 32_500),
        (25000, 16_400, 16_500, 16_400),
    ] {
        let g = enlarge(base, local);
        for (i, goal, lo, hi, target) in [
            (0, "total", lo_total, hi_total, 173),
            (1, "added", lo_added, lo_added + 100, 7),
        ] {
            let a = Search::solve(&g, marks, lo);
            let b = Search::solve(&g, marks, hi);
            assert!(a.peak[i] >= a.unresolved[i] && a.peak[i] < target);
            assert!(b.peak[i] >= b.unresolved[i] && b.peak[i] >= target);
            let p = b.witness[i];
            let (total, added) = count(&g, p);
            assert!(b.limits.valid(p) && p.a.abs() <= MAX);
            assert_eq!([total, added][i], b.peak[i]);
            out += &format!(
                "{local}\t{goal}\t{lo}\t{}\t{hi}\t{}\t{}\t{}\t{}\n",
                a.peak[i], b.peak[i], p.a, p.x, p.y
            );
        }
    }
    fs::write("tradeoff.tsv", out).unwrap();
}

#[test]
fn independent_wander_can_reach_opposite_edges() {
    let m = Shape {
        at: PIVOT,
        w: 1_000_000,
        h: 1_000_000,
        r: 500_000,
    };
    let pair = [-675_000, 675_000].map(|x| Hole::new((PIVOT.0 + x, PIVOT.1), vec![m]));
    let zero = Pose { x: 0, y: 0, a: 0 };
    assert_eq!(count(&enlarge(&pair, 24_999), zero), (0, 0));
    assert_eq!(count(&enlarge(&pair, 25_000), zero), (2, 2));
    let common = Search::solve(&pair, &[PIVOT], 25_000);
    assert_eq!(common.peak, [1, 1]);
    assert!(common.unresolved[0] <= 1);
}

#[test]
fn rounded_corner_preserves_core_and_diameter_increment() {
    let m = Shape {
        at: (0, 0),
        w: 950_000,
        h: 900_000,
        r: 225_000,
    };
    // Offset from corner core by (240,320) microns, radius 400.
    let p = (490_000, 545_000);
    assert_eq!(m.distance2(p), m.expanded(25_000).distance2(p));
    assert!(!m.expanded(24_999).touches(p, 300_000));
    assert!(m.expanded(25_000).touches(p, 300_000));
    assert!(m.expanded(10_000).touches(p, 330_000));
    assert!(!m.expanded(10_000).touches(p, 329_999));
}

// Bound the least local error that makes this individual mask pair
// reachable. Only the transition between a proved miss and a real hit
// can be ambiguous. Keep the wider interval if a probe is inconclusive.
fn first_pair(at: Point, m: Shape, points: &[Point], max: i64, known: Pose) -> (String, i64, Pose) {
    let trial = |d| Search::solve(&[Hole::new(at, vec![m.expanded(d - max)])], points, 50_000);
    let mut pose = known;
    let mut hi = max;
    let mut lo = 0;
    let zero = trial(0);
    if zero.peak[0] > 0 {
        return ("-".into(), 0, zero.witness[0]);
    }
    assert_eq!(zero.unresolved[0], 0);
    while hi - lo > 50 {
        let mid = lo + (hi - lo) / 2;
        let probe = trial(mid);
        if probe.peak[0] > 0 {
            hi = mid;
            pose = probe.witness[0]
        } else if probe.unresolved[0] == 0 {
            lo = mid
        } else {
            let a = trial(mid - 10);
            let b = trial(mid + 10);
            assert_eq!((a.peak[0], a.unresolved[0], b.peak[0]), (0, 0, 1));
            lo = mid - 10;
            hi = mid + 10;
            pose = b.witness[0];
            break;
        }
    }
    assert!(Hole::new(at, vec![m.expanded(hi - max)]).touches(pose, rotation(pose.a)));
    assert!(Limit::new(points, 50_000).valid(pose));
    (lo.to_string(), hi, pose)
}
