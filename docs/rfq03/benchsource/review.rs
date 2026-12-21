//! Evaluate optional placements against the frozen job. No supplier files are emitted.
use std::{
    collections::{BTreeMap as Map, BTreeSet as Set},
    fmt::Write,
    fs,
};
#[allow(dead_code)]
mod original {
    include!("../benchfull/assembly.rs");
    pub(super) fn csv(s: &str) -> Vec<String> {
        row(s)
    }
    pub(super) fn score(a: &Pads, b: &Pads) -> (i32, f64, f64, f64) {
        fit(a, b)
    }
    pub(super) fn turn(p: Pt, a: i32) -> Pt {
        rot(p, a)
    }
}
fn rows(path: &str) -> Vec<Vec<String>> {
    fs::read_to_string(path)
        .unwrap()
        .lines()
        .skip(1)
        .map(|s| {
            if path.ends_with(".csv") {
                original::csv(s)
            } else {
                s.split('\t').map(String::from).collect()
            }
        })
        .collect()
}
fn val(s: &str) -> f64 {
    s.trim_end_matches("mm").parse().unwrap()
}
mod supply;
fn main() {
    let pads = rows("Pad-map.csv");
    let cpl = rows("Full-CPL.csv");
    let bom = rows("Full-BOM.csv");
    let lib = rows("Pads.tsv");
    let stock = rows("Stock.tsv");
    assert_eq!((cpl.len(), bom.len(), lib.len()), (461, 89, 36));
    let mut nets = Map::<&str, Set<String>>::new();
    for a in &pads {
        nets.entry(&a[2])
            .or_default()
            .insert(format!("{}.{}", a[0], a[1]));
    }
    for (net, ends) in [
        ("obs_p", "U71.11 TP51.1 R166.1"),
        ("obs_n", "U71.10 TP52.1 R168.1"),
        ("obs_diag_n", "R165.2 U71.14 TP53.1"),
        ("obs_cmp_p", "R166.2 R167.1 U72.3 R184.2"),
        ("obs_cmp_n", "R168.2 R169.1 U72.4"),
        ("obs_bus_present", "U72.1 R184.1 R197.1"),
        ("sense_bus", "R197.2 J11.11"),
        ("obs_in", "R162.2 R163.1 R164.1 C190.1 U71.6"),
        ("obs_div_a", "R159.2 R160.1"),
        ("obs_div_b", "R160.2 R161.1"),
        ("obs_div_c", "R161.2 R162.1"),
        ("obs_ldo", "C184.1 U71.13 U71.16"),
        ("obs_hvin", "C185.1 C186.1 U71.1 U71.3"),
        ("obs_hldo", "C187.1 C188.1 U71.5"),
    ] {
        assert_eq!(
            nets[net],
            ends.split_whitespace().map(String::from).collect(),
            "fanout {net}"
        );
    }
    for (net, ends) in [
        ("bus_p", "R159.1"),
        ("hv_ret", "R163.2 R164.2 C190.2 R5.4"),
        ("obs_3v3", "R165.1 R169.2 U70.3 U72.5"),
        ("selv_gnd", "R167.2 U72.2"),
        ("hot5", "U3.5 U4.1 R48.1 C26.1"),
        ("hot5_uv_sense", "R48.2 R49.1 U14.3"),
        ("ocp_kelvin_p", "U3.2 U4.3 U4.4 U14.2 R49.2 R5.2 C26.2"),
        ("ocp_kelvin_n", "R5.3"),
        ("v15_ls", "U3.1 U3.3 R72.1 R75.1 U26.1 U14.5"),
        ("n_ls", "U16.3 C127.2 C129.2 R78.2 R82.2 R84.2 U26.7"),
        (
            "leg_ret",
            "U16.2 R5.1 R52.1 R56.1 R13.2 R21.2 R72.2 R75.2 R77.1 R81.1 R83.1",
        ),
        ("leg_a.bias_l-damp", "C127.1 R52.2"),
        ("leg_b.bias_l-damp", "C129.1 R56.2"),
        ("bias_ls-fb", "R77.2 R78.1 U16.1"),
        ("monitor_ls-uv", "R81.2 R82.1 U29.7"),
        ("monitor_ls-ov", "R83.2 R84.1 U29.4"),
        ("ac_l_in", "J1.1 F1.1"),
        ("l_f", "F1.2 L1.1 RV1.1"),
    ] {
        for pin in ends.split_whitespace() {
            assert!(nets[net].contains(pin), "net {net} missing {pin}");
        }
    }
    let src = fs::read_to_string("resolved.tsv").unwrap();
    let mut mpns = Map::new();
    let mut values = Map::new();
    for l in src.lines() {
        let a: Vec<_> = l.split('\t').collect();
        mpns.insert(a[0], a[1]);
        values.insert(a[0], a[3]);
    }
    for (refs, x) in [
        ("R159 R160 R161 R162 R167 R169", "220kohm"),
        (
            "R163 R164 R165 R166 R168 R197 R13 R21 R78 R82 R84 R49",
            "10kohm",
        ),
        ("R184", "1000kohm"),
        ("R48", "105kohm"),
        ("R72 R75", "4.99kohm"),
        ("R77", "6.2kohm"),
        ("R81", "4.42kohm"),
        ("R83", "7.68kohm"),
        ("C127 C129", "220uF"),
        ("R175 R182 R187", "3.3kohm"),
    ] {
        for reference in refs.split_whitespace() {
            assert_eq!(values[reference], x, "value {reference}");
        }
    }
    for (id, mpn) in [
        ("U16", "TLVH431BQDBZR"),
        ("U3", "MIC5233-5.0YM5-TR"),
        ("U4", "AMC1311BDWVR"),
        ("U72", "TLV3201AIDBVR"),
        ("C127", "16SVPK220M"),
        ("C129", "16SVPK220M"),
        ("R5", "WSK25121L000FEA"),
        ("F1", "KLDR025.TXP"),
    ] {
        assert_eq!(mpns[id], mpn, "device {id}");
    }
    let mut out=String::from("Ref\tStatus\tMPN\tJLC\tMaker\tStock_snapshot\tCPL_deg\tFit_RMS_mm\tRunner_up_mm\tPin1_X\tPin1_Y_down\tWorst_error_at_original_angle_mm\n");
    let mut pinout=String::from("Code\tPin\tFunction\tBoard_net\tLand_X\tLand_Y_down\tLibrary_X_rotated\tLibrary_Y_down_rotated\n");
    let signals="DCDC_OUT DCDC_HGND HLDO_IN NC HLDO_OUT IN HGND HGND GND OUTN OUTP VDD LDO_OUT DIAG DCDC_GND DCDC_IN".split_whitespace().zip("obs_hvin hv_ret obs_hvin hv_ret obs_hldo obs_in hv_ret hv_ret selv_gnd obs_n obs_p obs_3v3 obs_ldo obs_diag_n selv_gnd obs_ldo".split_whitespace()).collect::<Vec<_>>();
    for (code, mpn, maker, refs, angle, base) in [
        (
            "C22441843",
            "AMC3311DWER",
            "Texas Instruments",
            "U71",
            180,
            true,
        ),
        (
            "C22441844",
            "AMC3311QDWERQ1",
            "Texas Instruments",
            "U71",
            90,
            false,
        ),
        (
            "C230632",
            "AC2010FK-073K3L",
            "YAGEO",
            "R175 R182 R187",
            0,
            true,
        ),
        (
            "C3000595",
            "FRC2010F3301TS",
            "FOJAN",
            "R175 R182 R187",
            0,
            false,
        ),
    ] {
        let st = stock
            .iter()
            .find(|s| s[0] == "JLC" && s[1] == code)
            .unwrap();
        assert_eq!((&*st[2], &*st[3]), (mpn, maker), "supplier identity {code}");
        let available: usize = st[4].parse().unwrap();
        let parts = lib.iter().filter(|s| s[0] == code).collect::<Vec<_>>();
        let mut template = Map::new();
        for p in &parts {
            assert_eq!(p[1], mpn);
            assert!(template
                .insert(p[3].clone(), (val(&p[5]), val(&p[6])))
                .is_none());
        }
        for id in refs.split_whitespace() {
            let u = id == "U71";
            let loc = cpl.iter().find(|a| a[0] == id).unwrap();
            assert_eq!(loc[3], "Top");
            let old = loc[4].parse::<i32>().unwrap();
            assert_eq!(old, if u { 180 } else { 0 }, "original angle {id}");
            let (x, y) = (val(&loc[1]), -val(&loc[2]));
            let mut lands = Map::new();
            for p in pads.iter().filter(|p| p[0] == id) {
                assert!(lands
                    .insert(p[1].clone(), (val(&p[3]) - x, val(&p[4]) - y))
                    .is_none());
            }
            assert_eq!(lands.len(), if u { 16 } else { 2 });
            if base {
                assert_eq!(mpns[id], mpn);
                let row = bom
                    .iter()
                    .find(|a| a[1].split(',').any(|v| v == id))
                    .expect("required population");
                assert_eq!((&*row[0], &*row[3]), (mpn, code), "frozen identity");
            }
            let (best, rms, offset, next) = original::score(&lands, &template);
            assert_eq!(best, angle, "orientation {code}");
            assert!(offset < 1e-5);
            let mut miss = 0f64;
            for p in &parts {
                let pin = &p[3];
                let (lx, ly) = lands[pin];
                let (ox, oy) = original::turn(template[pin], old);
                miss = miss.max((ox - lx).hypot(oy - ly));
                let (px, py) = original::turn(template[pin], best);
                assert!(
                    (px - lx).hypot(py - ly) < 0.33,
                    "individual pad {code}.{pin}"
                );
                if u {
                    let (name, net) = signals[pin.parse::<usize>().unwrap() - 1];
                    assert_eq!(p[4], name, "TI pin {pin}");
                    assert!(
                        nets[net].contains(&format!("U71.{pin}")),
                        "U71 pin {pin} on {net}"
                    );
                    writeln!(
                        pinout,
                        "{code}\t{pin}\t{name}\t{net}\t{:.3}\t{:.3}\t{:.3}\t{:.3}",
                        x + lx,
                        y + ly,
                        x + px,
                        y + py
                    )
                    .unwrap();
                }
            }
            let (px, py) = lands["1"];
            let status = if base { "U888_HOLD" } else { "STUDY_ONLY" };
            writeln!(out,"{id}\t{status}\t{mpn}\t{code}\t{maker}\t{available}\t{best}\t{rms:.5}\t{next:.5}\t{:.3}\t{:.3}\t{miss:.5}",px+x,py+y).unwrap();
        }
    }
    fs::write("Variants.tsv", out).unwrap();
    fs::write("Pins.tsv", pinout).unwrap();
    let mut s = String::from("Case\tQuantity\tResult\tUnit\n");
    let mut add =
        |id: &str, k: &str, v: f64, unit: &str| writeln!(s, "{id}\t{k}\t{v:.6}\t{unit}").unwrap();
    for bus in [170., 280.] {
        add(
            &format!("{bus} V"),
            "U71 nominal divider",
            bus * 5. / 885.,
            "V",
        );
        add(
            &format!("{bus} V"),
            "U71 divider +1% bottom -1% top",
            bus * 5.05 / (880. * 0.99 + 5.05),
            "V",
        );
    }
    let plus = 3.3 * 220. / (1000. + 220.);
    add("U71 absent", "maximum ideal U72 plus", plus, "V");
    add("U71 absent", "ideal U72 minus", 3.3, "V");
    add("U71 absent", "ideal TP53", 3.3, "V");
    let r5 = |i: &str| pads.iter().find(|p| p[0] == "R5" && p[1] == i).unwrap();
    for i in ["1", "2", "3", "4"] {
        assert_eq!(val(&r5(i)[9]), 270.);
    }
    for i in ["2", "3"] {
        assert_eq!((val(&r5(i)[5]), val(&r5(i)[6])), (1.4, 0.76));
        add(
            &format!("R5.{i}"),
            "shortfall from Vishay e",
            1.70 - val(&r5(i)[5]),
            "mm",
        );
    }
    let gap = val(&r5("4")[4]) - val(&r5("1")[4]) - (val(&r5("1")[5]) + val(&r5("4")[5])) / 2.;
    add("R5", "force land gap", gap, "mm");
    for v in [108., 120.] {
        for p in [1500., 1600.] {
            add(
                &format!("{v} V, {p} W total"),
                "line current at PF 0.95",
                p / (v * 0.95),
                "A RMS",
            );
        }
    }
    fs::write("Checks.tsv", s).unwrap();
    supply::verify(&bom, &cpl, &pads);
    println!("Checked U71 signal path, dual-source lands, R5, U16 and F1. U888 unchanged.");
}
