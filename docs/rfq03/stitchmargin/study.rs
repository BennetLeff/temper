#[derive(Debug)]
struct Leg<'a> {
    key: String,
    layer: &'a str,
    signal: P,
    via: P,
    path: Vec<P>,
}
fn legs<'a>(paths: &'a str, vertices: &str) -> Vec<Leg<'a>> {
    assert_eq!(paths.lines().count(), 81);
    assert_eq!(vertices.lines().count(), 81);
    let mut out = Vec::new();
    for (l, v) in paths.lines().zip(vertices.lines()).skip(1) {
        let f: Vec<_> = l.split('\t').collect();
        let g: Vec<_> = v.split('\t').collect();
        assert_eq!(f[..4], g[..4]);
        assert_eq!(f[6], g[4]);
        if f[6] == "radial" {
            continue;
        }
        let path: Vec<_> = g[5]
            .split_whitespace()
            .map(|s| {
                let (x, y) = s.split_once(',').unwrap();
                P(num(x) / 1e6, num(y) / 1e6)
            })
            .collect();
        let signal = P(num(f[1]), num(f[2]));
        let via = P(num(f[4]), num(f[5]));
        assert_eq!(path[0], P(num(f[7]), num(f[8])));
        assert!((path[0].d(signal) - 0.65).abs() < TOL);
        assert!((path.last().unwrap().d(via) - 0.25).abs() < TOL);
        out.push(Leg {
            key: f[..3].join("\t"),
            layer: f[3],
            signal,
            via,
            path,
        });
    }
    assert_eq!(out.len(), 40);
    out
}

// Conservative radial clearance in integer nm. One nm reserved before flooring.
#[derive(Clone, Copy, Debug)]
struct Clear {
    fill: i64,
    drill: i64,
}
fn clear(plane: &Plane, path: &[P]) -> Clear {
    assert!(!path.is_empty());
    let (mut fill, mut drill) = (f64::INFINITY, f64::INFINITY);
    for (&a, &b) in path.iter().zip(path.iter().skip(1).chain(path.last())) {
        for &(p, q) in &plane.edges {
            fill = fill.min(gap(a, b, p, q));
        }
        for &(p, r) in &plane.holes {
            drill = drill.min(p.dist(a, b) - r);
        }
    }
    let nm = |r: f64| ((r - TOL) * 1e6).floor() as i64;
    Clear {
        fill: nm(fill),
        drill: nm(drill),
    }
}
pub(crate) fn run() {
    let args: Vec<_> = env::args().collect();
    let holes = drills("after.drl", 1335);
    let planes = ["In1", "In4"].map(|l| {
        parse(
            &fs::read_to_string(format!("after.{l}")).unwrap(),
            holes.clone(),
        )
    });
    let rows = fs::read_to_string(format!("{}/after-paths.tsv", args[1])).unwrap();
    let vertices = fs::read_to_string(format!("{}/after-vertices.tsv", args[1])).unwrap();
    let legs = legs(&rows, &vertices);
    let mut out=String::from("net\tx_mm\ty_mm\tplane\tfill_margin_nm\tdrill_margin_nm\tanchor_fill_margin_nm\tanchor_drill_margin_nm\tend_fill_margin_nm\tend_drill_margin_nm\n");
    for (i, l) in legs.iter().enumerate() {
        let plane = &planes[i / 20];
        let c = clear(plane, &l.path);
        let a = clear(plane, &l.path[..1]);
        let b = clear(plane, &l.path[l.path.len() - 1..]);
        assert!(plane.inside(l.path[0]) && c.fill >= 75000 && c.drill >= 75000);
        out.push_str(&format!(
            "{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\n",
            l.key,
            l.layer,
            c.fill - 75000,
            c.drill - 75000,
            a.fill - 75000,
            a.drill - 75000,
            b.fill - 75000,
            b.drill - 75000
        ));
    }
    fs::write("margins.tsv", out).unwrap();
    examine(
        &planes,
        &legs,
        &fs::read_to_string(format!("{}/balanced/geometry.tsv", args[2])).unwrap(),
    );
}

