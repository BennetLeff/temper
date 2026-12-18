// Read only the pinned unit exports. A proposed web occupies both long edges at x.
// The score is the smallest remaining margin across the two sides and both faces.
include!("reader.rs");
include!("geometry.rs");
const HEADERS: [&str; 9] = ["J1", "J2", "J3", "J7", "J9", "J10", "J12", "J14", "J15"];
fn bit(job: &str, o: &Obstacle) -> usize {
    if job != "r8" || o.kind != Part {
        return 0;
    }
    HEADERS
        .iter()
        .position(|&id| Some(id) == o.label.split_whitespace().next())
        .map_or(0, |i| 1 << i)
}
fn delayed(bits: usize) -> String {
    let refs: Vec<_> = HEADERS
        .iter()
        .enumerate()
        .filter(|(i, _)| bits & (1 << i) != 0)
        .map(|(_, r)| *r)
        .collect();
    if refs.is_empty() {
        "none".into()
    } else {
        refs.join(",")
    }
}
fn floor(kind: Kind, strict: bool) -> f64 {
    if strict || kind == Part {
        2.5
    } else if kind == Via {
        0.5
    } else {
        1.0
    }
}
#[derive(Debug, Clone)]
struct Site {
    x: i32,
    fixed: f64,
    headers: [f64; 9],
}
impl Site {
    fn score(&self, late: usize) -> f64 {
        self.headers
            .iter()
            .enumerate()
            .filter(|(i, _)| late & (1 << i) == 0)
            .fold(self.fixed, |m, (_, s)| m.min(*s))
    }
}
fn sites(b: &Board, obs: &[Obstacle], width: f64, strict: bool) -> Vec<Site> {
    (16..=b.width * 2 - 16)
        .map(|x| {
            let mut site = Site {
                x,
                fixed: f64::INFINITY,
                headers: [f64::INFINITY; 9],
            };
            let a = b.segment(x as f64 / 2., true, width);
            let z = b.segment(x as f64 / 2., false, width);
            for o in obs {
                let reserve = a.gap(&o.shape).min(z.gap(&o.shape)) - floor(o.kind, strict);
                let mask = bit(b.job, o);
                let best = if mask == 0 {
                    &mut site.fixed
                } else {
                    &mut site.headers[mask.trailing_zeros() as usize]
                };
                *best = best.min(reserve);
            }
            site
        })
        .collect()
}
#[derive(Clone, Debug)]
struct Plan {
    late: usize,
    xs: Vec<i32>,
    max_loss: f64,
    cost: i64,
}
// Feasibility for a fixed minimum margin. A path has one state per rightmost web.
// X uses half-mm ticks. Keep traceback only for the final optimization.
fn reach(width: i32, pts: &[(i32, f64)], n: usize, limit: f64) -> bool {
    let mut prev: Vec<i32> = pts
        .iter()
        .filter(|(x, s)| *s >= limit && *x <= 60)
        .map(|p| p.0)
        .collect();
    for _ in 1..n {
        if prev.is_empty() {
            return false;
        }
        let mut at = 0;
        prev = pts
            .iter()
            .filter_map(|&(x, s)| {
                if s < limit {
                    return None;
                }
                while at < prev.len() && prev[at] < x - 120 {
                    at += 1
                }
                (at < prev.len() && prev[at] <= x - 50).then_some(x)
            })
            .collect();
    }
    prev.last().is_some_and(|&x| x >= width * 2 - 60)
}
fn choose(b: &Board, s: &[Site], loss: f64) -> Option<Plan> {
    let usable = if b.job == "r8" {
        s.iter().fold(0usize, |mask, p| {
            mask | p
                .headers
                .iter()
                .enumerate()
                .filter(|(_, v)| **v < loss)
                .fold(0, |a, (i, _)| a | (1 << i))
        })
    } else {
        0
    };
    let mut best: Option<Plan> = None;
    for count in 0..=usable.count_ones() {
        for late in (0..=usable).filter(|v| v & !usable == 0 && v.count_ones() == count) {
            let pts: Vec<_> = s
                .iter()
                .filter_map(|p| {
                    let margin = p.score(late);
                    (margin >= loss).then_some((p.x, margin))
                })
                .collect();
            let Some(n) = (2..=b.width as usize / 25 + 1).find(|&n| reach(b.width, &pts, n, loss))
            else {
                continue;
            };
            if best.as_ref().is_some_and(|r| r.xs.len() < n) {
                continue;
            }
            let mut vals: Vec<_> = pts.iter().map(|p| p.1).collect();
            vals.sort_by(f64::total_cmp);
            vals.dedup();
            let k = vals.partition_point(|v| reach(b.width, &pts, n, *v));
            let max_loss = vals[k - 1];
            let mut paths = vec![(0, 0i64, Vec::new())];
            for i in 0..n {
                let mut next = vec![];
                for &(x, margin) in &pts {
                    if margin < max_loss {
                        continue;
                    }
                    let prev = paths
                        .iter()
                        .filter(|p| {
                            if i == 0 {
                                x <= 60
                            } else {
                                (50..=120).contains(&(x - p.0))
                            }
                        })
                        .min_by_key(|p| p.1);
                    if let Some((_, old, path)) = prev {
                        let mut xs = path.clone();
                        xs.push(x);
                        let delta = x * n as i32 - (2 * i as i32 + 1) * b.width;
                        next.push((x, old + i64::from(delta).pow(2), xs));
                    }
                }
                paths = next;
            }
            let (_, cost, xs) = paths
                .into_iter()
                .filter(|p| p.0 >= b.width * 2 - 60)
                .min_by_key(|p| p.1)
                .unwrap();
            let p = Plan {
                late,
                xs,
                max_loss,
                cost,
            };
            if best.as_ref().is_none_or(|r| {
                (p.xs.len(), -p.max_loss, p.cost) < (r.xs.len(), -r.max_loss, r.cost)
            }) {
                best = Some(p)
            }
        }
        if best.is_some() {
            break;
        }
    }
    best
}
fn positions(p: &Plan) -> String {
    p.xs.iter()
        .map(|x| format!("{:.1}", *x as f64 / 2.))
        .collect::<Vec<_>>()
        .join(",")
}
include!("drawing.rs");
include!("supply.rs");
fn detail(b: &Board, obs: &[Obstacle], plan: &Plan, output: &mut String) {
    let installed = mount(b.job);
    for h in HEADERS.iter().filter(|_| b.job == "r8") {
        assert_eq!(installed[*h], (true, true));
    }
    for i in &plan.xs {
        let x = *i as f64 / 2.;
        for top in [true, false] {
            let edge = if top { "Upper" } else { "Lower" };
            let segment = b.segment(x, top, 5.);
            write!(
                output,
                "{}\t{edge}\t{x:.1}\t{:.1}\t{:.1}",
                b.job,
                b.x + x,
                segment.y
            )
            .unwrap();
            for kind in [Some(Part), Some(Mask), Some(Via), None] {
                let closest = obs
                    .iter()
                    .filter(|o| {
                        bit(b.job, o) & plan.late == 0
                            && kind.map_or(matches!(o.kind, Bore | Opening), |k| k == o.kind)
                    })
                    .map(|o| (segment.gap(&o.shape), o))
                    .min_by(|a, b| a.0.total_cmp(&b.0));
                if let Some((d, o)) = closest {
                    assert!(d >= floor(o.kind, b.job != "r8") + plan.max_loss - 1e-8);
                    write!(output, "\t{d:.6}\t{}", o.label).unwrap();
                } else {
                    output.push_str("\t-\t-")
                }
            }
            let (d, part) = obs
                .iter()
                .filter(|o| o.kind == Part)
                .map(|o| (segment.gap(&o.shape), o))
                .min_by(|a, b| a.0.total_cmp(&b.0))
                .unwrap();
            writeln!(output, "\t{d:.6}\t{}", part.label).unwrap();
        }
    }
}
fn main() {
    replay_cam();
    let mut sensitivity=String::from("Job\tWeb_mm\tFloors\tAssumed_loss_mm\tDelayed_headers\tWorst_loss_budget_mm\tCenter_X_from_left_mm\n");
    let mut detail_rows=String::from("Job\tEdge\tX_from_left_mm\tUnit_X_mm\tUnit_Y_down_mm\tBody_gap_mm\tBody\tMask_gap_mm\tMask\tVia_gap_mm\tVia_X_Y\tHole_or_profile_gap_mm\tHole_or_profile\tAll_fitted_body_gap_mm\tAll_fitted_nearest\n");
    let mut svg = drawing();
    let mut alternate = detail_rows.clone();
    for b in UNITS {
        let obs = b.obstacles();
        for (width, strict) in [(5., true), (4., false), (5., false), (6., false)] {
            let grid = sites(&b, &obs, width, strict);
            for loss in [0., 0.20, 0.30, 0.40] {
                let floors = if strict { "uniform" } else { "by_feature" };
                write!(sensitivity, "{}\t{width}\t{floors}\t{loss:.2}\t", b.job).unwrap();
                if let Some(p) = choose(&b, &grid, loss) {
                    writeln!(
                        sensitivity,
                        "{}\t{:.6}\t{}",
                        delayed(p.late),
                        p.max_loss,
                        positions(&p)
                    )
                    .unwrap();
                    if strict == (b.job != "r8") && width == 5. && loss == 0.20 {
                        draw(&mut svg, &b, &obs, &p);
                        detail(&b, &obs, &p, &mut detail_rows);
                        if b.job == "r8" {
                            let mut alternative = grid.clone();
                            // Require J15 to be present during separation.
                            let j = HEADERS.iter().position(|&h| h == "J15").unwrap();
                            for v in &mut alternative {
                                v.fixed = v.fixed.min(v.headers[j]);
                            }
                            let alt = choose(&b, &alternative, loss).unwrap();
                            assert_eq!(delayed(alt.late), "J3,J12");
                            detail(&b, &obs, &alt, &mut alternate);
                        }
                    }
                } else {
                    sensitivity.push_str("no layout\t-\t-\n")
                }
            }
        }
    }
    finish(&mut svg);
    assert_eq!(alternate.lines().count(), 11);
    fs::write("alternate.tsv", alternate).unwrap();
    assert_eq!(detail_rows.lines().count(), 21);
    fs::write("clearances.tsv", detail_rows).unwrap();
    fs::write("sensitivity.tsv", sensitivity).unwrap();
    fs::write(
        "availability.tsv",
        reconcile(&fs::read_to_string("stock.tsv").unwrap()),
    )
    .unwrap();
}
#[cfg(test)]
mod reviews {
    use super::*;
    // Independent check of spacing via a quadratic search, including all single-header deferrals.
    fn possible(b: &Board, grid: &[Site], late: usize) -> bool {
        let mut ok = vec![];
        for p in grid.iter().filter(|p| p.score(late) >= 0.20) {
            if p.x <= 60 || ok.iter().any(|q| (50..=120).contains(&(p.x - q))) {
                ok.push(p.x);
            }
        }
        ok.iter().any(|x| b.width * 2 - x <= 60)
    }
    #[test]
    fn r8_minimum() {
        let b = &UNITS[0];
        let obs = b.obstacles();
        for width in [4., 5., 6.] {
            let g = sites(b, &obs, width, false);
            let p = choose(b, &g, 0.20).unwrap();
            assert_eq!(delayed(p.late), "J3,J15");
            assert!(possible(b, &g, p.late));
            let mut pairs = Vec::new();
            for late in 0usize..512 {
                if late.count_ones() == 2 && possible(b, &g, late) {
                    pairs.push(delayed(late));
                }
                if late.count_ones() <= 1 {
                    assert!(!possible(b, &g, late));
                }
            }
            assert_eq!(pairs, ["J3,J12", "J3,J15"]);
            assert!(choose(b, &g, 0.4).is_none());
        }
    }
    #[test]
    fn retained_obstacles() {
        let b = &UNITS[0];
        let mut obs = b.obstacles();
        assert_eq!(
            bit(b.job, obs.iter().find(|o| o.label == "J13 Top").unwrap()),
            0
        );
        let chosen = choose(b, &sites(b, &obs, 5., false), 0.20).unwrap();
        let instant = |o: &[Obstacle]| {
            sites(b, o, 5., false)
                .into_iter()
                .find(|p| p.x == 377)
                .unwrap()
                .score(chosen.late)
        };
        assert!(instant(&obs) >= 0.20);
        let mut extra = Obstacle {
            kind: Via,
            label: "test".into(),
            shape: rect(208.5, 20., 208.5, 20.),
        };
        extra.shape.s = Shape::circle(0.30);
        obs.push(extra);
        assert!(instant(&obs) < 0.);
    }
    #[test]
    fn shared_sensor_edge() {
        let b = &UNITS[2];
        let mut obs = b.obstacles();
        let before = choose(b, &sites(b, &obs, 5., true), 0.2).unwrap();
        assert_eq!(before.xs, vec![46, 96]);
        obs.push(Obstacle {
            kind: Part,
            label: "J9 Bottom".into(),
            shape: rect(226., 78., 230., 79.),
        });
        assert_ne!(
            choose(b, &sites(b, &obs, 5., true), 0.2).unwrap().xs,
            before.xs
        );
    }
    #[test]
    fn endpoint_and_spacing() {
        assert!(reach(120, &[(60, 1.), (180, 1.)], 2, 1.));
        assert!(!reach(120, &[(59, 1.), (180, 1.)], 2, 1.));
        assert!(!reach(120, &[(60, 1.), (179, 1.)], 2, 1.));
        assert!(!reach(120, &[(60, 1.), (180, 0.99)], 2, 1.));
    }
    #[test]
    fn supply_rejects_bad_records() {
        let stock = fs::read_to_string("stock.tsv").unwrap();
        for broken in [
            stock.replace("TPS3823A-33DBVR", "TPS3823-33DBVR"),
            stock.replace("C495329", "C702191"),
            stock.replace("C495329", "C99999"),
            stock.replace("\t0\tlive", "\t-\tlive"),
            stock.replace("\tlive\t", "\tdaily\t"),
        ] {
            assert!(std::panic::catch_unwind(|| reconcile(&broken)).is_err());
        }
    }
}
