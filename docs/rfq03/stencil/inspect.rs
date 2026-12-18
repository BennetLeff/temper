//! Compare KiCad's native pad collisions to actual Excellon hits and X2 flashes.
//! All decisions use integer nm. A tangent counts as contact.
use std::{
    collections::{BTreeMap, BTreeSet},
    fs,
};
type Point = (i64, i64);
#[derive(Clone, Copy, Debug, Eq, PartialEq, Ord, PartialOrd)]
struct Shape {
    at: Point,
    w: i64,
    h: i64,
    r: i64,
}
impl Shape {
    // Twice the distance from center to rectangular core, squared.
    fn distance2(self, p: Point) -> i64 {
        let axis = |a: i64, b: i64, width: i64| (2 * (a - b).abs() - width + 2 * self.r).max(0);
        axis(p.0, self.at.0, self.w).pow(2) + axis(p.1, self.at.1, self.h).pow(2)
    }
    fn touches(self, p: Point, diameter: i64) -> bool {
        self.distance2(p) <= (2 * self.r + diameter).pow(2)
    }
    fn expanded(self, delta: i64) -> Self {
        Self {
            w: self.w + 2 * delta,
            h: self.h + 2 * delta,
            r: self.r + delta,
            ..self
        }
    }
}
fn near(a: Point, b: Point) -> bool {
    (a.0 - b.0).abs() <= 500 && (a.1 - b.1).abs() <= 500
}
fn shape(row: &[&str], start: usize) -> Shape {
    let n = |i: usize| row[start + i].parse().unwrap();
    let s = Shape {
        at: (n(0), n(1)),
        w: n(2),
        h: n(3),
        r: n(4),
    };
    assert!(s.r >= 0 && s.w.min(s.h) > 0 && s.w.min(s.h) >= 2 * s.r);
    s
}
fn inspect(board: &str) {
    let quote = board == "R8";
    let art = fs::read_to_string(format!("{board}.art")).unwrap();
    let source = fs::read_to_string(format!("{board}.nm")).unwrap();
    let native = fs::read_to_string(format!("{board}.native")).unwrap();
    let mut flashes = BTreeSet::new();
    let mut vias = BTreeSet::new();
    let mut fixed = BTreeMap::new();
    for line in art.lines() {
        let row: Vec<_> = line.split('\t').collect();
        match row[..] {
            [layer @ ("Mask" | "Paste"), face @ ("F" | "B"), part, _, _, _, _, _] => {
                assert!(
                    flashes.insert((layer, face, part, shape(&row, 3))),
                    "duplicate flash"
                );
            }
            [role, plating, x, y, d] => {
                let p = (x.parse().unwrap(), y.parse().unwrap());
                match (role, plating, d) {
                    ("ViaDrill", "Plated", "300000") => assert!(vias.insert(p)),
                    ("ComponentDrill", "Plated" | "NonPlated", _) => {
                        assert!(
                            d.parse::<i64>().unwrap() > 300000
                                && fixed.insert(p, plating).is_none(),
                            "component drill"
                        );
                    }
                    _ => panic!("drill selection {line}"),
                }
            }
            _ => panic!("{line}"),
        }
    }
    assert_eq!(vias.len(), if quote { 1326 } else { 1328 }, "via total");
    assert_eq!(fixed.len(), 60);
    assert_eq!(fixed.values().filter(|v| **v == "Plated").count(), 55);
    for &p in fixed.keys() {
        for face in ["F", "B"] {
            let hits: Vec<_> = flashes
                .iter()
                .copied()
                .filter(|&(l, f, _, s)| l == "Mask" && f == face && near(s.at, p))
                .collect();
            assert_eq!(hits.len(), 1, "component mask {p:?}");
            assert!(flashes.remove(&hits[0]));
            assert!(!vias.iter().any(|&v| hits[0].3.touches(v, 300000)));
        }
    }
    let mut lands = Vec::new();
    let mut drill = BTreeMap::new();
    let mut back = BTreeSet::new();
    for line in source.lines() {
        let row: Vec<_> = line.split('\t').collect();
        if let ["hole", net, x, y] = row[..] {
            let at = (x.parse().unwrap(), y.parse().unwrap());
            let matches: Vec<_> = vias.iter().copied().filter(|&p| near(p, at)).collect();
            assert_eq!(matches.len(), 1, "exported center {at:?}");
            assert!(!net.is_empty() && drill.insert(matches[0], (at, net)).is_none());
            continue;
        }
        assert_eq!(row.len(), 9);
        let (face, id) = (row[7], row[8]);
        let part = id.split_once('.').unwrap().0;
        let copper = shape(&row, 2);
        let mask = match id {
            "U34.1" | "U34.2" | "U34.3" => copper.expanded(-50000),
            "U34.4" | "U34.5" | "U34.6" => copper.expanded(50000),
            "FID1." | "FID2." | "FID3." => copper.expanded(500000),
            _ => copper,
        };
        assert!(flashes.remove(&("Mask", face, part, mask)), "mask {id}");
        if row[0] == "contact" || part.starts_with("FID") {
            assert!(vias.iter().all(|&v| !mask.touches(v, 300000)));
            continue;
        }
        assert_eq!(row[0], "smd");
        if face == "B" {
            back.insert(id);
        }
        let mut paste = Vec::new();
        if id == "U4.41" {
            assert_eq!((copper.w, copper.h, copper.r), (3900000, 3900000, 0));
            for dy in [-1400000, 0, 1400000] {
                // The last plotted row is offset 4.394 microns to the left.
                for dx in [-1400000, 0, 1400000] {
                    let x = copper.at.0 + dx - if dy == 1400000 { 4394 } else { 0 };
                    paste.push(Shape {
                        at: (x, copper.at.1 + dy),
                        w: 900000,
                        h: 900000,
                        r: 0,
                    });
                }
            }
        } else {
            paste.push(copper);
        }
        for &s in &paste {
            assert!(flashes.remove(&("Paste", face, part, s)), "paste {id}");
        }
        lands.push((face, id, row[1], copper, mask, paste));
    }
    assert!(flashes.is_empty(), "extra artwork");
    assert_eq!(drill.len(), vias.len());
    assert_eq!(lands.len(), 996);
    assert_eq!(back.len(), if quote { 0 } else { 16 });
    let mut observed = Vec::new();
    let mut thermal = 0;
    let mut monitor = 0;
    let mut direct = 0;
    let mut distinct = BTreeSet::new();
    for (hit, (at, net)) in drill {
        for (face, id, padnet, cu, mask, paste) in &lands {
            let touch = cu.touches(hit, 300000);
            assert_eq!(touch, cu.touches(at, 300000), "rounding {id}");
            let opening = mask.touches(hit, 300000);
            let target = if matches!(board, "moved" | "j7") {
                (182190000, 31560000)
            } else {
                (182400000, 31700000)
            };
            if *id == "U34.6" && hit == target {
                assert_eq!((net, *padnet), ("RTD_RAIL_OK", "RTD_RAIL_OK"));
                assert!(!touch && opening == matches!(board, "R8" | "trial"));
                let gap =
                    |s: Shape| ((s.distance2(hit) as f64).sqrt() - 300000. - 2. * s.r as f64) / 2e6;
                eprintln!(
                    "{board} U34.6 mask {:.6} mm, copper and paste {:.6} mm",
                    gap(*mask),
                    gap(*cu)
                );
                monitor += 1;
            } else {
                assert_eq!(opening, touch, "unexpected mask intersection {id}");
            }
            let printed = paste.iter().any(|p| p.touches(hit, 300000));
            if !touch {
                assert!(!printed);
                continue;
            }
            assert_eq!(net, *padnet);
            assert!(distinct.insert(hit));
            let center = u8::from(cu.touches(at, 0));
            observed.push(format!("{}\t{}\t{face}\t{id}\t{center}\n", at.0, at.1));
            if *id == "U4.41" {
                thermal += 1;
            } else {
                assert!(printed);
            }
            direct += usize::from(printed);
            let class = if printed { "paste" } else { "between" };
            let gap = if printed {
                "-".to_string()
            } else {
                let d = paste.iter().map(|p| p.distance2(hit)).min().unwrap();
                format!("{:.6}", ((d as f64).sqrt() - 300000.) / 2e6)
            };
            println!(
                "{board}\t{}\t{}\t{face}\t{id}\t{net}\t{center}\t{class}\t{gap}",
                hit.0, hit.1
            );
        }
    }
    let mut expected: Vec<_> = native.split_inclusive('\n').collect();
    expected.sort_unstable();
    observed.sort_unstable();
    assert_eq!(observed, expected, "native collisions");
    assert_eq!(monitor, 1);
    assert_eq!(thermal, 12);
    assert_eq!(direct + thermal, distinct.len());
    eprintln!(
        "{board} {} vias, {} contacts, {direct} paste, {thermal} between, {} back apertures",
        vias.len(),
        distinct.len(),
        back.len()
    );
}
fn main() {
    println!("board\tx_nm\ty_nm\tface\tland\tnet\tcenter_in_copper\tstencil\tbetween_gap_mm");
    for name in ["R8", "trial", "moved", "j7"] {
        inspect(name);
    }
}
