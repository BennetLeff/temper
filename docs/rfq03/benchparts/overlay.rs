//! Derive the entire internal candidate from the pinned U876 packet and
//! independently resolved Atopile list. Never create a partial assembly job.
use std::{
    collections::{BTreeMap as Map, BTreeSet as Set},
    fmt::Write,
    fs::{read_to_string as read, write},
};
#[allow(dead_code)]
mod parent {
    include!("../benchdfm/mapping.rs");
    pub fn row(s: &str) -> Vec<String> {
        parse(s)
    }
    pub fn line(a: &[&str]) -> String {
        csv(a)
    }
}
use parent::{line, row};
mod inspect;
mod response;

struct Change {
    ids: &'static str,
    old: &'static str,
    old_code: &'static str,
    new: &'static str,
    maker: &'static str,
    code: &'static str,
    value: &'static str,
    package: &'static str,
}
const ECO: [Change; 3] = [
    Change {
        ids: "C126,C127,C128,C129",
        old: "6SVPC220M",
        old_code: "C2162098",
        new: "16SVPK220M",
        maker: "Panasonic",
        code: "C542293",
        value: "220uF",
        package: "SMD,D6.3xL6mm",
    },
    Change {
        ids: "C12,C13,C19,C20",
        old: "GRM31A5C3A102JW01D",
        old_code: "",
        new: "CC1206JKNPOCBN102",
        maker: "Yageo",
        code: "C113872",
        value: "-",
        package: "1206",
    },
    Change {
        ids: "R175,R182,R187",
        old: "RC2010FR-073K3L",
        old_code: "",
        new: "AC2010FK-073K3L",
        maker: "Yageo",
        code: "C230632",
        value: "3.3kohm",
        package: "2010",
    },
];
fn get(f: &str) -> String {
    read(f).unwrap_or_else(|_| panic!("missing {f}"))
}
fn source() -> Map<String, Vec<String>> {
    let old = get("previous.tsv");
    let new = get("resolved.tsv");
    let mut parts = Map::new();
    let mut count = 0;
    assert_eq!(old.lines().count(), 511);
    assert_eq!(new.lines().count(), 511);
    for (a, b) in old.lines().zip(new.lines()) {
        let mut expect: Vec<_> = a.split('\t').map(str::to_string).collect();
        let id = expect[0].clone();
        if let Some(e) = ECO.iter().find(|e| e.ids.split(',').any(|v| v == id)) {
            assert_eq!(expect[1], e.old);
            expect[1] = e.new.into();
            expect[3] = e.value.into();
            count += 1;
        }
        assert_eq!(expect.join("\t"), b, "source {id}");
        assert!(parts.insert(id, expect).is_none());
    }
    assert_eq!(count, 11);
    for id in ["C42", "C43"] {
        assert_eq!(parts[id][1], "GRM31C5C1H104JA01L");
        assert_eq!(parts[id][3], "100nF");
    }
    parts
}
fn records(file: &str) -> Map<String, Vec<String>> {
    let mut m = Map::new();
    for l in get(file).lines().skip(1) {
        let f: Vec<_> = l.split('\t').map(str::to_string).collect();
        assert!(m.insert(f[0].clone(), f).is_none());
    }
    m
}
fn main() {
    let parts = source();
    let mut inventory = String::new();
    let mut makers = Map::new();
    let mut all = Set::new();
    for (i, l) in get("prior/Full-inventory.csv").lines().enumerate() {
        if i == 0 {
            writeln!(inventory, "{l}").unwrap();
            continue;
        }
        let mut f = row(l);
        if let Some(e) = ECO.iter().find(|e| e.old == f[2]) {
            assert_eq!(f[4], e.ids);
            f[1] = e.maker.into();
            f[2] = e.new.into();
            f[3] = e.value.into();
        }
        for id in f[4].split(',') {
            let p = &parts[id];
            assert_eq!(
                (&p[1], &p[2], &p[3]),
                (&f[2], &f[7], &f[3]),
                "inventory {id}"
            );
            assert!(all.insert(id.to_owned()));
        }
        if f[0] == "SMT" {
            assert!(makers.insert(f[2].clone(), f[1].clone()).is_none());
        }
        inventory += &line(&f.iter().map(|s| s.as_str()).collect::<Vec<_>>());
    }
    assert_eq!(all.len(), 511);
    write("Full-inventory.csv", inventory).unwrap();
    let mut stocks = records("JLC.tsv");
    let mut dist = records("Mouser.tsv");
    let mut bom = String::new();
    let mut supply=String::from("MPN\tCode\tPer_board\tFive_min\tAvailable\tShortfall_before_attrition\tObserved_UTC\tDisposition\n");
    let mut req=String::from("Manufacturer,Manufacturer Part Number,LCSC Part #,Per board,Five minimum,References,Alternate source,Order code,Seen units,Disposition\n");
    let mut assigned = Map::new();
    let (mut exceptions, mut needed, mut blanks, mut cover) = (0, 0, 0, 0);
    for (i, l) in get("prior/Full-BOM.csv").lines().enumerate() {
        if i == 0 {
            writeln!(bom, "{l}").unwrap();
            continue;
        }
        let mut f = row(l);
        if let Some(e) = ECO.iter().find(|e| e.old == f[0]) {
            assert_eq!(f[1], e.ids);
            assert_eq!(f[3], e.old_code);
            f[0] = e.new.into();
            f[3] = e.code.into();
            let s = &stocks[e.code];
            assert_eq!(s[2], e.maker.to_uppercase(), "maker {}", e.code);
            assert_eq!(s[3], e.package);
            assert_eq!(s[5], "live");
        }
        let (mp, refs, fp, code) = (&*f[0], &*f[1], &*f[2], &*f[3]);
        let maker = makers.remove(mp).unwrap();
        for id in refs.split(',') {
            assert_eq!(parts[id][1], mp);
            assert!(parts[id][2].ends_with(&format!(":{fp}")));
            assert!(assigned
                .insert(id.to_string(), (mp.to_string(), code.to_string()))
                .is_none());
        }
        let k = refs.split(',').count();
        let n = k * 5;
        let (stock, gap, at, status) = if code.is_empty() {
            assert!(
                matches!(mp, "CST3015-100ED" | "R24C2T25/R-R" | "UCC21550BDWKR"),
                "blank code {mp}"
            );
            blanks += 1;
            (
                "-".to_string(),
                "-".to_string(),
                "-".to_string(),
                "UNASSIGNED",
            )
        } else {
            let s = stocks.remove(code).expect("unverified code");
            assert_eq!(
                s[1],
                if code == "C20526" {
                    "MMBT3904(RANGE:100-300)"
                } else {
                    mp
                },
                "catalog {code}"
            );
            let qty = s[4].parse::<usize>().unwrap();
            (
                s[4].clone(),
                n.saturating_sub(qty).to_string(),
                s[6].clone(),
                if qty < n { "SOURCE" } else { "RECHECK" },
            )
        };
        writeln!(
            supply,
            "{mp}\t{code}\t{k}\t{n}\t{stock}\t{gap}\t{at}\t{status}"
        )
        .unwrap();
        if status != "RECHECK" {
            exceptions += 1;
            needed += k;
            let (supplier, order, qty, decision) = if mp == "CST3015-100ED" {
                (
                    "Coilcraft",
                    mp.to_string(),
                    "-".to_owned(),
                    "Confirm quantity and packing for exact 1 to 100 device",
                )
            } else {
                let s = dist.remove(mp).expect("external evidence");
                let ok = s[3].parse::<usize>().unwrap() >= n;
                if ok {
                    cover += 1;
                }
                (
                    "Mouser",
                    s[2].clone(),
                    s[3].clone(),
                    if ok {
                        "Confirm allocation and JLC acceptance before single build"
                    } else {
                        "No confirmed stock. Obtain manufacturer allocation or lead time"
                    },
                )
            };
            req += &line(&[
                &maker,
                mp,
                code,
                &k.to_string(),
                &n.to_string(),
                refs,
                supplier,
                &order,
                &qty,
                decision,
            ]);
        }
        bom += &line(&[mp, refs, fp, code]);
    }
    assert!(stocks.is_empty() && dist.is_empty() && makers.is_empty());
    assert_eq!(
        (exceptions, needed, blanks, cover),
        (8, 25, 3, 6),
        "source coverage changed"
    );
    assert_eq!((bom.lines().count(), assigned.len()), (90, 461));
    write("Full-BOM.csv", bom).unwrap();
    write("Supply.tsv", supply).unwrap();
    write("Sourcing-8.csv", req).unwrap();
    inspect::review(assigned);
    response::screen();
    println!("511 records, 11 changes, 461 SMT, 86/89 codes, eight exceptions (25 placements), six external leads");
}
