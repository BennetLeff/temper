//! Local check of the 22 manual preview sites. Geometry is board top, Y down.
use super::{get, records, row, write, Map, Write, ECO};
type Site = Map<usize, (f64, f64, f64, f64, String)>;
fn val(x: &str) -> f64 {
    x.trim_end_matches("mm").parse().unwrap()
}
fn near(x: f64, y: f64, tag: &str) {
    assert!((x - y).abs() < 0.00001, "{tag}: {x} vs {y}");
}
fn render(svg: &mut String, k: usize, id: &str, angle: &str, net: &str, site: &Site, kind: &str) {
    let left = 32 + 284 * (k % 4);
    let top = 120 + 188 * (k / 4);
    let mut max: f64 = 0.;
    for &(x, y, w, h, _) in site.values() {
        max = max
            .max((x.abs() + w / 2.) / 109.)
            .max((y.abs() + h / 2.) / 48.);
    }
    writeln!(svg,r##"<g transform="translate({left} {top})"><rect width="270" height="174" rx="8" fill="white"/><text x="13" y="24" font-size="18" font-weight="bold">{id}</text><text x="256" y="23" text-anchor="end" font-size="14" fill="#466174">{angle}° · {kind}</text>"##).unwrap();
    for (&i, &(x, y, w, h, _)) in site {
        let x = 135. + x / max;
        let y = 85. + y / max;
        let w = w / max;
        let h = h / max;
        let fill = if i == 1 { "#d46b21" } else { "#167a77" };
        writeln!(
            svg,
            r#"<rect x="{:.2}" y="{:.2}" width="{w:.2}" height="{h:.2}" rx="1" fill="{fill}"/>"#,
            x - w / 2.,
            y - h / 2.
        )
        .unwrap();
        if w >= 12. && h >= 12. {
            writeln!(svg,r#"<text x="{x:.2}" y="{:.2}" font-size="11" fill="white" text-anchor="middle">{i}</text>"#,y+4.).unwrap();
        }
    }
    writeln!(svg,r##"<path d="M131 85h8m-4 -4v8" stroke="#172b3d"/><text x="135" y="159" text-anchor="middle" font-size="14">{net}</text></g>"##).unwrap();
}
pub fn review(mut assigned: Map<String, (String, String)>) {
    let mut pads: Map<String, Site> = Map::new();
    for line in get("prior/Pad-map.csv").lines().skip(1) {
        let a = row(line);
        let id = &a[0];
        if !assigned.contains_key(id) && id != "J1" {
            continue;
        }
        if !matches!(a[10].as_str(), "SMD" | "PTH") {
            continue;
        }
        let (w, h) = (val(&a[5]), val(&a[6]));
        let (w, h) = if val(&a[9]).rem_euclid(180.) == 90. {
            (h, w)
        } else {
            (w, h)
        };
        if let Ok(pin) = a[1].parse::<usize>() {
            pads.entry(id.clone())
                .or_default()
                .insert(pin, (val(&a[3]), val(&a[4]), w, h, a[2].clone()));
        }
    }
    let j = &pads["J1"];
    assert_eq!(j[&1].4, "ac_l_in", "line pad");
    assert_eq!(j[&2].4, "ac_n_in", "neutral pad");
    near(j[&1].0, 280.955, "line axis");
    near(j[&2].0, 286.035, "neutral axis");
    near(j[&1].1, 7.5, "J1 row");
    near(j[&2].1, 7.5, "J1 row");
    let mut inlet = String::from(
        "Option\tHousing_terminal\tPCB_pad\tNet\tBoard_X_mm\tEntry_Y_mm\tOther_face_Y_mm\n",
    );
    for turned in [false, true] {
        for t in [1, 2] {
            let p = if turned { 3 - t } else { t };
            let (_, y, _, _, ref net) = j[&p];
            let (option, start, end) = if turned {
                ("OUTWARD_STUDY", y - 5.3, y + 5.9)
            } else {
                ("AS_DRAWN", y + 5.3, y - 5.9)
            };
            writeln!(
                inlet,
                "{option}\t{t}\t{p}\t{net}\t{:.3}\t{start:.3}\t{end:.3}",
                j[&p].0
            )
            .unwrap();
        }
    }
    write("J1.tsv", inlet).unwrap();
    let mut lib: Map<String, Site> = Map::new();
    for l in get("Pads.tsv").lines().skip(1) {
        let f: Vec<_> = l.split('\t').collect();
        assert!(lib
            .entry(f[0].to_string())
            .or_default()
            .insert(
                f[3].parse().unwrap(),
                (val(f[4]), val(f[5]), val(f[6]), val(f[7]), f[1].to_string())
            )
            .is_none());
    }
    let mut cpl = Map::new();
    for l in get("prior/Full-CPL.csv").lines().skip(1) {
        let a = row(l);
        assert_eq!(a[3], "Top");
        assert!(cpl.insert(a[0].clone(), a).is_none());
    }
    let mut prior = records("prior/Placement-review.tsv");
    let mut report = get("prior/Placement-review.tsv")
        .lines()
        .next()
        .unwrap()
        .to_owned()
        + "\n";
    let mut check =
        String::from("Ref\tMPN\tCode\tAngle\tBoard_pin1_X\tBoard_pin1_Y_down\tPin1_net\tCheck\n");
    let mut fit =
        String::from("Ref\tLibrary_pad\tNearest_board_pad\tCenter_difference_mm\tBody_note\n");
    let mut svg = String::from(
        r##"<svg xmlns="http://www.w3.org/2000/svg" width="1186" height="1290" viewBox="0 0 1186 1290"><rect width="1186" height="1290" fill="#eaf0f2"/><g font-family="Helvetica,Arial,sans-serif" fill="#172b3d"><text x="32" y="45" font-size="29" font-weight="bold">Bench 1   /   22 placements for supplier review</text><text x="32" y="79" font-size="16">Board top · Orange marks PCB pad 1 · Cross marks placement origin · Separate scales · Local lands only · HOLD</text>"##,
    );
    let mut k = 0;
    for (id, a) in cpl {
        let (mp, code) = assigned.remove(&id).unwrap();
        let mut f = prior.remove(&id).unwrap();
        assert_eq!(f[5], a[4], "CPL angle {id}");
        if f[9] != "PAD_FIT_PREVIEW" {
            let (cx, cy) = (val(&a[1]), -val(&a[2]));
            let mut s = pads[&id].clone();
            let pin = &pads[&id][&1];
            for p in s.values_mut() {
                p.0 -= cx;
                p.1 -= cy;
            }
            let mut kind = "passive";
            let mut note = format!("Pad 1 · {}", pin.4);
            if let Some(e) = ECO.iter().find(|e| e.ids.split(',').any(|v| v == id)) {
                assert_eq!(f[1], e.old);
                assert_eq!(f[2], e.old_code);
                assert_eq!(a[4], "0");
                f[1] = mp.clone();
                f[2] = code.clone();
                let pol = code == "C542293";
                if pol {
                    kind = "polar";
                    note = "Positive left · stripe right".into();
                    assert!(pin.4.ends_with("-damp"));
                    assert!(s[&2].4.starts_with("n_"));
                }
                let lib = &lib[&code];
                assert_eq!(lib.len(), 2);
                assert_eq!(s.len(), 2);
                let mut sum = 0.;
                let mut rev = 0.;
                for i in [1, 2] {
                    let p = &lib[&i];
                    assert_eq!(p.4, mp);
                    let q = &s[&i];
                    let d = (q.0 - p.0).hypot(q.1 - p.1);
                    assert!(d < 0.15 && p.0 * q.0 > 0., "library orientation {id}");
                    if pol {
                        near(q.2, 3.5, "polar land width");
                        near(q.3, 1.6, "polar land height");
                    }
                    sum += d * d;
                    rev += (q.0 + p.0).powi(2) + (q.1 + p.1).powi(2);
                    writeln!(
                        fit,
                        "{id}\t{i}\t{i}\t{d:.5}\t{}",
                        if pol {
                            "Check physical positive"
                        } else {
                            "Nonpolar"
                        }
                    )
                    .unwrap();
                }
                f[6] = format!("{:.5}", (sum / 2.).sqrt());
                f[7] = "0.00000".into();
                f[8] = format!("{:.5}", (rev / 2.).sqrt());
                f[9] = if pol {
                    "POLARITY_PREVIEW"
                } else {
                    "PASSIVE_PREVIEW"
                }
                .into();
            } else if id == "R5" {
                kind = "Kelvin";
                note = "1, 4 force · 2, 3 sense".into();
                assert_eq!(a[4], "270");
                for (i, net) in [
                    (1, "leg_ret"),
                    (2, "ocp_kelvin_p"),
                    (3, "ocp_kelvin_n"),
                    (4, "hv_ret"),
                ] {
                    assert_eq!(s[&i].4, net, "R5 mapping");
                }
                for (&i, p) in &lib[&code] {
                    // Fixed R(-270) in board coordinates. Never assign the symbol's two pins to four terminals.
                    let (&j, q) = s
                        .iter()
                        .min_by(|(_, a), (_, b)| {
                            (a.0 + p.1)
                                .hypot(a.1 - p.0)
                                .total_cmp(&(b.0 + p.1).hypot(b.1 - p.0))
                        })
                        .unwrap();
                    let d = (q.0 + p.1).hypot(q.1 - p.0);
                    assert_eq!(j, [1, 3, 2, 4][i - 1], "R5 shape");
                    // Each library rectangle must at least intersect its expected
                    // board land, but no arbitrary center tolerance approves this part.
                    let overlap = |offset: f64, w: f64, h: f64| {
                        ((w + h) / 2. - offset.abs()).min(w).min(h).max(0.)
                    };
                    let area = overlap(q.0 + p.1, q.2, p.3) * overlap(q.1 - p.0, q.3, p.2);
                    assert!(area > 0., "R5 open projection");
                    writeln!(
                        fit,
                        "R5\t{i}\t{j}\t{d:.5}\t{area:.4} mm2 library rectangle overlap. Kelvin review required"
                    )
                    .unwrap();
                }
            } else if id == "T1" {
                kind = "1 to 100";
                note = "1 upper right · 3 lower left".into();
                near(cx, 135., "T1 origin");
                near(cy, 110., "T1 origin");
                assert!(s[&1].0 > 0. && s[&1].1 < 0. && s[&3].0 < 0. && s[&3].1 > 0.);
            } else if id == "U1" || id == "U2" {
                kind = "DWK";
                note = "1 lower left · gaps at 12, 13".into();
                assert!(
                    s.len() == 14
                        && !s.contains_key(&12)
                        && !s.contains_key(&13)
                        && s[&1].0 < 0.
                        && s[&1].1 > 0.
                );
            } else if id == "U41" || id == "U42" {
                kind = "SSOP-36";
                note = "1 upper right · 36 lower right".into();
                assert_eq!(s.len(), 36);
                assert!(s[&1].0 > 0. && s[&1].1 < 0. && s[&36].0 > 0. && s[&36].1 > 0.);
                near(s[&1].0 - s[&2].0, 0.65, "module pitch");
            }
            render(&mut svg, k, &id, &a[4], &note, &s, kind);
            k += 1;
            writeln!(
                check,
                "{id}\t{mp}\t{code}\t{}\t{:.6}\t{:.6}\t{}\t{note}",
                a[4], pin.0, pin.1, pin.4
            )
            .unwrap();
        }
        assert_eq!((&f[1], &f[2]), (&mp, &code), "placement {id}");
        writeln!(report, "{}", f.join("\t")).unwrap();
    }
    assert!(assigned.is_empty() && prior.is_empty());
    assert_eq!(k, 22);
    svg += r##"<text x="610" y="1117" font-size="18" font-weight="bold">Review after final library assignment</text><text x="610" y="1152" font-size="15">Check body, polarity, pin 1 and feeder orientation.</text><text x="610" y="1180" font-size="15">J1 is a separate through-hole decision.</text><text x="610" y="1208" font-size="15">No supplier preview or power release.</text></g></svg>"##;
    write("Review.svg", svg + "\n").unwrap();
    write("Placement-review.tsv", report).unwrap();
    write("Manual.tsv", check).unwrap();
    write("Fit.tsv", fit).unwrap();
}
