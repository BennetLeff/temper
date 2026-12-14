// Pinned J4 comparison. Success of the regression test requires a blocked pair.
use std::{
    collections::{BTreeMap, BTreeSet},
    env, fs,
    process::ExitCode,
};
type Rows<'a> = BTreeMap<String, (&'a str, &'a str, &'a str, &'a str)>;
const NETS: [&str; 16] = [
    "v15_selv",
    "selv_gnd",
    "v3v3",
    "selv_gnd",
    "pwm_ha",
    "pwm_la",
    "pwm_hb",
    "pwm_lb",
    "permit",
    "bus_fault",
    "vbus_p",
    "vbus_n",
    "ct_zc",
    "ct_mon",
    "selv_gnd",
    "line_zc",
];
fn check(data: &str) -> Result<String, String> {
    let (mut power, mut ctrl, mut ps, mut cs, mut bom) = (
        Rows::new(),
        Rows::new(),
        Rows::new(),
        Rows::new(),
        Rows::new(),
    );
    for row in data.lines() {
        let f: Vec<_> = row.split('\t').collect();
        let &[side, source, r, n, v, net, function, kind] = f.as_slice() else {
            return Err("bad row".into());
        };
        if n.is_empty() && source == "pcb" && net.is_empty() {
            continue;
        }
        let keep = r == "J4"
            || (net != "selv_gnd" && NETS.contains(&net))
            || match side {
                "controller" => {
                    source == "bom"
                        || matches!(
                            net,
                            "bias_good_j4"
                                | "BIAS_GOOD_RB"
                                | "sw_3v3"
                                | "V15_BLW"
                                | "pwm_ha_mcu"
                                | "pwm_la_mcu"
                                | "pwm_hb_mcu"
                                | "pwm_lb_mcu"
                                | "CT_ZC_MCU"
                                | "LINE_ZC_MCU"
                                | "rx_a_n"
                                | "rx_a_p"
                        )
                        || matches!(r, "J13" | "R123" | "C97")
                }
                "section" => {
                    matches!(
                        net,
                        "leg_a-permit_gate" | "leg_b-permit_gate" | "ct_sense_mon"
                    ) || (r == "PS1" && n == "3")
                }
                _ => return Err("unknown board".into()),
            };
        if !keep {
            continue;
        }
        let map = match (side, source) {
            ("section", "pcb") => &mut power,
            ("section", "sch") => &mut ps,
            ("controller", "pcb") => &mut ctrl,
            ("controller", "sch") => &mut cs,
            ("controller", "bom") => &mut bom,
            _ => return Err("bad input".into()),
        };
        if map
            .insert(format!("{r}.{n}"), (v, net, function, kind))
            .is_some()
        {
            return Err(format!("duplicate {r}.{n}"));
        }
    }
    let mut evidence = String::from("Board\tPin\tValue\tNet\tFunction\tType\n");
    for (side, layout, sch, count) in [
        ("section", &power, &ps, 95),
        ("controller", &ctrl, &cs, 226),
    ] {
        if layout.len() != count || sch.len() != count - if side == "section" { 8 } else { 0 } {
            return Err(format!(
                "endpoint count {side}: {} {}",
                layout.len(),
                sch.len()
            ));
        }
        for (key, &(v, net, _, _)) in layout {
            let (function, ty) = match sch.get(key) {
                Some(&(sv, sn, function, ty)) if (v, net) == (sv, sn) => (function, ty),
                None if side == "section"
                    && matches!(
                        key.as_str(),
                        "TP12.1"
                            | "TP13.1"
                            | "TP14.1"
                            | "TP15.1"
                            | "TP16.1"
                            | "TP17.1"
                            | "TP19.1"
                            | "TP20.1"
                    )
                    && v == net =>
                {
                    ("-", "PCB_only")
                }
                _ => return Err(format!("board/schematic mismatch {side} {key}")),
            };
            evidence.push_str(&format!("{side}\t{key}\t{v}\t{net}\t{function}\t{ty}\n"));
        }
    }
    for (i, &pnet) in NETS.iter().enumerate() {
        let key = format!("J4.{}", i + 1);
        let cnet = if i == 0 { "bias_good_j4" } else { pnet };
        for (map, v, net) in [(&power, "0430451612", pnet), (&ctrl, "0430451600", cnet)] {
            if map.get(&key).map(|p| (p.0, p.1)) != Some((v, net)) {
                return Err(format!("wrong {key}"));
            }
        }
    }
    // Verify the roles behind the labels, including paths across series components.
    for (map, groups) in [
        (&ps, include_str!("stage15b.txt")),
        (&cs, include_str!("controller.txt")),
    ] {
        for line in groups.lines() {
            let mut f = line.split_whitespace();
            let net = f.next().unwrap();
            for pin in f {
                if map.get(pin).map(|x| x.1) != Some(net) {
                    return Err(format!("expected {pin} on {net}"));
                }
            }
        }
    }
    for (pin, role) in [
        ("PS1.4", "power_out"),
        ("U1.1", "input"),
        ("U1.2", "input"),
        ("U2.1", "input"),
        ("U2.2", "input"),
        ("U13.4", "output"),
        ("U4.7", "output"),
        ("U4.6", "output"),
        ("U12.1", "output"),
        ("U24.4", "output"),
    ] {
        if ps[pin].3 != role {
            return Err(format!("{pin} wrong role"));
        }
    }
    let loads = ps
        .values()
        .filter(|x| x.1 == "v3v3" && x.3 == "power_in")
        .count();
    if loads != 18
        || ps["J4.3"].2 != "V3V3_FROM_CONTROLLER_3"
        || ps["J4.3"].3 != "power_out"
        || ps
            .iter()
            .any(|(k, x)| k != "J4.3" && x.1 == "v3v3" && matches!(x.3, "power_out" | "output"))
    {
        return Err("3V3 source/load mismatch".into());
    }
    if bom.len() != 343 {
        return Err("wrong fitted quantity".into());
    }
    let mut parts = BTreeSet::new();
    for pin in include_str!("controller.txt")
        .lines()
        .flat_map(|line| line.split_whitespace().skip(1))
    {
        let id = pin.split_once('.').unwrap().0;
        if !parts.insert(id) {
            continue;
        }
        let value = if id == "J4" { "430451600" } else { cs[pin].0 };
        if bom.get(&format!("{id}.-")).map(|x| x.0) != Some(value) {
            return Err(format!("quote mismatch {id}"));
        }
    }
    if parts.len() != 27 {
        return Err("wrong endpoint part count".into());
    }
    Ok(evidence)
}
fn run() -> Result<(), String> {
    let data = fs::read_to_string("pins.tsv").unwrap();
    let reference = check(&data)?;
    fs::write("endpoints.tsv", &reference).unwrap();
    let reject = |changed: &str| {
        if changed == data || check(changed).is_ok_and(|s| s == reference) {
            panic!("mutation escaped");
        }
    };
    for side in ["controller", "section"] {
        for i in 1..=16 {
            let tag = format!("{side}\tpcb\tJ4\t{i}\t");
            let row = data.lines().find(|l| l.starts_with(&tag)).unwrap();
            reject(&data.replace(row, &format!("{row}\n{row}")));
            reject(&data.replace(&format!("{row}\n"), ""));
            let mut f: Vec<_> = row.split('\t').collect();
            f[5] = if i == 3 { "permit" } else { "v3v3" };
            reject(&data.replace(row, &f.join("\t")));
        }
    }
    // Swap net assignments on the schematic and board together. These
    // mutations survive board/schematic parity. Grounds are indistinguishable.
    let mut swaps = 0;
    for side in ["controller", "section"] {
        let mut wires = NETS;
        if side == "controller" {
            wires[0] = "bias_good_j4";
        }
        for i in 0..16 {
            for j in i + 1..16 {
                if wires[i] == wires[j] {
                    continue;
                }
                let mut changed = data.clone();
                for kind in ["pcb", "sch"] {
                    for (a, b) in [(i, j), (j, i)] {
                        let key = format!("{side}\t{kind}\tJ4\t{}\t", a + 1);
                        let old = data.lines().find(|l| l.starts_with(&key)).unwrap();
                        let mut f: Vec<_> = old.split('\t').collect();
                        f[5] = wires[b];
                        changed = changed.replace(old, &f.join("\t"));
                    }
                }
                reject(&changed);
                swaps += 1;
            }
        }
    }
    assert_eq!(swaps, 234);
    println!("Rejected {swaps} unequal-net swaps made on board and schematic together.");
    for (from, to) in [
        ("\tbias_good_j4\t", "\tv15_selv\t"),
        ("\tVP_4\tpower_out", "\tVP_4\tinput"),
        (
            "\tV3V3_FROM_CONTROLLER_3\tpower_out",
            "\tV3V3_FROM_CONTROLLER_3\tpower_in",
        ),
        ("\tVCCI_1_3\tpower_in", "\tVCCI_1_3\tpower_out"),
        (
            "\tU4\t28\tESP32-S3-WROOM-1U-N8\tBIAS_GOOD_RB",
            "\tU4\t28\tESP32-S3-WROOM-1U-N8\tv3v3",
        ),
        (
            "\tL1\t2\tSWPA6045S100MT\tv3v3",
            "\tL1\t2\tSWPA6045S100MT\tsw_3v3",
        ),
        (
            "bom\tR124\t-\tRC0603FR-0710KL",
            "bom\tR124\t-\tRC0603FR-071ML",
        ),
    ] {
        reject(&data.replace(from, to));
    }
    println!("Rejected 96 J4 mutations and seven role, path, label or fitted-part mutations.");
    Ok(())
}
fn main() -> ExitCode {
    if let Err(e) = run() {
        eprintln!("Invalid evidence: {e}");
        return ExitCode::FAILURE;
    }
    println!("BLOCKED: J4 pin 1, stage15b PS1 15 V output vs R8-VIA BIAS_GOOD input. No pairing.");
    if env::args().nth(1).as_deref() == Some("--expect-conflict") {
        ExitCode::SUCCESS
    } else {
        ExitCode::from(3)
    }
}
