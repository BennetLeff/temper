// Units in nm. Use U403's native records and continuous rigid-motion solver.
include!("datum.rs");
include!("native.rs");
include!("threshold.rs");
mod polygon {
    include!("polygon.rs");
}
const R: i64 = 50_000;
const DRILL: i64 = 300_000;
const FRONT: [Point; 3] = [
    (25450000, 25450000),
    (34450000, 90450000),
    (211950000, 89950000),
];

// At the drill's Y interpolate the two mark residual vectors. If this
// inequality holds, moving horizontally away from the interpolation point
// cannot consume more than the slack in their convex combination.
fn horizontal(at: Point) -> bool {
    let ((x, y), (u, v)) = (FRONT[0], FRONT[2]);
    if !(y..=v).contains(&at.1) {
        return false;
    }
    let (dx, dy, t) = ((u - x) as i128, (v - y) as i128, (at.1 - y) as i128);
    let d = ((at.0 - x) as i128 * dy - t * dx).abs();
    t * (dy - t) * (dx * dx + dy * dy) >= R as i128 * d * dy
}

fn thermal(holes: &BTreeSet<Point>) {
    use polygon::*;
    let (base, _) = parse(&fs::read_to_string("baseline.gtp").unwrap(), false, true);
    let (regular, rings) = parse(&fs::read_to_string("F_Paste.gtp").unwrap(), true, true);
    assert_eq!(base, regular, "regular paste changed");
    let mut out=String::from("index\tminimum_before_local_nm\tminimum_after_25000_nm\tcenter_model_upper_before_local_nm\twall_hits_at_30000\n");
    let mut contacts = BTreeSet::new();
    let mut by_sign = BTreeMap::<i64, BTreeSet<Point>>::new();
    let mut first_center = i64::MAX;
    for (i, ring) in rings.iter().enumerate() {
        let [left, top, right, bottom] = extent(ring);
        let mut low = i64::MAX;
        let mut old = f64::INFINITY;
        let mut hits = 0;
        for &at in holes {
            let h = (at.0 as f64, at.1 as f64);
            assert!(h.0 < left || h.0 > right || h.1 < top || h.1 > bottom);
            if (h.0 - 206500000.).hypot(h.1 - 49410000.) < 4000000. {
                old = old.min(clearance(ring, h).1);
            }
            // The chord multiplier for any rigid rotation cannot exceed
            // 2R divided by the FID1-FID3 span, by the triangle inequality.
            let point = |p: Point| (p.0 as f64, p.1 as f64);
            let limit = R as f64
                * (1.
                    + 2. * len(diff(h, point(FRONT[2])))
                        / len(diff(point(FRONT[0]), point(FRONT[2]))));
            let distance = edges(ring)
                .map(|(a, b)| {
                    let ab = diff(b, a);
                    let t = (dot(diff(h, a), ab) / dot(ab, ab)).clamp(0., 1.);
                    len(diff(h, (a.0 + t * ab.0, a.1 + t * ab.1)))
                })
                .fold(f64::INFINITY, f64::min);
            let mut margin = (distance - limit).floor() as i64 - 1 - DRILL / 2;
            if horizontal(at) {
                let dx = (left - h.0).max(h.0 - right);
                let axial = dx as i64 - R - DRILL / 2;
                margin = margin.max(axial);
                if margin == 30_000 {
                    assert_eq!(axial, 30_000);
                    let side = if h.0 < left { -1 } else { 1 };
                    let x = if side == -1 { left } else { right };
                    // Actual vertical edge at this drill Y, attained by
                    // signed pure translation of R plus 30 um radial growth.
                    assert!(edges(ring)
                        .any(|(a, b)| a.0 == x && b.0 == x && (a.1 - h.1) * (b.1 - h.1) <= 0.));
                    assert_eq!(x as i64 + side * (R + 30_000 + DRILL / 2), at.0);
                    contacts.insert(at);
                    assert!(by_sign.entry(side).or_default().insert(at));
                    hits += 1;
                }
            }
            assert!(margin >= 30_000);
            low = low.min(margin);
        }
        assert_eq!(low, 30_000);
        let upper = old.ceil() as i64 + 1;
        first_center = first_center.min(upper);
        out += &format!("{i}\t{low}\t{}\t{upper}\t{hits}\n", low - 25_000);
    }
    assert_eq!(
        (contacts.len(), by_sign[&1].len(), by_sign[&-1].len()),
        (6, 6, 6)
    );
    assert!(first_center < 25000);
    fs::write("thermal.tsv", out).unwrap();
}

