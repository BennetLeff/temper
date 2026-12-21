//! Bench 1 U858 with the U876 assembly overlay. Read only. All dimensions in mm.
use std::{
    collections::{BTreeMap as Map, BTreeSet as Set},
    fmt::Write,
    fs::{read_to_string as read, write},
};
#[allow(dead_code)]
mod csv {
    include!("../benchdfm/mapping.rs");
    pub fn rows(path: &str) -> Vec<Vec<String>> {
        read(path).unwrap().lines().skip(1).map(parse).collect()
    }
}
mod entry;
mod stencil;
mod stress;

struct Pad {
    pin: String,
    net: String,
    x: f64,
    y: f64,
    size: [f64; 4],
    kind: String,
}
struct Design {
    parts: Map<String, (String, String)>,
    pads: Map<String, Vec<Pad>>,
    angles: Map<String, i32>,
}
fn eq(a: f64, b: f64, what: &str) {
    assert!((a - b).abs() < 0.000003, "{what}: {a} vs {b}");
}
impl Design {
    fn load() -> Self {
        let mut parts = Map::new();
        for f in csv::rows("Full-inventory.csv") {
            assert_eq!(f[4].split(',').count(), f[5].parse::<usize>().unwrap());
            for id in f[4].split(',') {
                assert!(parts
                    .insert(id.to_owned(), (f[2].clone(), f[0].clone()))
                    .is_none());
            }
        }
        assert_eq!(parts.len(), 511);
        let mut src = Set::new();
        for l in read("resolved.tsv").unwrap().lines() {
            let f: Vec<_> = l.split('\t').collect();
            assert_eq!(parts[f[0]].0, f[1], "source MPN {}", f[0]);
            assert!(src.insert(f[0].to_string()));
        }
        assert_eq!(src.len(), parts.len());
        let mut fitted = Set::new();
        for f in csv::rows("Full-BOM.csv") {
            for id in f[1].split(',') {
                assert_eq!(parts[id].0, f[0], "BOM MPN {id}");
                assert_eq!(parts[id].1, "SMT");
                assert!(fitted.insert(id.to_owned()));
            }
        }
        let mut angles = Map::new();
        for f in csv::rows("Full-CPL.csv") {
            assert!(fitted.remove(&f[0]));
            assert_eq!(f[3], "Top");
            angles.insert(f[0].clone(), f[4].parse().unwrap());
        }
        assert!(fitted.is_empty() && angles.len() == 461);
        let mut pads: Map<String, Vec<Pad>> = Map::new();
        for f in csv::rows("Pad-map.csv") {
            assert_eq!(f.len(), 11);
            let n = |i: usize| f[i].parse::<f64>().unwrap();
            pads.entry(f[0].clone()).or_default().push(Pad {
                pin: f[1].clone(),
                net: f[2].clone(),
                x: n(3),
                y: n(4),
                size: [n(5), n(6), n(7), n(8)],
                kind: f[10].clone(),
            });
        }
        Self {
            parts,
            pads,
            angles,
        }
    }
    fn model(&self, id: &str, mpn: &str) {
        assert_eq!(self.parts[id].0, mpn, "model {id}");
    }
    fn pin(&self, id: &str, pin: &str, net: &str) -> &Pad {
        let mut p = self.pads[id].iter().filter(|p| p.pin == pin);
        let x = p.next().unwrap();
        assert!(p.next().is_none(), "duplicate pad {id}.{pin}");
        assert_eq!(x.net, net, "net {id}.{pin}");
        x
    }
    fn pair(&self, id: &str, mpn: &str, a: &str, b: &str) -> (&Pad, &Pad) {
        self.model(id, mpn);
        (self.pin(id, "1", a), self.pin(id, "2", b))
    }
    fn fitted(&self, id: &str, angle: i32, sz: [f64; 2]) {
        assert_eq!(self.angles[id], angle, "angle {id}");
        for p in &self.pads[id] {
            assert_eq!(p.kind, "SMD");
            assert_eq!(p.size, [sz[0], sz[1], 0., 0.], "land {id}");
        }
    }
}
fn front_end(b: &Design) {
    for (id, a, z) in [
        ("R67", "l_filt", "r1mid"),
        ("R68", "r1mid", "led1"),
        ("R69", "led2", "r2mid"),
        ("R70", "r2mid", "n_filt"),
    ] {
        b.pair(id, "RC1206FR-0716K5L", a, z);
    }
    let (a, z) = b.pair("U36", "VOL628A-3X001T", "led1", "led2");
    let e = b.pin("U36", "3", "selv_gnd");
    b.pin("U36", "4", "line_zc_raw");
    b.fitted("U36", 180, [1.30, 0.90]);
    eq(a.x - e.x, 9.50, "U36 row");
    eq(a.y - z.y, 2.54, "U36 pitch");
    b.pair("R125", "0603WAF3302T5E", "v3v3", "line_zc_raw");
    b.model("U24", "SN74LVC1G17DBVR");
    b.pin("U24", "2", "line_zc_raw");
    b.pin("U24", "4", "line_zc");
}
// The v15_ls label refers to the useful positive drive after the split.
// Establish both rail-to-rail spans at the supply pins, not from net names.
fn spans(b: &Design) -> (f64, f64) {
    b.model("U26", "TPS7A4700RGWR");
    for p in ["1", "3", "20"] {
        b.pin("U26", p, "v15_ls");
    }
    b.pin("U26", "7", "n_ls");
    let mut low = 1.4;
    for (pin, weight) in [
        ("4", 6.4),
        ("5", 6.4),
        ("6", 3.2),
        ("8", 1.6),
        ("9", 0.8),
        ("10", 0.4),
        ("11", 0.2),
        ("12", 0.1),
    ] {
        let pad = b.pads["U26"].iter().find(|p| p.pin == pin).unwrap();
        if pad.net == "n_ls" {
            b.pin("U26", pin, "n_ls");
            low += weight;
        } else {
            b.pin("U26", pin, &format!("p{pin}"));
            assert_eq!(
                b.pads
                    .values()
                    .flatten()
                    .filter(|p| p.net == pad.net)
                    .count(),
                1,
                "U26 open pin {pin}"
            );
        }
    }
    eq(low, 17., "U26 programmed span");
    let mut high = 0.;
    let resolved = read("resolved.tsv").unwrap();
    let kohm = |id: &str| -> f64 {
        resolved
            .lines()
            .find(|l| l.split('\t').next() == Some(id))
            .unwrap()
            .split('\t')
            .nth(3)
            .unwrap()
            .strip_suffix("kohm")
            .unwrap()
            .parse()
            .unwrap()
    };
    for (id, top, bottom, vp, vm, fb) in [
        ("U41", "R92", "R93", "p_ha", "n_ha", "bias_ha-fbm"),
        ("U42", "R94", "R61", "p_hb", "n_hb", "bias_hb-fbm"),
    ] {
        b.model(id, "R24C2T25/R-R");
        b.pair(top, "RT0603BRD0763K4L", vp, fb);
        b.pair(bottom, "RT0603BRD0711KL", fb, vm);
        for pin in ["33", "34"] {
            b.pin(id, pin, fb);
        }
        for pin in ["28", "29"] {
            b.pin(id, pin, vp);
        }
        for pin in ["30", "31", "35", "36"] {
            b.pin(id, pin, vm);
        }
        high = 2.5 * (1. + kohm(top) / kohm(bottom));
        eq(high, 16.909091, "RECOM programmed span");
    }
    (high, low)
}
fn bridge(b: &Design) {
    for (split, src, ret, upper, lower, fb) in [
        ("U18", "sw_a", "n_ha", "R95", "R96", "bias_ha.split-fb"),
        ("U16", "leg_ret", "n_ls", "R77", "R78", "bias_ls-fb"),
        ("U20", "sw_b", "n_hb", "R110", "R111", "bias_hb.split-fb"),
    ] {
        b.pair(split, "TLVH431BQDBZR", fb, src);
        b.pin(split, "3", ret);
        b.pair(upper, "RT0603BRD076K2L", src, fb);
        b.pair(lower, "RT0603BRD0710KL", fb, ret);
    }
    // Loading retained when a TLVH431 goes open. One divider set per split,
    // but two physical feed and gate pull-down branches on the shared low side.
    for (start, src, ret, prefix) in [
        (81, "leg_ret", "n_ls", "monitor_ls"),
        (99, "sw_a", "n_ha", "bias_ha.monitor"),
        (114, "sw_b", "n_hb", "bias_hb.monitor"),
    ] {
        for (off, label, upper) in [(0, "uv", "RT0603BRD074K42L"), (2, "ov", "RT0603BRD077K68L")] {
            let mid = format!("{prefix}-{label}");
            b.pair(&format!("R{}", start + off), upper, src, &mid);
            b.pair(
                &format!("R{}", start + off + 1),
                "RT0603BRD0710KL",
                &mid,
                ret,
            );
        }
    }
    b.model("U3", "MIC5233-5.0YM5-TR");
    b.pin("U3", "1", "v15_ls");
    b.pin("U3", "2", "ocp_kelvin_p");
    for (i, (tag, q, gate_r, extra, driver, dp, src, ret)) in [
        ("a", "Q2", "R10", "C55", "U1", "15", "sw_a", "n_ha"),
        ("a", "Q3", "R12", "C56", "U1", "10", "leg_ret", "n_ls"),
        ("b", "Q5", "R18", "C62", "U2", "15", "sw_b", "n_hb"),
        ("b", "Q6", "R20", "C63", "U2", "10", "leg_ret", "n_ls"),
    ]
    .iter()
    .copied()
    .enumerate()
    {
        let side = if i % 2 == 0 { "h" } else { "l" };
        let net = |n: &str| format!("leg_{tag}-{n}_{side}");
        let (g, out, off) = (net("gate"), net("out"), net("off"));
        let d = format!("D{}", 6 + i);
        let (k, a) = b.pair(&d, "PMEG6030EP,115", &off, &g);
        b.fitted(&d, 0, [1.4, 2.1]);
        eq(a.x - k.x, 4.4, "diode spacing");
        b.pair(
            ["R53", "R54", "R57", "R58"][i],
            "1206W4F100KT5E",
            &off,
            &out,
        );
        b.pair(gate_r, "RC1206FR-073R9L", &out, &g);
        let rail = ["p_ha", "v15_ls", "p_hb", "v15_ls"][i];
        b.pin(driver, if i % 2 == 0 { "16" } else { "11" }, rail);
        b.pair(["R71", "R72", "R74", "R75"][i], "0603WAF4991T5E", rail, src);
        b.pair(["R11", "R13", "R19", "R21"][i], "0603WAF1002T5E", &g, src);
        b.pair(extra, "C0603C102J5GACTU", &g, src);
        b.model(q, "IPW65R018CFD7");
        b.pin(q, "1", &g);
        b.pin(q, "3", src);
        b.model(driver, "UCC21550BDWKR");
        b.pin(driver, dp, &out);
        b.pin(driver, if i % 2 == 0 { "14" } else { "9" }, ret);
        let c = format!("C{}", 126 + i);
        let damp = format!("leg_{tag}.bias_{side}-damp");
        b.pair(
            ["R51", "R52", "R55", "R56"][i],
            "RL1206FR-070R68L",
            src,
            &damp,
        );
        let (plus, minus) = b.pair(&c, "6SVPC220M", &damp, ret);
        b.fitted(&c, 0, [3.5, 1.6]);
        eq(minus.x - plus.x, 5.6, "polymer spacing");
    }
    b.model("R5", "WSK25121L000FEA");
    assert_eq!(b.angles["R5"], 270);
    let p = b.pin("R5", "1", "leg_ret");
    let a = b.pin("R5", "2", "ocp_kelvin_p");
    let z = b.pin("R5", "3", "ocp_kelvin_n");
    let n = b.pin("R5", "4", "hv_ret");
    for (f, s, dir) in [(p, a, 1.), (n, z, -1.)] {
        assert_eq!(f.size, [3.30, 2.03, 0., 0.]);
        assert_eq!(s.size, [1.40, 0.76, 0., 0.]);
        eq((f.x - s.x) * dir, 1.905, "R5 Kelvin side");
        eq((f.y - s.y) * dir, 0.95, "R5 sense pad");
    }
    eq(n.y - p.y - 3.30, 1.66, "R5 force gap");
}
fn inlet(b: &Design) {
    let (a, n) = b.pair("J1", "1711725", "ac_l_in", "ac_n_in");
    eq(n.x - a.x, 5.08, "J1 pitch");
    eq(n.y, a.y, "J1 row");
    let (l, z) = b.pair("RV1", "TMOV20RP175E", "l_f", "ac_n_in");
    eq(z.y - l.y, 7.5, "RV1 pitch");
    eq(z.x, l.x, "RV1 inline");
    for (p, d) in [(a, 1.3), (n, 1.3), (l, 1.2), (z, 1.2)] {
        assert_eq!(p.kind, "PTH");
        assert_eq!(p.size[2..], [d, d], "inlet drill");
    }
    b.model("F1", "KLDR025.TXP");
    assert_eq!(b.parts["F1"].1, "CARTRIDGE");
    let clips = csv::rows("Extras.csv");
    assert_eq!(clips.len(), 1);
    assert_eq!(
        (&*clips[0][0], &*clips[0][3], &*clips[0][4]),
        ("F1", "01250003H", "2")
    );
    let mut slots: Vec<_> = b.pads["F1"].iter().collect();
    slots.sort_by(|a, b| a.x.total_cmp(&b.x));
    assert_eq!(slots.len(), 4);
    for (i, p) in slots.iter().enumerate() {
        assert_eq!(p.kind, "PTH");
        assert_eq!(p.size[2..], [1.2, 2.5], "F1 slot");
        assert_eq!(
            (&*p.pin, &*p.net),
            if i < 2 {
                ("2", "l_f")
            } else {
                ("1", "ac_l_in")
            }
        );
        eq(p.y, slots[0].y, "clip row");
        eq(
            p.x - slots[0].x,
            [0., 10.8, 30.96, 41.76][i],
            "clip spacing",
        );
    }
    let (p, r) = b.pair("L1", "B82726S2203A020", "l_f", "ac_n_in");
    let s = b.pin("L1", "3", "n_filt");
    let t = b.pin("L1", "4", "l_filt");
    for (v, x, y) in [(p, 0., 0.), (r, 10., 0.), (s, 10., 25.), (t, 0., 25.)] {
        eq(v.x - p.x, x, "L1 x");
        eq(v.y - p.y, y, "L1 y");
        assert_eq!(v.size[2..], [2.5, 2.5]);
    }
}
fn studs(b: &Design) {
    let mut centers = Vec::new();
    for (id, net) in [
        ("J2", "coil_feed"),
        ("J5", "res_a"),
        ("J7", "rect_p"),
        ("J8", "bus_p"),
        ("J9", "rect_n"),
        ("J10", "hv_ret"),
        ("J13", "bridge_feed"),
        ("J14", "l_filt"),
    ] {
        b.model(id, "74650074");
        assert_eq!(b.parts[id].1, "THR");
        let pads = &b.pads[id];
        assert_eq!(pads.len(), 9);
        let hole = pads.iter().find(|p| p.kind == "NPTH").unwrap();
        assert_eq!(hole.size, [4.3; 4]);
        for x in [-2.935, 2.935] {
            for y in [-2.935, 2.935] {
                let mut count = 0;
                for p in pads
                    .iter()
                    .filter(|p| (p.x - hole.x - x).abs() < 1e-6 && (p.y - hole.y - y).abs() < 1e-6)
                {
                    match p.kind.as_str() {
                        "PTH" => {
                            assert_eq!((&*p.pin, &*p.net), ("1", net));
                            assert_eq!(p.size, [3.2, 3.2, 1.85, 1.85], "M4 drill");
                            count += 10;
                        }
                        "Paste" => {
                            assert_eq!(p.size, [3.1, 3.1, 0., 0.]);
                            count += 1;
                        }
                        _ => panic!("unexpected feature"),
                    }
                }
                assert_eq!(count, 11, "M4 joint {id}");
            }
        }
        centers.push((id, hole.x, hole.y));
    }
    let mut pairs = String::from("Ref\tNet\tNearest\tPitch_mm\tTo_board_edge_mm\n");
    for &(a, x, y) in &centers {
        let (d, other) = centers
            .iter()
            .filter(|p| p.0 != a)
            .map(|&(id, u, v)| ((x - u).hypot(y - v), id))
            .min_by(|p, q| p.0.total_cmp(&q.0))
            .unwrap();
        let net = &b.pads[a].iter().find(|p| p.kind == "PTH").unwrap().net;
        writeln!(
            pairs,
            "{a}\t{net}\t{other}\t{d:.3}\t{:.3}",
            x.min(290. - x).min(y).min(190. - y)
        )
        .unwrap();
    }
    write("Studs.tsv", pairs).unwrap();
}
fn main() {
    let b = Design::load();
    front_end(&b);
    bridge(&b);
    inlet(&b);
    studs(&b);
    stencil::check(&b);
    stress::calculate(spans(&b));
    entry::draw(&b);
    println!("Nine groups, 22 references plus two F1 clips. Static screens only.");
}
