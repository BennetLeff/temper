// Narrow readers for the pinned KiCad 10.0.4 output. Reject unknown drill commands.
use super::*;
use std::collections::BTreeMap;

#[derive(Debug, PartialEq, Eq, Clone, PartialOrd, Ord)]
pub struct Hole {
    via: bool,
    diameter: i64,
    ends: [Point; 2],
}
impl Hole {
    fn new(via: bool, diameter: i64, a: Point, b: Point) -> Self {
        let mut ends = [a, b];
        ends.sort();
        Self {
            via,
            diameter,
            ends,
        }
    }
    pub fn round(via: bool, d: i64, center: Point) -> Self {
        Self::new(via, d, center, center)
    }
    pub fn slot(center: Point) -> Self {
        let (x, y) = center;
        Self::new(false, 1200000, (x, y - 650000), (x, y + 650000))
    }
}
fn nm(t: &str) -> i64 {
    (t.parse::<f64>().unwrap() * 1e6).round() as i64
}
fn xy(t: &str) -> Point {
    let (x, y) = t.strip_prefix('X').unwrap().split_once('Y').unwrap();
    (nm(x), -nm(y))
}
pub fn drills(name: &str, mut expected: Vec<Hole>, function: &str) {
    let s = read(&format!("fab/section-{name}.drl"));
    assert!(s.contains(&format!("TF.FileFunction,{function},1,4,{name}\n")));
    assert!(s.contains("FMAT,2\nMETRIC\n") && s.contains("%\nG90\nG05\n") && s.ends_with("M30\n"));
    let mut sizes = BTreeMap::new();
    let mut tool = None;
    let mut found = vec![];
    let mut via = false;
    let mut lines = s.lines();
    while let Some(line) = lines.next() {
        if line.starts_with("; #@! TA.AperFunction,") {
            via = line.ends_with(",ViaDrill");
        } else if line.starts_with('T') {
            if let Some((id, d)) = line.split_once('C') {
                assert!(sizes.insert(id, (via, nm(d))).is_none());
            } else {
                tool = Some(sizes[line]);
            }
        } else if line.starts_with('X') {
            let (via, d) = tool.unwrap();
            found.push(Hole::round(via, d, xy(line)));
        } else if let Some(start) = line.strip_prefix("G00") {
            let (via, d) = tool.unwrap();
            assert_eq!(lines.next(), Some("M15"));
            let end = lines.next().unwrap().strip_prefix("G01").unwrap();
            assert_eq!(lines.next(), Some("M16"));
            assert_eq!(lines.next(), Some("G05"));
            found.push(Hole::new(via, d, xy(start), xy(end)));
        } else {
            assert!(
                line.starts_with(';')
                    || matches!(
                        line,
                        "M48" | "METRIC" | "FMAT,2" | "%" | "G90" | "G05" | "M30"
                    ),
                "{line}"
            );
        }
    }
    found.sort();
    expected.sort();
    assert_eq!(found.len(), expected.len(), "hole count {name}");
    for (a, b) in found.iter().zip(&expected) {
        assert_eq!(
            (a.via, a.diameter),
            (b.via, b.diameter),
            "tool mismatch {name}"
        );
        for ((x, y), (u, v)) in a.ends.iter().zip(b.ends) {
            assert!(
                (x - u).abs() <= 500 && (y - v).abs() <= 500,
                "drill mismatch {name} {a:?} {b:?}"
            );
        }
    }
}
pub fn layers() {
    for (ext, role) in [
        ("F_Cu.gtl", "Copper,L1,Top"),
        ("In1_Cu.g1", "Copper,L2,Inr"),
        ("In2_Cu.g2", "Copper,L3,Inr"),
        ("B_Cu.gbl", "Copper,L4,Bot"),
        ("F_Mask.gts", "Soldermask,Top"),
        ("B_Mask.gbs", "Soldermask,Bot"),
        ("F_Silkscreen.gto", "Legend,Top"),
        ("B_Silkscreen.gbo", "Legend,Bot"),
        ("Edge_Cuts.gm1", "Profile,NP"),
    ] {
        let s = read(&format!("fab/section-{ext}"));
        assert!(
            s.contains(&format!("%TF.FileFunction,{role}*%"))
                && s.contains("%MOMM*%")
                && s.contains("%FSLAX46Y46*%")
                && s.ends_with("M02*\n")
        );
        if ext.ends_with(".gm1") {
            let cmds = s.split_once("D10*\n").unwrap().1;
            assert_eq!(cmds,"X0Y0D02*\nX290000000Y0D01*\nX0Y-190000000D02*\nX0Y0D01*\nX290000000Y0D02*\nX290000000Y-190000000D01*\nX290000000Y-190000000D02*\nX0Y-190000000D01*\nM02*\n");
        }
    }
}
pub fn stencil(mut pads: Vec<(&str, Point)>) {
    let raw = read("front.gtp");
    assert!(raw.contains("%TF.FileFunction,Paste,Top*%"));
    assert!(!read("back.gbp").contains("D03*"));
    let block = "%TO.C,C208*%\nX86175000Y-151300000D03*\nX84625000Y-151300000D03*\n%TD*%\n";
    assert_eq!(raw.matches(block).count(), 1);
    let edited = raw.replace(block, "");
    assert_eq!(pads.len(), 1394);
    pads.retain(|(r, _)| *r != "C208");
    let mut owner = None;
    let mut flashed = vec![];
    let mut stud_count = 0;
    let mut tool = "";
    assert!(raw.lines().any(|l| l == "%ADD20C,3.100000*%"));
    for l in edited.lines() {
        if l.starts_with('D') {
            tool = l;
        }
        if let Some(tag) = l.strip_prefix("%TO.C,") {
            owner = Some(tag.strip_suffix("*%").unwrap());
        }
        if l == "%TD*%" {
            owner = None;
        }
        if let Some(cmd) = l.strip_suffix("D03*") {
            if matches!(
                owner.unwrap(),
                "J2" | "J5" | "J7" | "J8" | "J9" | "J10" | "J13" | "J14"
            ) {
                assert_eq!(tool, "D20*", "unexpected REDCUBE paste aperture");
                stud_count += 1;
            }
            let (x, y) = cmd.strip_prefix('X').unwrap().split_once('Y').unwrap();
            flashed.push((owner.unwrap(), (num(x), -num(y))));
        }
    }
    pads.sort();
    assert_eq!(stud_count, 32);
    flashed.sort();
    assert_eq!(flashed.len(), 1392);
    for (a, b) in flashed.iter().zip(&pads) {
        assert_eq!(a, b, "stencil mismatch");
    }
    assert_eq!(flashed.iter().filter(|(r, _)| *r == "U88").count(), 6);
    let refs = flashed
        .iter()
        .map(|x| x.0)
        .collect::<std::collections::BTreeSet<_>>();
    assert_eq!(refs.len(), 469);
    write("assembly/Top-review.gtp", edited).unwrap();
}