#[derive(Debug)]
struct Hit {
    nominal: bool,
    peak: bool,
}
fn main() {
    let raw = fs::read_to_string("rim.art").unwrap();
    let base = fs::read_to_string("baseline.art").unwrap();
    let mut holes = BTreeSet::new();
    let mut layers = BTreeMap::<(&str, &str), Vec<Shape>>::new();
    let mut skipped = 0;
    let mut front_marks = vec![];
    for line in raw
        .lines()
        .chain(base.lines().filter(|l| l.starts_with("Paste\t")))
    {
        let row: Vec<_> = line.split('\t').collect();
        match row[..] {
            ["ViaDrill", "Plated", x, y, "300000"] => {
                assert!(holes.insert((x.parse().unwrap(), y.parse().unwrap())))
            }
            [layer @ ("Mask" | "Paste"), face @ ("F" | "B"), id, _, _, _, _, _] => {
                let m = shape(&row, 3);
                if id.starts_with("FID") {
                    assert_eq!((face, layer), ("F", "Mask"));
                    front_marks.push(m.at);
                }
                if layer == "Paste" && id == "U4" && m.w == 900000 && m.h == 900000 {
                    skipped += 1;
                } else {
                    layers.entry((face, layer)).or_default().push(m);
                }
            }
            ["ComponentDrill", ..] => (),
            _ => panic!("unrecognized record"),
        }
    }
    front_marks.sort();
    assert_eq!(front_marks, FRONT);
    assert_eq!((holes.len(), skipped, layers.len()), (1335, 9, 4));
    let native = fs::read_to_string("rim.nm").unwrap();
    let (via, pads) = match_native(
        &native,
        &fs::read_to_string("controller.kicad_pcb").unwrap(),
        &holes,
    );
    thermal(&holes);
    let mut paired=String::from("face\tlayer\tx_nm\ty_nm\tnet\tnominal_pad\tsecond_pad\tmiss_nm\thit_nm\tangle_udeg\tu_nm\tv_nm\n");
    let mut table=String::from("face\tlayer\tlocal_nm\tnominal\tunion\tpeak\tadded_at_peak\tlost_at_peak\tangle_udeg\tu_nm\tv_nm\n");
    let mut inspection=String::from("face\tx_nm\ty_nm\tnet\tlocked\tpad\tmask_nominal\tmask_at_peak\tpaste_reachable\tpaste_nominal\tpaste_at_peak\n");
    for (face, marks, extra) in [("F", &FRONT[..], 25000), ("B", &[PIVOT][..], 50000)] {
        let mut inventory = BTreeMap::new();
        for layer in ["Mask", "Paste"] {
            let artwork = &layers[&(face, layer)];
            assert_eq!(
                artwork.len(),
                match (face, layer) {
                    ("F", "Mask") => 1053,
                    ("F", "Paste") => 979,
                    ("B", "Mask") => 76,
                    _ => 16,
                }
            );
            let mut group = Vec::new();
            for &at in &holes {
                assert!(marks
                    .iter()
                    .all(|q| ((at.0 - q.0) as f64).hypot((at.1 - q.1) as f64)
                        * 0.05_f64.to_radians()
                        + R as f64
                        + ERR
                        < 300000.));
                let mut active = vec![];
                for &m in artwork {
                    if !m.expanded(300_000 + extra).touches(at, DRILL) {
                        continue;
                    }
                    let single = Hole::new(at, vec![m.expanded(extra)]);
                    let s = Search::solve(&[single], marks, R);
                    assert!(s.unresolved[0] <= s.peak[0]);
                    if s.peak[0] > 0 {
                        active.push(m);
                    }
                }
                if !active.is_empty() {
                    let mut hole =
                        Hole::new(at, active.iter().map(|m| m.expanded(extra)).collect());
                    hole.nominal = active.iter().any(|m| m.touches(at, DRILL));
                    group.push(hole);
                }
            }
            let mut individual = BTreeMap::new();
            let trial = Search::solve(&group, marks, R);
            let pose = trial.witness[0];
            assert!(
                trial.limits.valid(pose)
                    && report(marks, pose).0.iter().all(|r| *r <= R as f64 + ERR)
            );
            let (peak, added) = count(&group, pose);
            assert_eq!(trial.peak[0], peak);
            assert!(trial.unresolved[0] <= peak);
            let nominal = group.iter().filter(|h| h.nominal).count();
            for h in &group {
                if h.local.len() > 1 {
                    assert_eq!(h.local.len(), 2);
                    let mut targets = h.local.clone();
                    targets.sort_by_key(|m| !m.expanded(-extra).touches(h.at, DRILL));
                    let (a, b) = (targets[0], targets[1]);
                    assert!(
                        a.expanded(-extra).touches(h.at, DRILL)
                            && !b.expanded(-extra).touches(h.at, DRILL)
                    );
                    let s = Search::solve(&[Hole::new(h.at, vec![b])], marks, R);
                    let (miss, hit, w) = first_pair(h.at, b, marks, extra, s.witness[0]);
                    assert!(
                        Hole::new(h.at, vec![a.expanded(hit - extra)]).touches(w, rotation(w.a))
                    );
                    let (first, net) = pads[&(face, a.at)];
                    let second = pads[&(face, b.at)].0;
                    paired+=&format!("{face}\t{layer}\t{}\t{}\t{net}\t{first}\t{second}\t{miss}\t{hit}\t{}\t{}\t{}\n",h.at.0,h.at.1,w.a,w.x,w.y);
                }
                for &m in &h.local {
                    let (pad, net) = pads[&(face, m.at)];
                    assert_eq!(net, via[&h.at].0, "unexpected net");
                    let pair = Hole::new(h.at, vec![m]);
                    assert!(individual
                        .insert(
                            (h.at, pad),
                            Hit {
                                nominal: m.expanded(-extra).touches(h.at, DRILL),
                                peak: pair.touches(pose, rotation(pose.a)),
                            }
                        )
                        .is_none());
                }
            }
            table += &format!(
                "{face}\t{layer}\t{extra}\t{nominal}\t{}\t{peak}\t{added}\t{}\t{}\t{}\t{}\n",
                group.len(),
                nominal + added - peak,
                pose.a,
                pose.x,
                pose.y
            );
            inventory.insert(layer, individual);
        }
        let masks = &inventory["Mask"];
        let paste = &inventory["Paste"];
        assert!(paste.keys().all(|k| masks.contains_key(k)));
        for (&((x, y), pad), m) in masks {
            let p = paste.get(&((x, y), pad));
            let (net, locked) = via[&(x, y)];
            inspection += &format!(
                "{face}\t{x}\t{y}\t{net}\t{locked}\t{}\t{}\t{}\t{}\t{}\t{}\n",
                pad,
                m.nominal,
                m.peak,
                p.is_some(),
                p.is_some_and(|q| q.nominal),
                p.is_some_and(|q| q.peak)
            );
        }
    }
    assert_eq!(paired.lines().count(), 5);
    fs::write("paired.tsv", paired).unwrap();
    fs::write("inspection.tsv", inspection).unwrap();
    print!("{table}");
}

#[test]
fn interpolation_guard_requires_both_vertical_slack_and_limited_horizontal_offset() {
    assert!(horizontal((207200000, 49410000)));
    assert!(!horizontal((207200000, FRONT[0].1)));
    assert!(!horizontal((207200000, FRONT[2].1 - 1)));
    assert!(!horizontal((FRONT[2].0, FRONT[2].1 + 1)));
}
