// Bench 1 only. Distinguish an installed circuit item from a placement operation.
mod cam;
mod locator;
mod webs;
use cam::Hole;
use std::collections::{BTreeMap as Map, BTreeSet as Set};
use std::fmt::Write;
use std::fs::{read_to_string, write};
type Point = (i64, i64);
fn num(a: &str) -> i64 {
    a.parse().unwrap()
}
fn mm(n: i64) -> f64 {
    n as f64 / 1e6
}
fn read(name: &str) -> String {
    read_to_string(name).unwrap_or_else(|e| panic!("{name}: {e}"))
}
fn table(s: &str) -> impl Iterator<Item = Vec<&str>> {
    s.lines().map(|l| l.split('\t').collect())
}
fn csv(row: &[&str]) -> String {
    row.iter()
        .map(|x| {
            if x.contains([',', '"', '\n']) {
                format!("\"{}\"", x.replace('"', "\"\""))
            } else {
                x.to_string()
            }
        })
        .collect::<Vec<_>>()
        .join(",")
        + "\n"
}
fn check_pos(name: &str, expected: Set<String>) {
    let file = read(name);
    let mut lines = file.lines();
    assert_eq!(lines.next(), Some("Ref,Val,Package,PosX,PosY,Rot,Side"));
    let mut absent = expected;
    for line in lines {
        assert!(absent.remove(line), "unexpected placement {line}");
    }
    assert!(absent.is_empty(), "missing placement {:?}", absent.first());
}
fn main() {
    let args: Vec<_> = std::env::args().collect();
    let source = read("new.tsv");
    let xml = read("xml-pins.tsv");
    let makers = read("makers.tsv");
    let geometry = read(&args[1]);
    let mut by_mp = Map::new();
    for row in table(&makers) {
        assert!(by_mp.insert(row[1], row[0]).is_none());
    }
    let mut parts = Map::new();
    for row in table(&source) {
        assert!(parts.insert(row[0], (row[1], row[2], row[3])).is_none());
    }
    assert_eq!((parts.len(), by_mp.len()), (511, 112));
    assert_eq!(
        parts.values().map(|x| x.0).collect::<Set<_>>(),
        by_mp.keys().copied().collect()
    );
    let mut nets = Map::new();
    for p in table(&xml) {
        assert!(nets.insert(p[0], p[1]).is_none());
    }
    assert_eq!(nets.len(), 1514);
    let mut seen = Set::new();
    let mut pins = Map::new();
    let mut fronts = vec![];
    let mut plated = vec![];
    let mut bare = vec![];
    let mut via_sizes = Map::new();
    let mut narrow = Set::new();
    let mut smallest = i64::MAX;
    let mut audit=String::from("Ref,Pin,Net,Center X mm,Center Y down mm,Local width mm,Local height mm,Drill X mm,Drill Y mm,Rotation deg,Kind\n");
    let mut holes=String::from("Ref,Pin,Class,X mm,Y down mm,Land X mm,Land Y mm,Drill X mm,Drill Y mm,Nominal ring mm,Net\n");
    let mut bounds = Map::new();
    for p in table(&geometry) {
        match p[0] {
            "f" => (),
            "v" => {
                let (x, y, d, w) = (num(p[1]), num(p[2]), num(p[3]), num(p[4]));
                plated.push(Hole::round(true, d, (x, y)));
                *via_sizes.entry((d, w)).or_insert(0) += 1;
                writeln!(
                    holes,
                    "VIA,,PTH,{:.6},{:.6},{2:.4},{2:.4},{3:.4},{3:.4},{4:.4},{5}",
                    mm(x),
                    mm(y),
                    mm(w),
                    mm(d),
                    mm((w - d) / 2),
                    p[5]
                )
                .unwrap();
            }
            "t" => smallest = smallest.min(num(p[2])),
            "p" => {
                let (r, pin, net) = (p[1], p[2], p[10]);
                let (x, y, w, h, dx, dy) = (
                    num(p[3]),
                    num(p[4]),
                    num(p[5]),
                    num(p[6]),
                    num(p[7]),
                    num(p[8]),
                );
                let point = (x, y);
                assert_eq!((p[14], p[15]), ("0", "0"));
                if !pin.is_empty() && !net.is_empty() {
                    let key = format!("{r}.{pin}");
                    if !r.starts_with("TP") {
                        assert_eq!(
                            nets.get(key.as_str()),
                            Some(&net),
                            "board/XML mismatch at {key}"
                        );
                        seen.insert(key.clone());
                    }
                    if let Some(prior) = pins.insert(key, net) {
                        assert_eq!(net, prior);
                    }
                }
                if p[13] == "True" {
                    fronts.push((r, point));
                }
                let b = bounds.entry(r).or_insert([x, x, y, y]);
                b[0] = x.min(b[0]);
                b[1] = x.max(b[1]);
                b[2] = y.min(b[2]);
                b[3] = y.max(b[3]);
                let kind = match p[11] {
                    "0" => "PTH",
                    "3" => "NPTH",
                    "1" if pin.is_empty() => "Paste",
                    "1" => "SMD",
                    "2" => "Contact",
                    _ => panic!("{p:?}"),
                };
                writeln!(
                    audit,
                    "{r},{pin},{net},{:.6},{:.6},{:.4},{:.4},{:.4},{:.4},{},{kind}",
                    mm(x),
                    mm(y),
                    mm(w),
                    mm(h),
                    mm(dx),
                    mm(dy),
                    p[9]
                )
                .unwrap();
                if dx > 0 {
                    let hole = if dx == dy {
                        Hole::round(false, dx, point)
                    } else {
                        assert_eq!((r, dx, dy, p[9]), ("F1", 1200000, 2500000, "0.0"));
                        Hole::slot(point)
                    };
                    let ring = if kind == "PTH" {
                        plated.push(hole);
                        let ring = (w - dx).min(h - dy) / 2;
                        if ring < 254000 {
                            assert_eq!((r, ring), ("J11", 240000));
                            narrow.insert(pin);
                        }
                        format!("{:.4}", mm(ring))
                    } else {
                        assert_eq!(kind, "NPTH");
                        bare.push(hole);
                        String::new()
                    };
                    writeln!(
                        holes,
                        "{r},{pin},{kind},{:.6},{:.6},{:.4},{:.4},{:.4},{:.4},{ring},{net}",
                        mm(x),
                        mm(y),
                        mm(w),
                        mm(h),
                        mm(dx),
                        mm(dy)
                    )
                    .unwrap();
                }
            }
            _ => panic!("unexpected IO record"),
        }
    }
    assert_eq!((seen.len(), pins.len()), (1502, 1549));
    for key in nets.keys().filter(|k| !seen.contains(**k)) {
        assert!(key.starts_with("K1.") || key.starts_with("K2."));
    }
    for (r,expected) in [
        ("J11","j11_window selv_gnd j11_hold_a j11_fire_a j11_hold_b j11_fire_b selv_gnd sense_ct sense_a sense_b sense_bus selv_gnd"),
        ("J12","field_24 sink_a nc_a field_24 field_ret field_24 sink_b nc_b"),
        ("U88","leg_a-driver_dis selv_gnd leg_b-driver_dis ct_trip_n v3v3 ct_active"),
        ("U89","power_ok v3v3 ct_spent selv_gnd ct_clean ct_trip_n v3v3 v3v3"),
        ("R204","ct_trial_src ct_trial_in"),("U95","io_unused_5 ct_trial_in selv_gnd ct_trial v3v3"),
        ("C208","ct_trial_in selv_gnd"),("TP55","ct_trial"),("PS2","tco_l n_filt n_ls v24_raw"),
        ("Q10","fet_g_a field_ret sink_a"),("Q11","fet_g_b field_ret sink_b"),
        ("J13","bridge_feed"),("J14","l_filt")]{
        for (i,n) in expected.split_whitespace().enumerate(){assert_eq!(pins[&format!("{r}.{}",i+1)],n);}
    }
    assert_eq!(pins["J4.1"], "bias_good");
    assert_eq!(pins["U87.4"], "ct_active");
    for (key, net) in [
        ("J7.1", "rect_p"),
        ("J8.1", "bus_p"),
        ("J9.1", "rect_n"),
        ("J10.1", "hv_ret"),
        ("PS1.1", "l_filt"),
        ("J3.1", "l_filt"),
        ("BR1.2", "bridge_feed"),
        ("BR1.3", "n_filt"),
        ("R176.1", "obs_3v3"),
        ("R183.1", "obs_3v3"),
        ("U71.14", "obs_diag_n"),
        ("R194.1", "ct_active"),
        ("R195.1", "open_a_n"),
        ("R196.1", "open_b_n"),
        ("R197.1", "obs_bus_present"),
        ("R194.2", "sense_ct"),
        ("R195.2", "sense_a"),
        ("R196.2", "sense_b"),
        ("R197.2", "sense_bus"),
        ("R203.1", "ct_active"),
        ("R203.2", "ct_trial_src"),
    ] {
        assert_eq!(pins[key], net, "external box endpoint {key}");
    }
    for i in 194..=197 {
        assert_eq!(parts[format!("R{i}").as_str()].2, "10kohm");
    }
    assert_eq!(pins.values().filter(|&&x| x == "ct_trial").count(), 2);
    assert_eq!(
        via_sizes,
        Map::from([
            ((300000, 600000), 928),
            ((300000, 850000), 180),
            ((800000, 1600000), 10)
        ])
    );
    assert_eq!(
        (plated.len(), bare.len(), narrow.len(), smallest),
        (1287, 20, 12, 200000)
    );
    cam::drills("PTH", plated, "Plated");
    cam::drills("NPTH", bare, "NonPlated");
    cam::layers();
    webs::check(&geometry);
    cam::stencil(fronts);
    locator::draw(&geometry, &pins);
    write("assembly/Pad-map.csv", audit).unwrap();
    write("Drills.csv", holes).unwrap();
    let mut groups = Map::new();
    let mut cpl = String::from("Designator,Mid X,Mid Y,Layer,Rotation\n");
    let mut all = Set::new();
    let mut auto = Set::new();
    let mut review = Set::new();
    let mut board = Set::new();
    let mut features = 0;
    let mut locator = String::from(
        "Ref,Side,Anchor X mm,Anchor Y down mm,KiCad rotation,Value or net,Footprint,Disposition\n",
    );
    for f in table(&geometry).filter(|x| x[0] == "f") {
        let r = f[1];
        let (x, y) = (num(f[4]), num(f[5]));
        let angle = f[6].parse::<f64>().unwrap();
        let side = if f[7] == "True" { "Bottom" } else { "Top" };
        let process = if f[9] == "True" {
            assert_eq!(f[10], "True");
            features += 1;
            "BOARD ONLY"
        } else {
            assert!(board.insert(r));
            let (mp, fp, _) = parts[r];
            assert_eq!((mp, fp, f[7], f[10]), (f[2], f[3], "False", "False"), "{r}");
            if fp.ends_with("ReviewOnly") {
                review.insert(r);
            }
            if f[8] == "True" {
                assert_eq!(r, "C208");
                "DNP"
            } else {
                let package = fp.split_once(':').unwrap().1;
                let native = format!(
                    r#""{r}","{mp}","{package}",{:.6},{:.6},{angle:.6},top"#,
                    mm(x),
                    -mm(y)
                );
                assert!(all.insert(native.clone()));
                match (f[11], mp) {
                    ("2", _) => {
                        assert!(auto.insert(native));
                        let [l, h, t, b] = bounds[r];
                        if r == "T1" {
                            assert_eq!((mp, x, y), ("CST3015-100ED", 135000000, 110000000));
                        } else {
                            assert_eq!((l + h, t + b), (2 * x, 2 * y), "review origin {r}");
                        }
                        writeln!(
                            cpl,
                            "{r},{:.6}mm,{:.6}mm,Top,{:.0}",
                            mm(x),
                            -mm(y),
                            angle.rem_euclid(360.)
                        )
                        .unwrap();
                        "SMT"
                    }
                    ("1", "74650074") => "THR",
                    ("1", "KLDR025.TXP") => "CARTRIDGE",
                    ("1", _) => "THT",
                    _ => panic!("unknown process {r}"),
                }
            }
        };
        locator += &csv(&[
            r,
            side,
            &format!("{:.6}", mm(x)),
            &format!("{:.6}", mm(y)),
            f[6],
            f[2],
            f[3],
            process,
        ]);
        if process != "BOARD ONLY" {
            groups
                .entry((process, parts[r]))
                .or_insert_with(Vec::new)
                .push(r);
        }
    }
    assert_eq!(
        (board.len(), features, all.len(), auto.len(), review.len()),
        (509, 57, 508, 461, 20)
    );
    check_pos("native.csv", all);
    check_pos("smd.csv", auto);
    for k in ["K1", "K2"] {
        assert!(!board.contains(k));
        groups.entry(("EXTERNAL", parts[k])).or_default().push(k);
    }
    assert_eq!(parts["U88"].0, "SN74LVC1G10DBVR");
    assert_eq!(parts["R204"].0, "0603WAF0000T5E");
    let mut master = String::from(
        "Process,Manufacturer,MPN,Value,Designator,Count per circuit,Fit on PCB,Footprint\n",
    );
    let mut bom = String::from(
        "Comment,Designator,Footprint,LCSC Part #,Manufacturer Part Number,Manufacturer,Quantity\n",
    );
    let mut counts = Map::new();
    for ((step, (mp, fp, value)), refs) in groups {
        let list = refs.join(",");
        let count = refs.len().to_string();
        let maker = by_mp[mp];
        *counts.entry(step).or_insert(0) += refs.len();
        let fit = if matches!(step, "DNP" | "EXTERNAL") {
            "0"
        } else {
            &count
        };
        master += &csv(&[step, maker, mp, value, &list, &count, fit, fp]);
        if step == "SMT" {
            bom += &csv(&[
                mp,
                &list,
                fp.split_once(':').unwrap().1,
                "",
                mp,
                maker,
                &count,
            ]);
        }
    }
    assert_eq!(
        counts,
        Map::from([
            ("CARTRIDGE", 1),
            ("DNP", 1),
            ("EXTERNAL", 2),
            ("SMT", 461),
            ("THR", 8),
            ("THT", 38)
        ])
    );
    write("assembly/Inventory.csv", master).unwrap();
    write("assembly/SMT-BOM.csv", bom).unwrap();
    write("assembly/SMT-CPL.csv", cpl).unwrap();
    write("assembly/Locator.csv", locator).unwrap();
    println!(
        "511 circuit refs, 1502 on-board XML pins, 47 probe nets, 12 off-board pins. {counts:?}"
    );
    println!("11 fabrication files, 1287 PTH including 4 slots, 20 NPTH. 1392 paste flashes. 12 J11 rings below 0.254 mm.");
    println!("ReviewOnly {review:?}");
}
