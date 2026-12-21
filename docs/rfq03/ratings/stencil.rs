//! Only the pinned KiCad 10 positive 4.6 metric paste export, not general Gerber.
use super::{eq, read, write, Design, Map, Set, Write};
use std::f64::consts::PI;

pub fn check(b: &Design) {
    let g = read("Top-review.gtp").unwrap();
    for p in [
        "%FSLAX46Y46*%",
        "%MOMM*%",
        "%TF.FileFunction,Paste,Top*%",
        "%ADD20C,3.100000*%",
    ] {
        assert!(g.lines().any(|l| l == p));
    }
    let mut holes = Map::new();
    for id in "U36 R5 D6 D7 D8 D9 C126 C127 C128 C129 J2 J5 J7 J8 J9 J10 J13 J14".split_whitespace()
    {
        let mut pads = Map::new();
        for p in b.pads[id]
            .iter()
            .filter(|p| matches!(p.kind.as_str(), "SMD" | "Paste"))
        {
            let (w, h) = if id == "R5" {
                (p.size[1], p.size[0])
            } else {
                (p.size[0], p.size[1])
            };
            let key = format!("X{:.0}Y{:.0}D03*", p.x * 1e6, -p.y * 1e6);
            assert!(pads.insert(key, (w, h)).is_none());
        }
        holes.insert(id, pads);
    }
    let mut aps = Map::new();
    let (mut code, mut owner) = ("", "");
    let mut table =
        String::from("Ref\tFlash\tWidth_mm\tHeight_mm\tCorner_or_radius_mm\tArea_mm2\n");
    let mut seen = Set::new();
    for l in g.lines() {
        if let Some(v) = l.strip_prefix("%ADD").and_then(|l| l.strip_suffix("*%")) {
            if let Some((id, fields)) = v.split_once("RoundRect,") {
                let a: Vec<f64> = fields.split('X').map(|f| f.parse().unwrap()).collect();
                assert_eq!(a.len(), 10);
                assert_eq!(a[9], 0.);
                let r = a[0];
                let w = 2. * (a[1].abs() + r);
                let h = 2. * (a[2].abs() + r);
                aps.insert(id, (w, h, r, w * h - (4. - PI) * r * r));
            }
            if v == "20C,3.100000" {
                aps.insert("20", (3.1, 3.1, 1.55, PI * 1.55 * 1.55));
            }
        } else if let Some(n) = l.strip_prefix("%TO.C,").and_then(|s| s.strip_suffix("*%")) {
            owner = n
        } else if l == "%TD*%" {
            owner = "";
        } else if let Some(n) = l.strip_prefix('D').and_then(|s| s.strip_suffix('*')) {
            code = n
        } else if l.ends_with("D03*") {
            if let Some(pads) = holes.get_mut(owner) {
                let (w, h, r, area) = aps[code];
                let (mw, mh) = pads
                    .remove(l)
                    .unwrap_or_else(|| panic!("paste position {owner}"));
                eq(w, mw, "paste width");
                eq(h, mh, "paste height");
                if owner.starts_with('J') {
                    assert_eq!(code, "20");
                }
                if owner.starts_with('D') {
                    eq(r, 0.25, "diode paste radius");
                }
                assert!(seen.insert((owner, l)));
                writeln!(table, "{owner}\t{l}\t{w:.4}\t{h:.4}\t{r:.4}\t{area:.5}").unwrap();
            }
        }
    }
    assert!(holes.values().all(|pads| pads.is_empty()));
    assert_eq!(seen.len(), 56);
    write("Apertures.tsv", table).unwrap();
}
