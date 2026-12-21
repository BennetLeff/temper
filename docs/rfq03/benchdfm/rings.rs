// Four positive KiCad X2 layers. Project the *unchanged* surrounding artwork
// against J11 and its uniform 15 um offset, including the rounded first pin.
use std::{collections::BTreeMap, fs::read_to_string};
type Pt = (f64, f64);
#[derive(Clone, Copy, Default, Debug)]
struct Core {
    x: f64,
    y: f64,
    r: f64,
}
fn aperture(tag: &str) -> (u32, Core) {
    let (d, p) = tag.strip_suffix("*%").unwrap().split_once(',').unwrap();
    let (n, t) = d.split_at(d.find(|c: char| !c.is_ascii_digit()).unwrap());
    let a: Vec<f64> = p.split('X').map(|x| x.parse().unwrap()).collect();
    let (x, y, r) = match (t, a.as_slice()) {
        ("R", [x, y]) => (*x / 2., *y / 2., 0.),
        ("O", [x, y]) => ((x - y).max(0.) / 2., (y - x).max(0.) / 2., x.min(*y) / 2.),
        ("C", [d]) => (0., 0., *d / 2.),
        ("RoundRect", [r, x, y, a, b, c, d, e, f, 0.]) => {
            assert_eq!(
                [x.abs(), y.abs()].repeat(3),
                [a.abs(), b.abs(), c.abs(), d.abs(), e.abs(), f.abs()]
            );
            (x.abs(), y.abs(), *r)
        }
        _ => panic!("unexpected aperture {tag}"),
    };
    (n.parse().unwrap(), Core { x, y, r })
}
fn gap((x, y): Pt, core: Core, (a, b): Pt, (c, d): Pt, other: Core) -> f64 {
    // Minimum from the segment to the axis-aligned Minkowski rectangle,
    // then subtract the circular dilations. Test all switches of closest
    // face and each corner's perpendicular projection on the segment.
    let (w, h) = (core.x + other.x, core.y + other.y);
    let (dx, dy) = (c - a, d - b);
    let mut best = f64::INFINITY;
    let mut test = |t: f64| {
        let u = t.clamp(0., 1.);
        let gx = ((a + dx * u - x).abs() - w).max(0.);
        let gy = ((b + dy * u - y).abs() - h).max(0.);
        best = best.min(gx.hypot(gy));
    };
    test(0.);
    test(1.);
    for i in [x - w, x + w] {
        if dx != 0. {
            test((i - a) / dx);
        }
        for j in [y - h, y + h] {
            if dy != 0. {
                test((j - b) / dy);
            }
            if dx != 0. || dy != 0. {
                test(((i - a) * dx + (j - b) * dy) / (dx * dx + dy * dy));
            }
        }
    }
    best - core.r - other.r
}
struct Item<'a> {
    net: &'a str,
    a: Pt,
    b: Pt,
    core: Core,
    kind: &'static str,
}
fn xy(t: &str) -> Pt {
    let (x, y) = t.strip_prefix('X').unwrap().split_once('Y').unwrap();
    (
        x.parse::<i64>().unwrap() as f64 / 1e6,
        -(y.parse::<i64>().unwrap() as f64) / 1e6,
    )
}
fn read(data: &str) -> Vec<Item<'_>> {
    let mut tools = BTreeMap::new();
    let mut tool = None;
    let mut out = vec![];
    let mut net = "";
    let mut prior = None;
    let mut region = false;
    for s in ["%MOMM*%", "%FSLAX46Y46*%", "%LPD*%"] {
        assert!(data.contains(s));
    }
    assert!(!data.contains("%LPC") && !data.contains("G02*") && !data.contains("G03*"));
    for l in data.lines() {
        if let Some(t) = l.strip_prefix("%ADD") {
            let (k, v) = aperture(t);
            assert!(tools.insert(k, v).is_none());
        } else if let Some(s) = l.strip_prefix("%TO.N,") {
            net = s.strip_suffix("*%").unwrap();
        } else if matches!(l, "%TD*%" | "%TD.N*%") {
            net = "";
        } else if let Some(id) = l.strip_prefix('D') {
            tool = Some(tools[&id.strip_suffix('*').unwrap().parse::<u32>().unwrap()]);
        } else if l == "G36*" {
            assert!(!region);
            region = true;
            prior = None;
        } else if l == "G37*" {
            assert!(region);
            region = false;
            prior = None;
        } else if l.starts_with('X') {
            let (s, op) = l.split_at(l.len() - 4);
            let p = xy(s);
            let (a, core, kind) = match op {
                "D02*" => {
                    prior = Some(p);
                    continue;
                }
                "D01*" if region => (prior.unwrap(), Core::default(), "region"),
                "D01*" => {
                    let t = tool.unwrap();
                    assert_eq!((t.x, t.y), (0., 0.));
                    (prior.unwrap(), t, "stroke")
                }
                "D03*" if !region => (p, tool.unwrap(), "flash"),
                _ => panic!("{l}"),
            };
            prior = Some(p);
            out.push(Item {
                net,
                a,
                b: p,
                core,
                kind,
            });
        }
    }
    assert!(!region);
    out
}
fn main() {
    let map = read_to_string("assembly/Pad-map.csv").unwrap();
    let pins: Vec<_> = map
        .lines()
        .map(|l| l.split(',').collect::<Vec<_>>())
        .filter(|r| r[0] == "J11" && r[10] == "PTH")
        .collect();
    assert_eq!(pins.len(), 12);
    println!("layer\tpin\tnet\tnearest_net\tfeature\toriginal_mm\tCAM_mm");
    for layer in ["F_Cu.gtl", "In1_Cu.g1", "In2_Cu.g2", "B_Cu.gbl"] {
        let s = read_to_string(format!("fab/section-{layer}")).unwrap();
        let items = read(&s);
        for pin in &pins {
            assert_eq!(pin[7], "1.0200");
            let p = (pin[3].parse().unwrap(), pin[4].parse().unwrap());
            let src: Vec<_> = items
                .iter()
                .filter(|i| i.kind == "flash" && i.a == p && i.net == pin[2])
                .collect();
            assert_eq!(src.len(), 1, "J11 flash missing or duplicated");
            let pad = src[0].core;
            assert!((pad.x + pad.r - 0.750).abs() < 1e-8 && pad.y == pad.x);
            let mut best = (f64::INFINITY, "", "");
            let mut before = f64::INFINITY;
            let mut covered = BTreeMap::new();
            for i in items.iter().filter(|i| i.net != pin[2]) {
                let ((x, y), (u, v)) = (i.a, i.b);
                if i.kind == "region"
                    && (y > p.1) != (v > p.1)
                    && x + (u - x) * (p.1 - y) / (v - y) > p.0
                {
                    let bit = covered.entry(i.net).or_insert(false);
                    *bit = !*bit;
                }
                let g = gap(p, pad, i.a, i.b, i.core);
                before = before.min(g);
                let other_j11 = i.kind == "flash"
                    && pins
                        .iter()
                        .any(|r| i.a == (r[3].parse().unwrap(), r[4].parse().unwrap()));
                let after = g - if other_j11 { 0.030 } else { 0.015 };
                if after < best.0 {
                    best = (after, i.net, i.kind);
                }
            }
            assert!(!covered.values().any(|b| *b));
            let (after, net, kind) = best;
            assert!(before >= 0.20 - 1e-6, "{layer} {pin:?} {best:?}");
            assert!(after >= 0.185 - 1e-6);
            println!(
                "{layer}\t{}\t{}\t{net}\t{kind}\t{before:.6}\t{:.6}",
                pin[1], pin[2], after
            );
        }
    }
}
