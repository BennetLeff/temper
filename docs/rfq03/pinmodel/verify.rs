// Independent assembly and geometry checks for the pinned U531 review only.
use std::{
    collections::{BTreeMap as Map, BTreeSet as Set},
    fs,
};
type Point = (i64, i64);
type Pads<'a> = Map<String, Vec<&'a str>>;
fn point(row: &[&str], i: usize) -> Point {
    (row[i].parse().unwrap(), row[i + 1].parse().unwrap())
}
fn mm(a: Point, b: Point) -> f64 {
    ((a.0 - b.0) as f64).hypot((a.1 - b.1) as f64) / 1e6
}
fn distance(a: &[&str], b: &[&str]) -> f64 {
    mm(point(a, 7), point(b, 7))
}
fn nearest(pads: &Pads, pin: &str, omit: &str) -> (f64, String) {
    let u = &pads[pin];
    pads.values()
        .filter(|r| {
            r[0].starts_with('C')
                && r[0] != omit
                && r[2] == u[2]
                && r[10] == "0"
                && pads[&format!("{}.{}", r[0], if r[1] == "1" { "2" } else { "1" })][2]
                    == "selv_gnd"
        })
        .map(|r| (distance(u, r), r[0].to_string()))
        .min_by(|a, b| a.0.total_cmp(&b.0))
        .unwrap_or_else(|| panic!("missing bypass {pin}"))
}
fn stubs(pads: &Pads) {
    let text = fs::read_to_string("tracks.tsv").unwrap();
    let mut tracks = Vec::new();
    let mut vias = Set::new();
    for row in text.lines() {
        let p: Vec<_> = row.split('\t').collect();
        if p[1] == "PCB_VIA" {
            vias.insert((p[0], point(&p, 2)));
        }
        if p[1] == "PCB_TRACK" {
            tracks.push((p[0], point(&p, 2), point(&p, 4)));
        }
    }
    let via = |key: &str| {
        let r = &pads[key];
        let pos = point(r, 7);
        let links: Vec<_> = tracks
            .iter()
            .filter(|(n, a, b)| *n == r[2] && (*a == pos || *b == pos))
            .map(|(_, a, b)| if *a == pos { *b } else { *a })
            .collect();
        assert_eq!(links.len(), 1, "{key} branch");
        assert!(vias.contains(&(r[2], links[0])), "{key} via");
        links[0]
    };
    println!("pin\tcap\tnet\tpad_mm\tic_stub_mm\tcap_stub_mm\tvia_spacing_mm");
    for (a, b) in [("U21.5", "C50.1"), ("U21.2", "C50.2")] {
        let (x, y) = (via(a), via(b));
        assert_ne!(x, y);
        println!(
            "{a}\t{b}\t{}\t{:.6}\t{:.6}\t{:.6}\t{:.6}",
            pads[a][2],
            distance(&pads[a], &pads[b]),
            mm(point(&pads[a], 7), x),
            mm(point(&pads[b], 7), y),
            mm(x, y)
        );
    }
}
fn main() {
    let data = fs::read_to_string("pads.tsv").unwrap();
    let mut pads = Pads::new();
    for row in data.lines() {
        let r: Vec<_> = row.split('\t').collect();
        assert_eq!(r.len(), 11);
        assert_eq!(r[10], "0", "DNP {}", r[0]);
        assert_eq!(r[3], r[4], "Value/MPN {}", r[0]);
        if r[0].starts_with('U') {
            assert!(!matches!(r[6], "?" | "-"), "unknown role {}", r[0]);
            if r[6] == "gnd" {
                assert_eq!(r[2], "selv_gnd");
            }
        }
        assert!(pads.insert(format!("{}.{}", r[0], r[1]), r).is_none());
    }
    assert_eq!(pads.len(), 949);
    let mut changes = Set::new();
    for row in include_str!("../fieldcheck/differences.tsv")
        .lines()
        .skip(1)
    {
        let f: Vec<_> = row.split('\t').collect();
        if f[1] == f[5] {
            continue;
        }
        for part in f[0].split(',') {
            assert!(changes.insert(part));
            for pin in 1..=if part == "U21" { 5 } else { 2 } {
                assert_eq!(pads[&format!("{part}.{pin}")][3], f[5], "review MPN {part}");
            }
        }
    }
    assert_eq!(changes.len(), 25);
    for (i, (role, net)) in [
        ("out", "wdt_good"),
        ("gnd", "selv_gnd"),
        ("in", "v3v3"),
        ("in", "IL_WDI"),
        ("vcc", "v3v3"),
    ]
    .iter()
    .enumerate()
    {
        let row = &pads[&format!("U21.{}", i + 1)];
        assert_eq!((row[6], row[2]), (*role, *net), "U21 role");
    }
    assert_eq!(pads["C50.1"][5], "interlock.watchdog_bypass");
    for (r, a, b) in [
        ("R23", "V_BLOWER", "fb_12"),
        ("R24", "fb_12", "selv_gnd"),
        ("R152", "V12_FAN2", "fb"),
        ("R47", "vbias", "inn"),
    ] {
        assert_eq!(
            (pads[&format!("{r}.1")][2], pads[&format!("{r}.2")][2]),
            (a, b),
            "divider {r}"
        );
    }
    let mut supply: Set<_> = pads
        .iter()
        .filter(|(_, p)| p[6] == "vcc")
        .map(|(k, _)| k.as_str())
        .collect();
    assert_eq!(supply.len(), 52);
    let mut bypass = Set::new();
    for row in include_str!("supplies.tsv").lines() {
        let f: Vec<_> = row.split('\t').collect();
        assert!(supply.remove(f[0]), "unexpected supply {}", f[0]);
        let (d, c) = nearest(&pads, f[0], "");
        assert_eq!(c, f[2], "wrong bypass {}", f[0]);
        let cap = &pads[&format!("{c}.1")];
        assert_eq!((pads[f[0]][2], cap[2], cap[9]), (f[1], f[1], pads[f[0]][9]));
        assert!(
            d <= 5.0 && (d - f[3].parse::<f64>().unwrap()).abs() <= 0.005000001,
            "distance {}",
            f[0]
        );
        bypass.insert(f[2]);
    }
    assert!(supply.is_empty());
    assert!(changes
        .iter()
        .filter(|x| x.starts_with('C'))
        .all(|x| bypass.contains(x)));
    for (u, c, mpn) in [
        ("U1.3", "C4", "CL31A106KAHNNNE"),
        ("U2.3", "C13", "CL31A106KAHNNNE"),
        ("U51.3", "C122", "CL31A106KAHNNNE"),
        ("U16.1", "C96", "CL10A105KB8NNNC"),
    ] {
        let a = &pads[&format!("{c}.1")];
        let b = &pads[&format!("{c}.2")];
        assert_eq!(
            (a[2], a[3], b[2], a[9]),
            (pads[u][2], mpn, "selv_gnd", pads[u][9]),
            "companion {c}"
        );
        assert!(distance(&pads[u], a) <= 5.0, "companion distance {c}");
    }
    let (d, c) = nearest(&pads, "U21.5", "C50");
    assert!(c == "C66" && (d - 4.429041).abs() < 0.000001);
    stubs(&pads);
}
