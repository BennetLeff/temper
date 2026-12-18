// For a planar rigid motion the displacement field in complex coordinates
// is affine: d(z) = (exp(i theta) - 1) z + t. Interpolate at p and q and
// take the triangle inequality. The inverse moves each fixed via just as far.
fn distance_nm(a: XY, b: XY) -> f64 {
    ((a.0 - b.0) as f64).hypot((a.1 - b.1) as f64)
}
fn factor(p: XY, q: XY, v: XY) -> f64 {
    assert_ne!(p, q);
    ((distance_nm(v, p) + distance_nm(v, q)) / distance_nm(p, q)).max(1.)
}
fn residual(holes: &Vias, openings: &[Opening]) {
    rightward(holes, openings);
    let mut out = File::create_new("limits.tsv").unwrap();
    writeln!(out,"layer\treserve_nm\tp\tq\tspan_mm\tpoint_limit_nm\tlimiting_opening\tvia_x_nm\tvia_y_nm\tfactor\tgap_nm").unwrap();
    for layer in ["Paste", "Mask"] {
        let rear: Vec<_> = openings
            .iter()
            .filter(|a| a.side == "B" && a.layer == layer)
            .collect();
        // Only choose individually named centers. All openings, even
        // anonymous through holes, constrain the available displacement.
        let mut refs: Vec<_> = rear
            .iter()
            .filter(|a| a.id.contains('.'))
            .copied()
            .collect();
        refs.sort_by_key(|a| a.id);
        assert_eq!(refs.len(), if layer == "Paste" { 16 } else { 18 });
        assert!(refs.windows(2).all(|ab| ab[0].id != ab[1].id));
        let near: Vec<_> = holes
            .keys()
            .map(|&v| {
                let a = rear
                    .iter()
                    .min_by(|a, b| a.gap(v).total_cmp(&b.gap(v)))
                    .unwrap();
                (v, a.id, a.gap(v))
            })
            .collect();
        assert!(near.len() == 1328 && near.iter().all(|x| x.2 > 0.));
        for reserve in [0, 25_000, 50_000] {
            let mut best = 0;
            let mut record = None;
            for (i, p) in refs.iter().enumerate() {
                for q in &refs[i + 1..] {
                    let mut cap = i64::MAX;
                    let mut worst = None;
                    for &(v, id, g) in &near {
                        let scale = factor(p.at, q.at, v);
                        let budget = ((g - reserve as f64 - 1.) / scale).floor() as i64;
                        if budget < cap {
                            cap = budget;
                            worst = Some((id, v, scale, g));
                        }
                    }
                    // Stable tie breaker is ascending pair of reference names.
                    if cap > best {
                        best = cap;
                        record = Some((p, q, worst.unwrap()));
                    }
                }
            }
            let (p, q, (id, v, f, g)) = record.unwrap();
            for &(u, _, gap) in &near {
                assert!((best as f64) * factor(p.at, q.at, u) + (reserve as f64) < gap);
            }
            writeln!(
                out,
                "{layer}\t{reserve}\t{}\t{}\t{:.6}\t{best}\t{id}\t{}\t{}\t{f:.9}\t{:.1}",
                p.id,
                q.id,
                distance_nm(p.at, q.at) / 1e6,
                v.0,
                v.1,
                g
            )
            .unwrap();
        }
    }
}

#[test]
fn rigid_bound_includes_extrapolation() {
    let p = (0, 0);
    let q = (3000, 4000);
    assert_eq!(factor(p, q, (1500, 2000)), 1.);
    assert_eq!(factor(p, q, (6000, 8000)), 3.);
    for v in [(10000, -4000), (-1300, 2100), p, q] {
        for angle in [-0.108, 0., 0.075, 37., 180.] {
            let movement = |u: XY| {
                let (x, y) = inverse(u.0 as f64, u.1 as f64, angle);
                (x + 60. - u.0 as f64).hypot(y - 80. - u.1 as f64)
            };
            assert!(movement(v) <= factor(p, q, v) * movement(p).max(movement(q)) + 1e-8);
        }
    }
}
#[test]
#[should_panic]
fn same_center_cannot_bound_rotation() {
    factor((10, 30), (10, 30), (1, 100));
}

// Same C42 footprint as U184. Put its ground opening at the five positive-X
// alternatives checked against J3 in U194. Only this specific via is tested.
fn rightward(holes: &Vias, openings: &[Opening]) {
    let mut a = *openings
        .iter()
        .find(|a| a.layer == "Paste" && a.side == "B" && a.id == "C42.2")
        .unwrap();
    let via = (203_000_000, 21_000_000);
    assert_eq!((a.at, holes[&via]), ((202_400_000, 21_655_000), "selv_gnd"));
    let prior = fs::read_to_string("previous.tsv").unwrap();
    let row = prior
        .lines()
        .map(|l| l.split('\t').collect::<Vec<_>>())
        .find(|p| p[1] == "B" && p[2] == "Paste" && p[3] == "C42.2")
        .unwrap();
    let original = (
        row[4].parse::<i64>().unwrap(),
        row[5].parse::<i64>().unwrap(),
    );
    assert_eq!(original, (203_550_000, 21_610_000));
    a.at = original;
    assert!((a.gap(via) - 110000.).abs() < 0.01);
    let mut f = File::create_new("rightward.tsv").unwrap();
    writeln!(f, "dx_um\tC42_2_gap_nm\ttouch_at_150um").unwrap();
    for dx in [54, 55, 58, 59, 60] {
        a.at.0 = original.0 + dx * 1000;
        let contact = a.touches(via, 150000);
        assert_eq!(contact, dx <= 55);
        writeln!(f, "{dx}\t{:.1}\t{contact}", a.gap(via)).unwrap();
    }
}
