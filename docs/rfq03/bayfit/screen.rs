// Local mechanical reservations and independent end-to-end tank screen.
#[allow(dead_code)]
#[path = "../recovery/copper.rs"]
mod copper;
use std::{collections::BTreeMap, fs};
type Box4 = [f64; 4];
fn boxes(t: &str) -> BTreeMap<&str, Box4> {
    t.lines()
        .filter(|s| s.starts_with("B "))
        .map(|s| {
            let mut t = s.split_whitespace().skip(1);
            (
                t.next().unwrap(),
                std::array::from_fn(|_| t.next().unwrap().parse().unwrap()),
            )
        })
        .collect()
}
fn shift([a, b, c, d]: Box4, x: f64, y: f64) -> Box4 {
    [a + x, b + y, c + x, d + y]
}
fn gap(a: Box4, b: Box4) -> f64 {
    let g = |i: usize| (b[i] - a[i + 2]).max(a[i] - b[i + 2]).max(0.);
    g(0).hypot(g(1))
}
fn main() {
    let placed = fs::read_to_string("placed").unwrap();
    let lands = fs::read_to_string("lands").unwrap();
    let mut parts = boxes(&placed);
    let trial = boxes(&lands);
    assert_eq!((parts.len(), trial.len()), (538, 3));
    let notch = [91., 140., 290., 190.];
    let mut affected = Vec::new();
    for (&name, &b) in &parts {
        if copper::close(b, notch, 0.) {
            affected.push(name);
        }
    }
    println!(
        "{} footprint boxes touch the added area, {} wholly inside",
        affected.len(),
        affected
            .iter()
            .filter(|&&s| parts[s][0] >= 91. && parts[s][1] >= 140.)
            .count()
    );
    println!("{}", affected.join(" "));
    let ac = trial["Wuerth_REDCUBE-THR_WP-THRBU_74650074_THR"];
    let field = trial["JST_XH_B8B-XH-A_1x08_P2.50mm_Vertical"];
    let seq = trial["Molex_Micro-Fit_3.0_43045-1212_2x06_P3.00mm_Vertical"];
    assert!(placed.contains("P bridge_feed TP38.1 X 91.7 11.0 4.5 4.5"));
    assert!(placed.contains("P l_filt TP39.1 X 106.0 18.0 4.5 4.5"));
    let direct = shift(ac, 91.7, 11.);
    let clash = parts["BR1"][3] - direct[1];
    assert!(clash > 1. && gap(parts["BR1"], direct) == 0.);
    println!("TP38 centered REDCUBE box overlaps BR1 box by {clash:.3} mm in Y");
    for i in 38..=47 {
        parts.remove(format!("TP{i}").as_str()).unwrap();
    }
    let trials = [
        ("bridge_feed", ac, 91.7, 15.0),
        ("l_filt", ac, 106., 18.),
        ("field", field, 154., 185.),
        ("logic", seq, 97., 181.5),
    ];
    for (name, b, x, y) in trials {
        parts.insert(name, shift(b, x, y));
    }
    for (name, _, x, y) in trials {
        let b = parts[name];
        let edge = b[0].min(b[1]).min(290. - b[2]).min(190. - b[3]);
        let (d, r) = parts
            .iter()
            .filter(|(&r, _)| r != name)
            .map(|(&r, &a)| (gap(b, a), r))
            .min_by(|a, b| a.0.total_cmp(&b.0))
            .unwrap();
        println!("{name} ({x:.3},{y:.3}) nearest {r} {d:.3} mm, edge {edge:.3} mm");
        assert!(edge > 0. && d > 0.);
    }
    let bom = fs::read_to_string("new.tsv").unwrap();
    for i in 22..=25 {
        assert!(bom.contains(&format!(
            "R{i}\tRC1206FR-07470KL\tResistor_SMD:R_1206_3216Metric\t470kohm\n"
        )));
    }
    let bank = ["res_a", "crbleed_1", "crbleed_2", "crbleed_3", "sw_b"];
    for (i, nets) in bank.windows(2).enumerate() {
        for (j, n) in nets.iter().enumerate() {
            let pin = format!("P {n} R{}.{} F ", i + 22, j + 1);
            assert_eq!(placed.lines().filter(|s| s.starts_with(&pin)).count(), 1);
        }
    }
    let mut tally = [0; 4];
    let mut classes = [0; 3];
    for s in include_str!("../unified/ps2-gaps.tsv")
        .lines()
        .filter(|l| l.starts_with("review"))
    {
        let r: Vec<_> = s.split_whitespace().collect();
        let index = |n: &str| bank.iter().position(|&s| s == n).unwrap();
        let (a, b) = (index(r[2]), index(r[4]));
        assert_eq!(a.abs_diff(b), 1);
        tally[a.min(b)] += 1;
        classes[usize::from(r[3] == "trace") + usize::from(r[5] == "trace")] += 1;
    }
    assert_eq!(tally, [4; 4]);
    assert_eq!(classes, [4, 8, 4]);
    println!(
        "16 rows across adjacent nodes only, pad/pad {}, pad/trace {}, trace/trace {}",
        classes[0], classes[1], classes[2]
    );
    let polys = fs::read_to_string("polys").unwrap();
    let mut all = vec![];
    for row in polys.lines() {
        let mut t = row.split_whitespace();
        let (item, net, layer) = (t.next().unwrap(), t.next().unwrap(), t.next().unwrap());
        let p: Vec<_> = t
            .map(|v| {
                let (x, y) = v.split_once(',').unwrap();
                (
                    x.parse::<f64>().unwrap() / 1e6,
                    y.parse::<f64>().unwrap() / 1e6,
                )
            })
            .collect();
        assert!(p.len() >= 3);
        all.push((net, layer, item, p));
    }
    // Distance from each new plated center to all other-net polygons before
    // cutting back old pours. Use the real four J7 land offsets, not the M4 axis.
    let mut pins = vec![];
    for line in placed.lines().filter(|s| s.starts_with("P rect_p J7.1 X ")) {
        let t: Vec<f64> = line
            .split_whitespace()
            .skip(4)
            .map(|s| s.parse().unwrap())
            .collect();
        assert_eq!(t[2..4], [3.2, 3.2]);
        pins.push((t[0] - 119., t[1] - 24.75));
    }
    assert_eq!(pins.len(), 4);
    for (name, _, x, y) in &trials[..2] {
        for &(dx, dy) in &pins {
            let pt = [(x + dx, y + dy)];
            let mut best = (30., "", "", "");
            for (net, layer, item, p) in &all {
                if net == name || *net == "-" || *item == "TP38.1" || *item == "TP39.1" {
                    continue;
                }
                let d = copper::dist(&pt, p, best.0);
                if d < best.0 {
                    best = (d, net, layer, item);
                }
            }
            println!(
                "{} pad {:.3},{:.3} nearest {} layer {} {} gap {:.3} mm",
                name,
                pt[0].0,
                pt[0].1,
                best.1,
                best.2,
                best.3,
                (best.0 - 1.6).max(0.)
            );
        }
    }
    for layer in ["0", "4", "6", "2"] {
        let mut best = (500., "", "");
        for a in all.iter().filter(|a| a.0 == "res_a" && a.1 == layer) {
            for b in all.iter().filter(|a| a.0 == "sw_b" && a.1 == layer) {
                let d = copper::dist(&a.3, &b.3, best.0);
                if d < best.0 {
                    best = (d, a.2, b.2);
                }
            }
        }
        println!(
            "RES_A to SW_B layer {layer} {:.4} mm {} to {}",
            best.0, best.1, best.2
        );
        assert!(best.0 < 500. && best.0 > 0.);
    }
    let pans = include_str!("../shutdown/pans.tsv");
    assert_eq!(pans.lines().count(), 135);
    let pk = pans
        .lines()
        .map(|r| r.split_whitespace().nth(6).unwrap().parse::<f64>().unwrap())
        .reduce(f64::max)
        .unwrap();
    for n in [4, 3] {
        let share = 1.01 / (1.01 + 0.99 * (n - 1) as f64);
        let v = pk * share;
        println!("Resistive screen {pk} Vpk, {n} active, largest {v:.3} Vpk, sine {:.3} Vrms, {:.3} mW, 200 V peak comparison at {:.2} Vpk bank",v/2f64.sqrt(),v*v/(2.*470.*1.01),200./share);
    }
}