#[derive(Clone, Copy)]
struct Trial {
    width: i64, // all dimensions in micrometres
    shrink: i64,
    wander: i64,
    target: i64,
}
impl Trial {
    fn passes(self, c: Clear) -> bool {
        c.fill >= 500 * self.width + 1000 * self.shrink
            && c.drill >= 500 * self.width + 1000 * self.wander
    }
    fn radial(self) -> f64 {
        (self.width as f64 * 0.5 + self.shrink as f64) / 1000.
    }
    fn crop(self, plane: &Plane, a: P, b: P) -> Plane {
        // Reuse the solver's single clearance by compensating the drill disks.
        let mut plane = plane.local(a, b, PAD + 0.5);
        for (_, d) in &mut plane.holes {
            *d += (self.wander - self.shrink) as f64 / 1000.;
            assert!(*d > 0.);
        }
        plane
    }
}
fn quantize(p: P) -> P {
    P((p.0 * 1e6).round() / 1e6, (p.1 * 1e6).round() / 1e6)
}
struct Route {
    status: &'static str,
    path: Vec<P>,
}
impl Route {
    fn len(&self) -> f64 {
        self.path.windows(2).map(|w| w[0].d(w[1])).sum()
    }
    fn valid(&self) -> bool {
        !self.path.is_empty()
    }
    fn points(&self) -> String {
        if !self.valid() {
            return String::from("-");
        }
        self.path
            .iter()
            .map(|p| format!("{:.0},{:.0}", p.0 * 1e6, p.1 * 1e6))
            .collect::<Vec<_>>()
            .join(" ")
    }
}
fn solve(plane: &Plane, l: &Leg, via: P, t: Trial, turn: i32) -> Route {
    let a = l.path[0];
    let b = if via == l.via && t.target == 250 && turn == 0 {
        *l.path.last().unwrap()
    } else {
        // Sweep the endpoint direction in board XY. No local pad transforms.
        let (s, c) = (turn as f64).to_radians().sin_cos();
        let (x, y) = (a.0 - via.0, a.1 - via.1);
        let p = P(via.0 + x * c - y * s, via.1 + x * s + y * c);
        quantize(via.towards(p, t.target as f64 / 1000.))
    };
    let radius = t.radial();
    let crop = t.crop(plane, a, b);
    let no = |status| Route {
        status,
        path: vec![],
    };
    if crop.radius(a, a) < radius + TOL {
        return no("anchor");
    }
    if !plane.inside(b) || crop.radius(b, b) < radius + TOL {
        return no("target");
    }
    let (status, path) = if crop.radius(a, b) > radius + TOL {
        ("direct", vec![a, b])
    } else if let Some(path) = detour(&crop, a, b, radius + TOL) {
        ("detour", path.into_iter().map(quantize).collect())
    } else {
        return no("unresolved");
    };
    // Validate final integer-nm vertices using the original uncropped plane,
    // original drill radii and independent thresholds on the two hazards.
    assert!(plane.inside(a) && t.passes(clear(plane, &path)));
    Route { status, path }
}
fn examine(planes: &[Plane; 2], legs: &[Leg], geo: &str) {
    let ground: Vec<_> = geo
        .lines()
        .filter_map(|line| {
            let f: Vec<_> = line.split_whitespace().collect();
            (f[0] == "selv_gnd" && f[1] == "via").then(|| {
                assert_eq!(&f[6..8], ["600000", "300000"]);
                P(num(f[2]) / 1e6, num(f[3]) / 1e6)
            })
        })
        .collect();
    assert_eq!(ground.len(), 420);
    for &p in &ground {
        for plane in planes {
            assert!(plane.inside(p));
            assert_eq!(
                plane
                    .holes
                    .iter()
                    .filter(|&&(q, d)| d == 0.15 && p.d(q) < 0.00071)
                    .count(),
                1
            );
        }
    }
    let mut out=String::from("width_um\tfill_loss_um\tdrill_offset_um\ttarget_um\tnet\tx_mm\ty_mm\tnearest\tground_x_mm\tground_y_mm\tIn1\tIn4\tsum_mm\tIn1_nm\tIn4_nm\n");
    let mut table=String::from("width_um\tfill_loss_um\tdrill_offset_um\ttarget_um\tfixed\tdirect\tdetour\tanchor\ttarget\tunresolved\tnearest_pairs\tany_pairs\tshorter_pairs\tangled_nearest_pairs\n");
    let mut angle=String::from("width_um\tfill_loss_um\tdrill_offset_um\ttarget_um\tnet\tx_mm\ty_mm\tplane\tturn_deg\tpath_nm\n");
    for (width, shrink, wander, target) in [
        (150, 24, 24, 250),
        (150, 50, 24, 250),
        (150, 75, 24, 250),
        (150, 25, 25, 250),
        (150, 50, 49, 275),
        (200, 50, 24, 275),
        (201, 50, 24, 275),
        (202, 50, 24, 275),
    ] {
        let t = Trial {
            width,
            shrink,
            wander,
            target,
        };
        let mut counts = [0usize; 6];
        let (mut nearest_pairs, mut any_pairs, mut shorter_pairs) = (0, 0, 0);
        let mut angled_pairs = 0;
        for i in 0..20 {
            let pair = [&legs[i], &legs[i + 20]];
            let l = pair[0];
            assert_eq!(l.key, pair[1].key);
            assert_eq!(l.via, pair[1].via);
            assert_eq!([l.layer, pair[1].layer], ["In1", "In4"]);
            assert!(ground.contains(&l.via) && l.signal.d(l.via) <= 6.);
            let mut nearest = None;
            let mut best = f64::INFINITY;
            for &via in &ground {
                if via.d(l.signal) > 6. {
                    continue;
                }
                let nearest_via = via == l.via;
                let paths = [0, 1].map(|k| solve(&planes[k], pair[k], via, t, 0));
                if nearest_via {
                    let mut complete = true;
                    for k in [0, 1] {
                        if !paths[k].valid() && target == 275 {
                            let mut recovered = false;
                            if paths[k].status != "anchor" {
                                for turn in (1..=12).flat_map(|i| [15 * i, -15 * i]).take(23) {
                                    let alt = solve(&planes[k], pair[k], via, t, turn);
                                    if alt.valid() {
                                        angle.push_str(&format!("{width}\t{shrink}\t{wander}\t{target}\t{}\t{}\t{turn}\t{}\n",l.key,pair[k].layer,alt.points()));
                                        recovered = true;
                                        break;
                                    }
                                }
                            }
                            complete &= recovered;
                        }
                        if target == 250 && t.passes(clear(&planes[k], &pair[k].path)) {
                            counts[0] += 1;
                        }
                        let status = paths[k].status;
                        counts[match status {
                            "direct" => 1,
                            "detour" => 2,
                            "anchor" => 3,
                            "target" => 4,
                            "unresolved" => 5,
                            _ => unreachable!(),
                        }] += 1;
                    }
                    if target == 275 && complete {
                        angled_pairs += 1;
                    }
                }
                let sum = if paths.iter().all(Route::valid) {
                    let length = paths[0].len() + paths[1].len();
                    best = best.min(length);
                    if nearest_via {
                        nearest = Some(length);
                    }
                    format!("{length:.6}")
                } else {
                    "-".to_owned()
                };
                out.push_str(&format!("{width}\t{shrink}\t{wander}\t{target}\t{}\t{}\t{}\t{}\t{}\t{}\t{sum}\t{}\t{}\n",l.key,usize::from(nearest_via),via.0,via.1,paths[0].status,paths[1].status,paths[0].points(),paths[1].points()));
            }
            nearest_pairs += usize::from(nearest.is_some());
            any_pairs += usize::from(best.is_finite());
            shorter_pairs += usize::from(nearest.is_some_and(|d| best + 0.001 < d));
        }
        let [fixed, direct, detour, anchor, end, unresolved] = counts;
        assert_eq!(direct + detour + anchor + end + unresolved, 40);
        let fixed = if target == 250 {
            fixed.to_string()
        } else {
            "-".into()
        };
        let angled = if target == 275 {
            angled_pairs.to_string()
        } else {
            "-".into()
        };
        table.push_str(&format!("{width}\t{shrink}\t{wander}\t{target}\t{fixed}\t{direct}\t{detour}\t{anchor}\t{end}\t{unresolved}\t{nearest_pairs}\t{any_pairs}\t{shorter_pairs}\t{angled}\n"));
        println!("{}", table.lines().last().unwrap());
    }
    fs::write("summary.tsv", table).unwrap();
    fs::write("routes.tsv", out).unwrap();
    fs::write("angles.tsv", angle).unwrap();
}

