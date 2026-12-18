// Common Gerber coordinates in nm. Only the pinned KiCad X2 dialect is accepted.
use std::{collections::BTreeSet, fs};
type Pt = (i64, i64);
fn read(name: &str) -> String {
    fs::read_to_string(name).unwrap()
}
fn nm(value: &str) -> i64 {
    let x = value.trim_end_matches("mm").parse::<f64>().unwrap() * 1e6;
    assert!((x.round() - x).abs() < 1e-6);
    x.round() as i64
}
fn unique<'a>(text: &'a str, prefix: &str) -> &'a str {
    let mut rows = text.lines().filter(|r| r.starts_with(prefix));
    let r = rows.next().unwrap_or_else(|| panic!("missing {prefix}"));
    assert!(rows.next().is_none());
    r
}
fn xy(line: &str, end: &str) -> Pt {
    let (x, y) = line
        .strip_prefix('X')
        .unwrap()
        .strip_suffix(end)
        .unwrap()
        .split_once('Y')
        .unwrap();
    (x.parse().unwrap(), y.parse().unwrap())
}
fn pad(cu: &str, id: &str, pin: usize, net: &str) -> Pt {
    let key = format!("%TO.P,{id},{pin}*%\n");
    let (_, rest) = cu.split_once(&key).unwrap();
    assert!(!rest.contains(&key));
    let mut rows = rest.lines();
    assert_eq!(rows.next().unwrap(), format!("%TO.N,{net}*%"), "pad net");
    xy(rows.next().unwrap(), "D03*")
}
fn netlist(nets: &str, id: &str, pin: usize, net: &str) {
    let needle = format!("(ref \"{id}\")\n\t\t\t\t(pin \"{pin}\")");
    let mut matches = nets.split("\n\t\t(net\n").filter(|n| n.contains(&needle));
    let item = matches.next().unwrap();
    assert_eq!(item.matches(&needle).count(), 1);
    assert_eq!(
        item.lines().nth(1).unwrap().trim(),
        format!("(name \"{net}\")"),
        "schematic"
    );
    assert!(matches.next().is_none());
}
fn placed(text: &str, id: &str, part: &str) -> (Pt, i64) {
    let row = csv(unique(text, &format!("\"{id}\",")), 7);
    assert_eq!((row[1], row[6]), (part, "bottom"));
    ((nm(row[3]), nm(row[4])), nm(row[5]))
}
fn flashes(layer: &str, id: &str) -> BTreeSet<Pt> {
    let key = format!("%TO.C,{id}*%\n");
    let (_, rest) = layer.split_once(&key).unwrap();
    assert!(!rest.contains(&key));
    let (data, _) = rest.split_once("%TD*%").unwrap();
    let out: Vec<_> = data.lines().map(|l| xy(l, "D03*")).collect();
    assert_eq!(out.len(), 2);
    out.into_iter().collect()
}
// For a horizontal or vertical round-capped silk stroke, reduce to the nearest
// point on the segment and use the mask's exact rounded-rectangle distance.
fn silk(s: &str, id: &str, center: Pt, masks: &[Shape]) -> (f64, f64) {
    assert!(s.contains("%ADD12C,0.120000*%"));
    let positive = s.split_once("%LPC*%").unwrap().0;
    let (head, tail) = positive.split_once(&format!("%TO.C,{id}*%\n")).unwrap();
    assert_eq!(
        head.lines().rev().find(|r| r.starts_with('D')),
        Some("D12*")
    );
    let line: Vec<_> = tail.lines().take(6).collect();
    let mut gap = [f64::INFINITY; 2];
    let (x, y) = center;
    let bar = x - 1_260_000;
    let lo = y - 600_000;
    let hi = y + 600_000;
    let expected = [
        ((bar, lo), (bar, hi)),
        ((x + 700_000, hi), (bar, hi)),
        ((x + 700_000, lo), (bar, lo)),
    ];
    for (i, pair) in line.chunks_exact(2).enumerate() {
        let a = xy(pair[0], "D02*");
        let b = xy(pair[1], "D01*");
        assert_eq!((a, b), expected[i], "silk polarity mark");
        for mask in masks {
            let p = (
                mask.at.0.clamp(a.0.min(b.0), a.0.max(b.0)),
                mask.at.1.clamp(a.1.min(b.1), a.1.max(b.1)),
            );
            let d = (mask.distance2(p) as f64).sqrt() / 2. - mask.r as f64 - 60_000.;
            assert!(d > 0., "silk meets mask");
            gap[0] = gap[0].min(d);
            if i == 0 {
                gap[1] = gap[1].min(d);
            }
        }
    }
    (gap[0], gap[1])
}
fn main() {
    let cu = read("controller-B_Cu.gbl");
    let orig = read("original.gtl");
    let front = read("controller-F_Cu.gtl");
    let mask = read("controller-B_Mask.gbs");
    let paste = read("controller-B_Paste.gbp");
    let rear = read("controller-B_Silkscreen.gbo");
    let nets = read("trial.net");
    let deltas = read("changes.tsv");
    let old = read("REVIEW-cpl.csv");
    let native = read("native.csv");
    let mirror = read("mirror.csv");
    let library = read("library.tsv");
    let block = read("rtd_c1_block.ato");
    let parts = read("controller_parts.ato");
    let tvs = parts
        .split_once("component EsdTvs3v3:")
        .unwrap()
        .1
        .split("\ncomponent ")
        .next()
        .unwrap();
    for spec in [
        "signal K ~ pin 1",
        "signal A ~ pin 2",
        "mpn = \"ESD5Z3.3T1G\"",
    ] {
        assert!(tvs.contains(spec), "TVS definition");
    }
    let art = read("rim.art");
    let masks: Vec<_> = art
        .lines()
        .filter(|r| r.starts_with("Mask\tB\t"))
        .map(|r| {
            let mut a = shape(&r.split('\t').collect::<Vec<_>>(), 3);
            a.at.1 *= -1;
            a
        })
        .collect();
    assert_eq!(masks.len(), 76);
    println!("ref\tJ3_pin\tsignal\tbase_deg\ttrial_deg\tpad1_x_nm\tpad1_y_nm\tpad2_x_nm\tpad2_y_nm\tJ3_distance_um\tlibrary_residual_um\treversed_um\tsilk_gap_um\tbar_gap_um");
    for (i, (tag, signal)) in [
        ("fp", "rtd_force_p"),
        ("sp", "rtd_sense_p_ext"),
        ("sn", "rtd_sense_n_ext"),
        ("fn", "rtd_force_n"),
    ]
    .into_iter()
    .enumerate()
    {
        let pin = i + 1;
        assert!(block.contains(&format!("j_rtd1.p{pin} ~ {signal} ")));
        netlist(&nets, "J3", pin, signal);
        let j = pad(&cu, "J3", pin, signal);
        assert_eq!(pad(&front, "J3", pin, signal), j);
        pad(&orig, "J3", pin, signal);
        for diode in [false, true] {
            let (id, part, code, terminal, ground, half) = if diode {
                (
                    format!("D{}", i + 2),
                    "ESD5Z3.3T1G",
                    "C61148",
                    "K",
                    "A",
                    700_000,
                )
            } else {
                (
                    format!("C{}", i + 42),
                    "CC0603KRX7R9BB224",
                    "C107083",
                    "p1",
                    "p2",
                    775_000,
                )
            };
            let instance = format!("{}_j_{tag}", if diode { "d" } else { "c" });
            for spec in [
                format!("{signal} ~ {instance}.{terminal}"),
                format!("{instance}.{ground} ~ power.gnd"),
            ] {
                assert!(block.lines().any(|r| r.trim() == spec), "source intent");
            }
            let bom = read("REVIEW-bom.csv");
            let order = csv(unique(&bom, &format!("{part},")), 6);
            assert!(order[1].split(',').any(|r| r == id) && order[3] == code);
            let d: Vec<_> = unique(&deltas, &format!("{id}\t")).split('\t').collect();
            let base = csv(unique(&old, &format!("{id},")), 6);
            assert_eq!(
                (&d[1..4], base[3], base[4]),
                (&["SMD", "Top", "Bottom"][..], "Top", d[6])
            );
            let (c, angle) = placed(&native, &id, part);
            assert_eq!(
                placed(&mirror, &id, part),
                ((-c.0, c.1), angle),
                "mirror export"
            );
            assert_eq!(angle, nm(d[7]), "trial rotation");
            let o = (nm(base[1]), nm(base[2]));
            assert_eq!(
                (c.0 - o.0, c.1 - o.1),
                (d[4].parse().unwrap(), d[5].parse().unwrap()),
                "placement change"
            );
            let mut p = Vec::new();
            for (k, net) in [(1, signal), (2, "selv_gnd")] {
                netlist(&nets, &id, k, net);
                let oldpad = pad(&orig, &id, k, net);
                let newpad = pad(&cu, &id, k, net);
                let h = if k == 1 { -half } else { half };
                let before = match d[6] {
                    "0" => (o.0 + h, o.1),
                    "90" => (o.0, o.1 + h),
                    _ => panic!(),
                };
                assert_eq!(oldpad, before, "original rotation");
                let sign = match angle {
                    0 => 1,
                    180_000_000 => -1,
                    _ => panic!(),
                };
                assert_eq!(newpad, (c.0 + sign * h, c.1), "bottom polarity");
                p.push(newpad);
            }
            let points: BTreeSet<_> = p.iter().copied().collect();
            assert_eq!(flashes(&mask, &id), points, "mask");
            assert_eq!(flashes(&paste, &id), points, "paste");
            assert!(!front.contains(&format!("%TO.P,{id},")));
            let lib: Vec<_> = library
                .lines()
                .filter(|r| r.starts_with(code))
                .map(|r| r.split('\t').collect::<Vec<_>>())
                .collect();
            assert_eq!(lib.len(), 2);
            for (idx, row) in lib.iter().enumerate() {
                assert_eq!(
                    (row[1], row[2], row[3]),
                    (part, "1", if idx == 0 { "1" } else { "2" })
                );
            }
            let dx = nm(lib[1][4]) - nm(lib[0][4]);
            let dy = nm(lib[1][5]) - nm(lib[0][5]);
            // Either sign of the library Y skew gives the same norm for horizontal target pads.
            let error = |h: i64| ((dx - h) as f64).hypot(dy as f64) / 2000.;
            let good = error(2 * half);
            let bad = error(-2 * half);
            assert!(good < bad, "library ordering");
            let dist = ((p[0].0 - j.0) as f64).hypot((p[0].1 - j.1) as f64) / 1000.;
            assert!(dist < 3000.);
            let gaps = if diode {
                let (g, b) = silk(&rear, &id, c, &masks);
                format!("{:.3}\t{:.3}", g / 1000., b / 1000.)
            } else {
                "-\t-".into()
            };
            println!("{id}\t{pin}\t{signal}\t{}\t{}\t{}\t{}\t{}\t{}\t{dist:.3}\t{good:.3}\t{bad:.3}\t{gaps}",d[6],d[7],p[0].0,p[0].1,p[1].0,p[1].1);
        }
    }
}
