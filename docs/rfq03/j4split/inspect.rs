// The fixed two-wire evaluation board. Source measurements in integer nm.
use std::{collections::BTreeMap, fs};
const NC: &str = "unconnected-(J4-Pad1)";
const NEW: &str = "bias_good_j16";
const OLD: &str = "bias_good_j4";
type Rows<'a> = BTreeMap<(&'a str, &'a str), Vec<&'a str>>;
fn rows(text: &str) -> Rows<'_> {
    let mut out = Rows::new();
    for line in text.lines() {
        let fields: Vec<_> = line.split('\t').collect();
        assert!(out.insert((fields[0], fields[1]), fields).is_none());
    }
    out
}
fn pins(old: &str, new: &str) {
    let mut expect = rows(old);
    assert_eq!(expect.len(), 1061);
    assert_eq!(
        expect
            .insert(("J4", "1"), vec!["J4", "1", NC, "passive+no_connect"])
            .unwrap()[2],
        OLD
    );
    assert_eq!(
        expect
            .insert(("R124", "1"), vec!["R124", "1", NEW, "passive"])
            .unwrap()[2],
        OLD
    );
    for (pin, net) in [("1", NEW), ("2", "selv_gnd")] {
        assert!(expect
            .insert(("J16", pin), vec!["J16", pin, net, "passive"])
            .is_none());
    }
    assert_eq!(expect.len(), 1063);
    let actual = rows(new);
    assert!(expect == actual, "schematic endpoint drift");
    for key in [("R124", "2"), ("U4", "28"), ("R123", "1"), ("C97", "1")] {
        assert_eq!(actual[&key][2], "BIAS_GOOD_RB");
    }
    assert_eq!(actual[&("J4", "9")][2], "permit");
    assert_eq!(actual[&("R159", "1")][0], "R159");
}
fn length(r: &Rows<'_>, net: &str) -> f64 {
    r.values()
        .filter(|p| p[0] == "route" && p[2] == "PCB_TRACK" && p[3] == net)
        .map(|p| {
            let n = |i: usize| p[i].parse::<f64>().unwrap();
            (n(5) - n(7)).hypot(n(6) - n(8))
        })
        .sum::<f64>()
        / 1e6
}
fn board(parent: &str, trial: &str, merged: &str) {
    let before = rows(parent);
    let after = rows(trial);
    let combo = rows(merged);
    assert_eq!((before.len(), after.len(), combo.len()), (8594, 8582, 8582));
    let mut counts = [0; 6];
    for (&key, v) in &before {
        match (key.0, after.get(&key)) {
            ("route", None) => {
                assert_eq!(v[3], OLD);
                assert!(v[4] == "In3.Cu" || v[4] == "B.Cu" || v[2] == "PCB_VIA");
                counts[usize::from(v[2] == "PCB_VIA")] += 1;
            }
            ("route", Some(w)) if v[3] == OLD => {
                let mut expected = v.clone();
                expected[3] = NEW;
                assert_eq!(w, &expected);
                counts[2] += 1;
            }
            ("pad", Some(w)) if v[4] == OLD => {
                let mut expected = v.clone();
                assert_eq!(v[3], "1");
                expected[4] = match v[2] {
                    "J4" => NC,
                    "R124" => NEW,
                    _ => panic!("extra endpoint"),
                };
                assert_eq!(w, &expected);
                counts[3] += 1;
            }
            (_, w) => assert_eq!(Some(v), w),
        }
    }
    let mut delta = [0; 3];
    for (&key, v) in &after {
        if !before.contains_key(&key) {
            match key.0 {
                "part" => {
                    assert_eq!(&v[1..3], &["J16", "BM02B-GHS-TBT(LF)(SN)"]);
                    assert!(v[3].contains("JST_GH_BM02B-GHS-TBT"));
                }
                "pad" => {
                    assert_eq!(v[2], "J16");
                    assert_eq!(
                        v[4],
                        match v[3] {
                            "1" => NEW,
                            "2" => "selv_gnd",
                            "MP" => "",
                            _ => panic!(),
                        }
                    );
                    counts[4] += 1;
                }
                "route" => {
                    assert_eq!(v[2], "PCB_TRACK");
                    assert_eq!(v[4], "F.Cu");
                    assert_eq!(v[9], "200000");
                    assert!(matches!(
                        &v[3..9],
                        [
                            "selv_gnd",
                            "F.Cu",
                            "221850000",
                            "74150000",
                            "223000000",
                            "73000000"
                        ] | [
                            "bias_good_j16",
                            "F.Cu",
                            "220600000",
                            "74150000",
                            "220600000",
                            "72100000"
                        ]
                    ));
                    counts[5] += 1;
                }
                _ => panic!("unexpected added record"),
            }
        }
        let w = &combo[&key];
        if v != w {
            let (i, at) = match key.0 {
                "part" => {
                    assert!(matches!(v[1], "J3" | "D3" | "C43" | "C44"));
                    (0, 4)
                }
                "pad" => {
                    assert!(matches!(v[2], "J3" | "D3" | "C43" | "C44"));
                    (1, 5)
                }
                "route" => {
                    assert!(![NEW, NC, OLD].contains(&v[3]));
                    (2, 5)
                }
                _ => panic!("unrelated change"),
            };
            let end = if i == 2 { at + 4 } else { at + 2 };
            assert_eq!(v[..at], w[..at]);
            assert_eq!(v[end..], w[end..]);
            for j in at..end {
                assert!(
                    (v[j].parse::<i64>().unwrap() - w[j].parse::<i64>().unwrap()).abs() <= 18000
                );
            }
            delta[i] += 1;
        }
    }
    assert_eq!(counts, [18, 1, 5, 2, 4, 2]);
    assert_eq!(delta, [4, 10, 23]);
    for table in [&after, &combo] {
        assert_eq!(table.values().filter(|v| v.contains(&NC)).count(), 1);
        assert!(table.values().all(|v| !v.contains(&OLD)));
        assert_eq!(
            table
                .values()
                .filter(|v| v[0] == "route" && v[2] == "PCB_VIA")
                .count(),
            1334
        );
        assert_eq!(
            table
                .values()
                .filter(|v| v[0] == "route" && v[2] == "PCB_TRACK")
                .count(),
            5678
        );
    }
    println!("Signal track length {:.6} -> {:.6} mm. 18 strokes and one via removed, two strokes added including return.",length(&before,OLD),length(&combo,NEW));
}
fn copper(s: &str, layer: &str) {
    assert!(!s.contains(OLD));
    let mut nc = vec![];
    let mut feedback = vec![];
    let mut net = "";
    for line in s.lines() {
        if let Some(n) = line.strip_prefix("%TO.N,") {
            net = n.strip_suffix("*%").unwrap();
        }
        if matches!(line, "%TD*%" | "%TD.N*%") {
            net = "";
        }
        if line.starts_with('X') {
            if net == NC {
                nc.push(line);
            }
            if net == NEW {
                feedback.push(line);
            }
        }
    }
    assert_eq!(nc, ["X29435000Y-78100000D03*"]);
    let mut want = vec!["X220600000Y-52100000D03*", "X220600000Y-72100000D03*"];
    match layer {
        "F_Cu.gtl" => want.extend([
            "X220600000Y-74150000D03*",
            "X220789960Y-51864032D03*",
            "X220600000Y-52100000D02*",
            "X220789960Y-51864032D01*",
            "X220600000Y-74150000D02*",
            "X220600000Y-72100000D01*",
        ]),
        "B_Cu.gbl" => want.extend([
            "X220300000Y-68000000D02*",
            "X220600000Y-72100000D01*",
            "X220600000Y-52100000D02*",
            "X220300000Y-68000000D01*",
        ]),
        _ => {}
    }
    want.sort_unstable();
    feedback.sort_unstable();
    assert_eq!(feedback, want, "{layer}");
}
fn read(path: &str) -> String {
    fs::read_to_string(path).unwrap()
}
fn main() {
    let split = read("pins.tsv");
    pins(&read("before/pins.tsv"), &split);
    assert_eq!(split, read("mix/balanced/pins.tsv"));
    board(
        &read("before/items.tsv"),
        &read("items.tsv"),
        &read("mix/balanced/items.tsv"),
    );
    for base in ["plots", "mix/balanced/plots"] {
        for layer in [
            "F_Cu.gtl",
            "In1_Cu.g1",
            "In2_Cu.g2",
            "In3_Cu.g3",
            "In4_Cu.g4",
            "B_Cu.gbl",
        ] {
            copper(&read(&format!("{base}/controller-{layer}")), layer);
        }
        for layer in ["F_Mask.gts", "F_Paste.gtp"] {
            let data = read(&format!("{base}/controller-{layer}"));
            let region = data
                .split_once("%TO.C,J16*%")
                .unwrap()
                .1
                .split_once("%TD*%")
                .unwrap()
                .0;
            assert_eq!(
                region
                    .lines()
                    .filter(|l| l.starts_with('X'))
                    .collect::<Vec<_>>(),
                [
                    "X220600000Y-74150000D03*",
                    "X221850000Y-74150000D03*",
                    "X218750000Y-70800000D03*",
                    "X223700000Y-70800000D03*"
                ]
            );
        }
    }
    println!("1063 endpoint assignments. Both sets of six copper layers have just one isolated J4.1 flash each. J16 front mask and paste centers match.");
}