#[cfg(test)]
mod stress_tests {
    use super::*;

    fn trial() -> Trial {
        Trial {
            width: 200,
            shrink: 50,
            wander: 24,
            target: 275,
        }
    }

    #[test]
    fn independent_losses_and_width_are_radial() {
        let t = trial();
        let equivalent = Trial {
            width: 150,
            shrink: 75,
            wander: 49,
            ..t
        };
        for (fill, drill, want) in [
            (150000, 124000, true),
            (149999, 150000, false),
            (200000, 123999, false),
        ] {
            let c = Clear { fill, drill };
            assert_eq!(t.passes(c), want);
            assert_eq!(equivalent.passes(c), want);
        }
    }

    #[test]
    fn interior_drill_rejects_an_otherwise_clear_segment() {
        let mut p = parse("0,0 3000000,0 3000000,3000000 0,3000000", vec![]);
        let t = trial();
        let (a, b) = (P(0.5, 1.), P(2.5, 1.));
        for (y, want) in [(1.273, false), (1.275, true)] {
            p.holes = vec![(P(1.5, y), 0.15)];
            let crop = t.crop(&p, a, b);
            assert_eq!(crop.radius(a, b) > t.radial() + TOL, want);
            assert_eq!(t.passes(clear(&p, &[a, b])), want);
            assert!(t.passes(clear(&p, &[a])) && t.passes(clear(&p, &[b])));
        }
    }

    #[test]
    fn longer_width_breaks_the_anchor_regardless_of_target() {
        let p = parse("0,0 3000000,0 3000000,3000000 0,3000000", vec![]);
        let c = clear(&p, &[P(1., 0.15035)]);
        assert!(trial().passes(c));
        assert!(!Trial {
            width: 201,
            ..trial()
        }
        .passes(c));
    }

    #[test]
    fn endpoint_can_slide_on_the_same_barrel() {
        let via = P(2., 1.);
        let p = parse("0,0 3000000,0 3000000,3000000 0,3000000", vec![(via, 0.15)]);
        let l = Leg {
            key: String::new(),
            layer: "In4",
            signal: P(0.35, 1.),
            via,
            path: vec![P(1., 1.), P(1.75, 1.)],
        };
        let t = Trial {
            target: 250,
            ..trial()
        };
        assert_eq!(solve(&p, &l, via, t, 0).status, "target");
        let r = solve(&p, &l, via, trial(), 30);
        let q = *r.path.last().unwrap();
        assert!((q.d(via) - 0.275).abs() < TOL && q.1 < via.1);
        assert!(trial().passes(clear(&p, &r.path)));
    }
}
