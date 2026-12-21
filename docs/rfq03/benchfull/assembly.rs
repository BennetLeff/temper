// Assembly derivative only. No CAD writes. Coordinates are top view, Y down in both pad tables.
use std::collections::{BTreeMap as Map, BTreeSet as Set};
use std::fmt::Write;
use std::fs::{read_to_string as read, write};
#[allow(dead_code)]
mod old {
    include!("../benchdfm/mapping.rs");
    pub fn row(s: &str) -> Vec<String> {
        parse(s)
    }
    pub fn line(a: &[&str]) -> String {
        csv(a)
    }
}
use old::{line, row};
type Pt = (f64, f64);
type Pads = Map<String, Pt>;
const LDO: [&str; 4] = ["U3", "U37", "U38", "U39"];
const NEW: &str = "MIC5233-5.0YM5-TR";
const OLD: &str = "TPS70950DBVR";
fn get(p: &str) -> String {
    read(p).unwrap_or_else(|_| panic!("missing {p}"))
}
fn pos(v: &str) -> f64 {
    v.trim_end_matches("mm").parse().unwrap()
}
fn rot((x, y): Pt, a: i32) -> Pt {
    match a {
        0 => (x, y),
        90 => (y, -x),
        180 => (-x, -y),
        270 => (-y, x),
        _ => panic!(),
    }
}
// Fit translation only to score the orientation. Never apply this to the machine origin.
fn fit(lands: &Pads, lib: &Pads) -> (i32, f64, f64, f64) {
    assert!(
        lands.len() >= 2 && lands.keys().eq(lib.keys()),
        "pin number sets"
    );
    let mut scores = vec![];
    for angle in [0, 90, 180, 270] {
        let diff: Vec<_> = lands
            .iter()
            .map(|(k, (x, y))| {
                let (a, b) = rot(lib[k], angle);
                (x - a, y - b)
            })
            .collect();
        let n = diff.len() as f64;
        let dx = diff.iter().map(|p| p.0).sum::<f64>() / n;
        let dy = diff.iter().map(|p| p.1).sum::<f64>() / n;
        let rms = (diff
            .iter()
            .map(|(x, y)| (x - dx).powi(2) + (y - dy).powi(2))
            .sum::<f64>()
            / n)
            .sqrt();
        scores.push((angle, rms, dx.hypot(dy)));
    }
    scores.sort_by(|a, b| a.1.total_cmp(&b.1));
    let (a, r, t) = scores[0];
    assert!(
        r < 0.33 && t < 0.12 && scores[1].1 > r + 0.45,
        "unresolved fit {scores:?}"
    );
    (a, r, t, scores[1].1)
}
fn stage(geo: &str) {
    let mut pins = Map::new();
    let mut parts = Map::new();
    for l in geo.lines() {
        let a: Vec<_> = l.split('\t').collect();
        match a[0] {
            "p" => {
                pins.insert((a[1], a[2]), a[10]);
            }
            "f" => {
                parts.insert(a[1], a[2]);
            }
            _ => (),
        }
    }
    for (u, vi, g, vo, c) in [
        ("U3", "v15_ls", "ocp_kelvin_p", "hot5", "C26"),
        ("U37", "v15_ls", "n_ls", "monitor_ls-v5", "C132"),
        ("U38", "p_ha", "n_ha", "bias_ha.monitor-v5", "C136"),
        ("U39", "p_hb", "n_hb", "bias_hb.monitor-v5", "C140"),
    ] {
        assert_eq!(
            [
                pins[&(u, "1")],
                pins[&(u, "2")],
                pins[&(u, "3")],
                pins[&(u, "5")]
            ],
            [vi, g, vi, vo],
            "rail topology {u}"
        );
        let nc = pins[&(u, "4")];
        assert!(nc.ends_with("-nc") && pins.values().filter(|v| **v == nc).count() == 1);
        assert_eq!([pins[&(c, "1")], pins[&(c, "2")]], [vo, g]);
        assert_eq!(parts[c], "UMK325AB7106KM-T", "output cap {u}");
        assert_eq!(parts[u], OLD);
    }
}
fn companion() {
    for (name, n, top) in [
        ("r8/REVIEW", 343, 343),
        ("ui/REVIEW-ui", 47, 14),
        ("tab/REVIEW-tab", 6, 2),
    ] {
        let mut ids = Set::new();
        for l in get(&format!("comp/{name}-bom.csv")).lines().skip(1) {
            let f = row(l);
            for id in f[1].split(',') {
                assert!(ids.insert(id.trim().to_owned()));
                if name == "r8/REVIEW" && id == "U21" {
                    assert_eq!((&*f[0], &*f[3]), ("TPS3823A-33DBVR", "C702191"))
                }
            }
        }
        assert_eq!(ids.len(), n);
        let mut front = 0;
        for l in get(&format!("comp/{name}-cpl.csv")).lines().skip(1) {
            let f = row(l);
            assert!(ids.remove(&f[0]));
            match f[3].as_str() {
                "Top" => front += 1,
                "Bottom" => (),
                _ => panic!("side"),
            }
        }
        assert!(ids.is_empty());
        assert_eq!(front, top);
    }
}
mod ports;
mod screen;
fn main() {
    screen::check();
    ports::check();
    stage(&get("baseline.geo"));
    stage(&get("geo"));
    companion();
    let resolved = get("resolved.tsv");
    let source = get("source.tsv");
    let mut count = 0;
    for (old, new) in source.lines().zip(resolved.lines()) {
        let id = old.split('\t').next().unwrap();
        if LDO.contains(&id) {
            assert!(old.contains(OLD));
            assert_eq!(new, old.replace(OLD, NEW));
            count += 1;
        } else {
            assert_eq!(old, new)
        }
    }
    assert_eq!(
        (source.lines().count(), resolved.lines().count(), count),
        (511, 511, 4)
    );
    let mut inv = String::new();
    let mut extra = String::new();
    for (i, l) in get("assembly/Inventory.csv").lines().enumerate() {
        let mut f = row(l);
        if f[2] == OLD {
            assert_eq!(f[4], "U3,U37,U38,U39");
            f[1] = "Microchip Technology".into();
            f[2] = NEW.into();
        }
        let out = line(&f.iter().map(String::as_str).collect::<Vec<_>>());
        inv += &out;
        if i == 0 || f[0] != "SMT" {
            extra += &out;
        }
    }
    assert!(!inv.contains(OLD) && inv.matches(NEW).count() == 1);
    write("Full-inventory.csv", inv).unwrap();
    write("Other-processes.csv", extra).unwrap();
    let mut lib: Map<String, Pads> = Map::new();
    let mut model = Map::new();
    for l in get("library.tsv").lines().skip(1) {
        let f: Vec<_> = l.split('\t').collect();
        assert_eq!(f.len(), 6);
        assert!(lib
            .entry(f[0].into())
            .or_default()
            .insert(f[3].into(), (pos(f[4]), pos(f[5])))
            .is_none());
        if let Some(prev) = model.insert(f[0].to_string(), f[1].to_string()) {
            assert_eq!(prev, f[1]);
        }
    }
    assert_eq!(lib.len(), 81);
    let mut ids = Map::new();
    let mut used = Set::new();
    let mut bom = String::from("Comment,Designator,Footprint,LCSC Part #\n");
    let mut request=String::from("Manufacturer,Manufacturer Part Number,LCSC Part #,Per board,Five minimum,References,Action\n");
    // A snapshot is evidence of availability at one instant, never a reservation.
    let stock = get("stock.tsv");
    let mut live = Map::new();
    for l in stock.lines().skip(1) {
        let a: Vec<_> = l.split('\t').collect();
        assert_eq!(a.len(), 5);
        assert!(a[4].starts_with("2026-12-21T06:"));
        assert!(live
            .insert(a[0], (a[2], a[3].parse::<usize>().unwrap()))
            .is_none());
    }
    let mut supply = String::from("MPN\tCode\tPer_board\tFive_min\tStock_20261221_UTC\tShortfall_before_attrition\tDisposition\n");
    let exceptional = get("External.csv");
    let mut short: Map<_, _> = exceptional
        .lines()
        .skip(1)
        .map(|l| {
            let f = row(l);
            (f[0].clone(), f)
        })
        .collect();
    let info: Map<_, _> = resolved
        .lines()
        .map(|l| {
            let f: Vec<_> = l.split('\t').collect();
            (f[0], (f[1], f[2]))
        })
        .collect();
    for l in get("Full-review-BOM.csv").lines().skip(1) {
        let mut b = row(l);
        assert_eq!(b.len(), 4);
        if b[0] == OLD {
            assert_eq!(
                (&*b[1], &*b[2], &*b[3]),
                ("U3,U37,U38,U39", "SOT-23-5", "C96028")
            );
            b[0] = NEW.into();
            b[3] = "C219988".into();
        }
        let (mp, refs, fp, code) = (&*b[0], &*b[1], &*b[2], &*b[3]);
        if !code.is_empty() {
            assert!(used.insert(code.to_string()));
        }
        if let Some(m) = model.get(code) {
            assert_eq!(m, mp, "catalog identity {code}")
        }
        for id in refs.split(',') {
            assert_eq!(info[id].0, mp);
            assert!(info[id].1.ends_with(&format!(":{fp}")));
            assert!(ids
                .insert(id.to_string(), (mp.to_string(), code.to_string()))
                .is_none());
        }
        let per = refs.split(',').count();
        let need = 5 * per;
        let (avail, deficit, action) = if code.is_empty() {
            ("-".to_owned(), "-".to_owned(), "UNASSIGNED")
        } else {
            let (name, qty) = live.remove(code).expect("missing stock record");
            if code == "C20526" {
                assert_eq!((mp, name), ("MMBT3904", "MMBT3904(RANGE:100-300)"));
            } else {
                assert_eq!(mp, name, "snapshot identity {code}");
            }
            (
                qty.to_string(),
                need.saturating_sub(qty).to_string(),
                if qty < need { "SOURCE" } else { "RECHECK" },
            )
        };
        assert_eq!(
            short.contains_key(mp),
            action != "RECHECK",
            "sourcing list drift {mp}"
        );
        writeln!(
            supply,
            "{mp}\t{code}\t{per}\t{need}\t{avail}\t{deficit}\t{action}"
        )
        .unwrap();
        if let Some(s) = short.remove(mp) {
            assert_eq!(s[2], refs);
            assert_eq!(s[3], refs.split(',').count().to_string());
            assert_eq!(s[4], (refs.split(',').count() * 5).to_string());
            let action = match mp {
                "R24C2T25/R-R" => "Exact RECOM identity and assembly qualification required",
                "GRM31A5C3A102JW01D" | "RC2010FR-073K3L" => {
                    "Confirm orderable MPN before any sourcing"
                }
                _ if code.is_empty() => "New exact library assignment and rotation required",
                _ => "Quote full quantity plus feeder allowance",
            };
            request += &line(&[&s[1], mp, code, &s[3], &s[4], refs, action]);
        }
        bom += &line(&[mp, refs, fp, code]);
    }
    assert!(short.is_empty() && !bom.contains(OLD));
    assert_eq!(
        (
            ids.len(),
            bom.lines().count(),
            used.len(),
            request.lines().count()
        ),
        (461, 90, 84, 12)
    );
    assert_eq!(ids["R204"].0, "0603WAF0000T5E");
    assert_eq!(ids["U88"].0, "SN74LVC1G10DBVR");
    assert!(!ids.contains_key("C208"));
    assert_eq!(live.len(), 4);
    for (code, name) in [
        ("C9900245652", "R24C2T25/R-R"),
        ("C702191", "TPS3823A-33DBVR"),
        ("C43695307", "TPS3823A-33DBVRG4"),
        ("C5118857", "74650074R"),
    ] {
        assert_eq!(live[code].0, name);
    }
    write("Supply.tsv", supply).unwrap();
    write("Full-BOM.csv", bom).unwrap();
    write("Sourcing-11.csv", request).unwrap();
    let mut pads: Map<String, Pads> = Map::new();
    for l in get("assembly/Pad-map.csv").lines().skip(1) {
        let f = row(l);
        if ids.contains_key(&f[0]) && !f[1].is_empty() {
            assert_eq!(f[10], "SMD");
            assert!(pads
                .entry(f[0].clone())
                .or_default()
                .insert(f[1].clone(), (pos(&f[3]), pos(&f[4])))
                .is_none());
        }
    }
    let geo = get("geo");
    let anchors: Map<_, _> = geo
        .lines()
        .filter(|l| l.starts_with("f\t"))
        .map(|l| {
            let a: Vec<_> = l.split('\t').collect();
            (
                a[1],
                (
                    pos(a[4]) / 1e6,
                    pos(a[5]) / 1e6,
                    pos(a[6]).rem_euclid(360.),
                    a[7],
                ),
            )
        })
        .collect();
    let mut proposal = Map::new();
    for l in get("proposal.csv").lines().skip(1) {
        let a = row(l);
        assert!(proposal.insert(a[0].clone(), a).is_none());
    }
    assert_eq!(proposal.len(), 425);
    let mut out = String::from("Designator,Mid X,Mid Y,Layer,Rotation\n");
    let mut audit=String::from("Ref\tMPN\tCode\tKiCad_deg\tOffset_deg\tCPL_deg\tRMS_mm\tOrigin_delta_mm\tSecond_RMS_mm\tReview\n");
    let (mut old_changes, mut half, mut quarter, mut pending) = (0, 0, 0, 0);
    for l in get("assembly/SMT-CPL.csv").lines().skip(1) {
        let f = row(l);
        assert_eq!(f[3], "Top");
        let id = f[0].as_str();
        let (mp, code) = ids.remove(id).unwrap();
        let raw = f[4].parse::<i32>().unwrap();
        assert!([0, 90, 180, 270].contains(&raw));
        let (x, y) = (pos(&f[1]), -pos(&f[2]));
        assert_eq!(
            anchors[id],
            (x, y, f64::from(raw), "False"),
            "native anchor {id}"
        );
        let mut board = pads.remove(id).unwrap();
        for p in board.values_mut() {
            p.0 -= x;
            p.1 -= y;
        }
        let mut angle = raw;
        let mut evidence = String::from("-\t-\t-");
        let status = if id == "R5" {
            // The shunt library pairs force/sense at 1/3 instead of 1/2.
            // Do not infer a rotation from an incorrect pin correspondence.
            assert_eq!((&*code, raw), ("C4248455", 270));
            pending += 1;
            "KELVIN_REVIEW"
        } else if let Some(p) = lib.get(&code) {
            let (a, r, t, next) = fit(&board, p);
            angle = a;
            evidence = format!("{r:.5}\t{t:.5}\t{next:.5}");
            if LDO.contains(&id) {
                assert_eq!((angle, code.as_str()), (270, "C219988"), "MIC orientation");
            }
            "PAD_FIT_PREVIEW"
        } else {
            assert!(code.is_empty() || matches!(code.as_str(), "C2162098" | "C728510" | "C877858"));
            pending += 1;
            "NO_EXACT_FOOTPRINT"
        };
        let delta = (angle - raw).rem_euclid(360);
        match delta {
            180 => half += 1,
            270 => quarter += 1,
            0 => (),
            _ => panic!("unexpected angle {id}"),
        };
        if let Some(p) = proposal.remove(id) {
            assert_eq!(&p[..4], &f[..4], "reference geometry {id}");
            let expected = if LDO.contains(&id) { 180 } else { angle };
            assert_eq!(p[4], expected.to_string(), "proposal disagreement {id}");
            if expected != raw {
                old_changes += 1;
            }
        }
        writeln!(
            audit,
            "{id}\t{mp}\t{code}\t{raw}\t{delta}\t{angle}\t{evidence}\t{status}"
        )
        .unwrap();
        out += &line(&[id, &f[1], &f[2], &f[3], &angle.to_string()]);
    }
    assert!(proposal.is_empty() && ids.is_empty() && pads.is_empty());
    assert_eq!((old_changes, half, quarter, pending), (67, 55, 23, 22));
    write("Placement-review.tsv", audit).unwrap();
    write("Full-CPL.csv", out).unwrap();
    println!("511 source parts, four regulator changes, 89 SMT lines, 461 placements. {old_changes} corrections on the former subset. Full: {half} +180, {quarter} +270, {pending} retained for manual review.");
}
