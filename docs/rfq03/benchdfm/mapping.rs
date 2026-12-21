// Frozen JLC lookup evidence -> full inventory and a matched, stock-screened
// BOM/CPL pair. No nearest-MPN or substring assignment is permitted.
use std::collections::{BTreeMap as Map, BTreeSet as Set};
use std::fmt::Write;
use std::fs::{read_to_string as read, write};
fn parse(line: &str) -> Vec<String> {
    // Parent CSV has neither multi-line records nor embedded quotes in fields.
    let mut fields = vec![String::new()];
    let mut quoted = false;
    for ch in line.chars() {
        match ch {
            '"' => quoted = !quoted,
            ',' if !quoted => fields.push(String::new()),
            c => fields.last_mut().unwrap().push(c),
        }
    }
    assert!(!quoted);
    fields
}
fn csv(fields: &[&str]) -> String {
    fields
        .iter()
        .map(|f| {
            if f.contains(',') {
                format!("\"{f}\"")
            } else {
                f.to_string()
            }
        })
        .collect::<Vec<_>>()
        .join(",")
        + "\n"
}
fn package(fp: &str) -> &'static str {
    match fp {
        "R_0603_1608Metric" | "C_0603_1608Metric" => "0603",
        "R_1206_3216Metric" | "C_1206_3216Metric" => "1206",
        "C_0805_2012Metric" => "0805",
        "C_0402_1005Metric" => "0402",
        "C_1210_3225Metric" => "1210",
        "R_2512_6332Metric" | "R_Shunt_Vishay_WSK2512_6332Metric_T2.21mm" => "2512",
        "D_SOD-123" => "SOD-123",
        "D_SOD-123F" => "SOD-123F",
        "D_SOD-128" => "SOD-128",
        "D_SMB" => "DO-214AA",
        "SOT-23" => "SOT-23|SOT-23-3",
        "SOT-23-5" => "SOT-23-5",
        "SOT-23-6" => "SOT-23-6",
        "CP_Elec_6.3x5.9" => "SMD,D6.3xL6mm",
        "Fuse_Littelfuse-NANO2-451_453" => "2410",
        "SOIC-8_7.5x5.85mm_P1.27mm" => "SOIC-8-300mil",
        "SOIC16W_DW0016B_HV" => "SOIC-16-300mil",
        "SOIC-14_3.9x8.7mm_P1.27mm" => "SOIC-14",
        "SSOP-8_2.95x2.8mm_P0.65mm" => "MSOP-8",
        "Texas_RGW0020A_VQFN-20-1EP_5x5mm_P0.65mm_EP3.15x3.15mm" => "VQFN-20-EP(5x5)",
        "DWE0016A_Isolation_ReviewOnly" => "SOIC-16",
        "VOL628A_LSOP4_ReviewOnly" => "SOP-4",
        _ => panic!("unreviewed package {fp}"),
    }
}
// Project the reviewed positive flash-only stencil onto the partial SMT run.
// Keep tool selections even when they occur in a suppressed component group.
fn stencil(ready: &Set<String>) {
    let geo = read("geo").unwrap();
    let mut expected = vec![];
    for line in geo.lines().filter(|l| l.starts_with("p\t")) {
        let p: Vec<_> = line.split('\t').collect();
        if p[13] == "True" && ready.contains(p[1]) {
            expected.push((
                p[1],
                p[3].parse::<i64>().unwrap(),
                p[4].parse::<i64>().unwrap(),
            ));
        }
    }
    let raw = read("assembly/Top-review.gtp").unwrap();
    let mut out = String::new();
    let mut selected = None;
    let mut flashed = vec![];
    let mut omitted = 0;
    for line in raw.lines() {
        if let Some(r) = line.strip_prefix("%TO.C,") {
            assert!(selected.is_none());
            selected = Some(r.strip_suffix("*%").unwrap());
        }
        let skip = selected.is_some_and(|r| !ready.contains(r));
        assert!(!line.ends_with("D01*") && !line.ends_with("D02*") && line != "G36*");
        if let Some(xy) = line.strip_suffix("D03*") {
            let owner = selected.expect("missing paste owner");
            if skip {
                omitted += 1;
                continue;
            }
            let (x, y) = xy.strip_prefix('X').unwrap().split_once('Y').unwrap();
            flashed.push((owner, x.parse::<i64>().unwrap(), -y.parse::<i64>().unwrap()));
        }
        if line == "%TD*%" {
            selected = None;
        }
        if !skip || line.starts_with('D') {
            writeln!(out, "{line}").unwrap();
        }
    }
    assert!(selected.is_none() && out.ends_with("M02*\n"));
    expected.sort_unstable();
    flashed.sort_unstable();
    assert_eq!(flashed.len() + omitted, 1392);
    assert!(flashed == expected, "partial paste mismatch");
    assert_eq!(
        flashed.iter().map(|x| x.0).collect::<Set<_>>(),
        ready.iter().map(String::as_str).collect()
    );
    println!(
        "Partial stencil: {} flashes, {omitted} suppressed",
        flashed.len()
    );
    write("JLC5-review.gtp", out).unwrap();
}
fn main() {
    let snapshot = read("catalog.tsv").unwrap();
    let mut by_mp = Map::new();
    let mut codes = Set::new();
    for l in snapshot.lines().skip(1) {
        let a: Vec<_> = l.split('\t').collect();
        assert_eq!(a.len(), 8);
        if a[1] != "-" {
            assert!(a[1].starts_with('C') && a[1][1..].parse::<u64>().unwrap() > 0);
            assert!(codes.insert(a[1]), "reused code");
        }
        assert!(by_mp.insert(a[0], a).is_none());
    }
    let mut all = Set::new();
    let mut ready = Set::new();
    let mut audit=String::from("MPN\tMaker\tRef\tPer_board\tFive_boards\tCode_or_candidate\tStock\tDisposition\tShort_5_before_attrition\n");
    let mut bom = String::from("Comment,Designator,Footprint,LCSC Part #\n");
    let mut mapped = bom.clone();
    let mut exceptions = String::from("MPN,Manufacturer,Designator,Per PCB,For five,Disposition\n");
    let mut groups = Map::<&str, (usize, usize)>::new();
    for l in read("assembly/SMT-BOM.csv").unwrap().lines().skip(1) {
        let b = parse(l);
        assert_eq!(b.len(), 7);
        let (mp, refs, fp, maker) = (b[0].as_str(), b[1].as_str(), b[2].as_str(), b[5].as_str());
        assert_eq!(mp, b[4]);
        assert!(b[3].is_empty());
        let qty = b[6].parse::<usize>().unwrap();
        assert_eq!(qty, refs.split(',').count());
        let need = qty * 5;
        let a = by_mp.remove(mp).unwrap();
        let stock = if a[5] == "-" {
            0
        } else {
            a[5].parse().unwrap()
        };
        let mut code = a[1];
        let status = if code == "-" {
            assert!(matches!(
                mp,
                "CST3015-100ED" | "GRM31A5C3A102JW01D" | "RC2010FR-073K3L" | "UCC21550BDWKR"
            ));
            code = "";
            "NO_EXACT_RESULT"
        } else if mp == "R24C2T25/R-R" {
            assert_eq!(
                (code, a[2], a[3], a[4]),
                ("C9900245652", mp, "JLCPCB Assembly", "SMD-36P")
            );
            code = "";
            "VERIFY_RECOM"
        } else {
            if mp == "MMBT3904" {
                assert_eq!((a[2], code), ("MMBT3904(RANGE:100-300)", "C20526"));
            } else {
                assert_eq!(a[2], mp, "MPN mismatch {mp}");
            }
            assert!(
                a[3].eq_ignore_ascii_case(maker)
                    || matches!(
                        (maker, a[3]),
                        ("Murata", "Murata Electronics")
                            | ("Semtech", "ST(Semtech)")
                            | ("Vishay Dale" | "Vishay", "Vishay Intertech")
                            | ("Alpha & Omega Semiconductor", "Alpha & Omega Semicon")
                    ),
                "maker mismatch {mp}"
            );
            assert!(
                package(fp).split('|').any(|p| p == a[4]),
                "package mismatch {mp}"
            );
            if stock == 0 {
                "NO_STOCK"
            } else if stock < qty {
                "SHORT_ONE"
            } else if stock < need {
                "SHORT_FIVE"
            } else {
                "STOCK_5"
            }
        };
        let key = groups.entry(status).or_default();
        key.0 += 1;
        key.1 += qty;
        let record = csv(&[mp, refs, fp, code]);
        mapped.push_str(&record);
        if status == "STOCK_5" {
            bom.push_str(&record);
        } else {
            exceptions += &csv(&[mp, maker, refs, &qty.to_string(), &need.to_string(), status]);
        }
        for r in refs.split(',') {
            assert!(all.insert(r.to_string()));
            if status == "STOCK_5" {
                ready.insert(r.to_string());
            }
        }
        let deficit = if code.is_empty() {
            need
        } else {
            need.saturating_sub(stock)
        };
        writeln!(
            audit,
            "{mp}\t{maker}\t{refs}\t{qty}\t{need}\t{}\t{}\t{status}\t{deficit}",
            a[1], a[5]
        )
        .unwrap();
    }
    assert!(by_mp.is_empty());
    assert_eq!(all.len(), 461);
    assert!(ready.contains("R204") && ready.contains("U88") && !all.contains("C208"));
    stencil(&ready);
    let mut cpl = String::new();
    for (i, l) in read("assembly/SMT-CPL.csv").unwrap().lines().enumerate() {
        if i == 0 {
            assert_eq!(l, "Designator,Mid X,Mid Y,Layer,Rotation");
            writeln!(cpl, "{l}").unwrap();
            continue;
        }
        let id = l.split(',').next().unwrap();
        assert!(all.remove(id), "missing or duplicate placement {id}");
        if ready.remove(id) {
            writeln!(cpl, "{l}").unwrap();
        }
    }
    assert!(all.is_empty() && ready.is_empty());
    println!("{groups:?}");
    write("Mapping.tsv", audit).unwrap();
    write("External.csv", exceptions).unwrap();
    write("Full-review-BOM.csv", mapped).unwrap();
    write("JLC5-BOM.csv", bom).unwrap();
    write("JLC5-CPL.csv", cpl).unwrap();
}
