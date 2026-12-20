// Match the U806 circuit against Atopile, KiCad XML and the numbered PCB pads.
// The two external contactors appear in the first two exports only.
#[path = "../j4fowner/net.rs"]
mod net;
use std::{
    collections::{BTreeMap, BTreeSet},
    fs,
};
type Table = BTreeMap<String, String>;

fn read(name: &str) -> String {
    fs::read_to_string(name).unwrap()
}
fn table(name: &str) -> Table {
    let mut rows = Table::new();
    for row in read(name).lines() {
        let (k, v) = row.split_once('\t').unwrap();
        assert!(rows.insert(k.into(), v.into()).is_none(), "duplicate {k}");
    }
    rows
}
fn compare(label: &str, expected: &Table, actual: &Table) -> Result<(), String> {
    for (k, v) in expected {
        if actual.get(k) != Some(v) {
            return Err(format!("{label} {k} expected {v}, got {:?}", actual.get(k)));
        }
    }
    if let Some(k) = actual.keys().find(|k| !expected.contains_key(*k)) {
        return Err(format!("{label} unexpected {k}"));
    }
    Ok(())
}

fn board_targets(parts: &mut Table, pins: &mut Table) {
    // K1.2 to K2.1 is entirely external. The mirror contacts share their
    // respective coil positives at the harness end, not via extra PCB pads.
    for (pin, name) in [
        ("K1.2", "series_mid"),
        ("K2.1", "series_mid"),
        ("K1.5", "field_24"),
        ("K2.5", "field_24"),
    ] {
        assert_eq!(pins.remove(pin).unwrap(), name);
    }
    for k in ["K1", "K2"] {
        assert_eq!(
            parts.remove(k).unwrap(),
            "LC1D18BL\tHarness:External_1L1_2T1_A1_A2_21_22"
        );
    }
    let ends = [
        "K2.2", "K1.1", "K1.3", "K1.4", "K1.6", "K2.3", "K2.4", "K2.6", "supply", "supply",
    ];
    for (i, row) in include_str!("harness.tsv").lines().enumerate() {
        let fields: Vec<_> = row.split_whitespace().collect();
        let [tp, n, dest] = fields[..] else {
            panic!("bad harness row")
        };
        let id = format!("TP{}", 38 + i);
        assert_eq!(tp, format!("{id}.1"));
        assert_eq!(dest, ends[i]);
        match i {
            8 => assert_eq!(n, "field_24"),
            9 => assert_eq!(n, "field_ret"),
            _ => assert_eq!(pins.remove(dest).unwrap(), n, "harness {dest}"),
        }
        let class = if i < 2 { "AC" } else { "Field" };
        assert!(pins.insert(tp.into(), n.into()).is_none());
        assert!(parts
            .insert(id, format!("{n}\ttemper:{class}_Link_ReviewOnly"))
            .is_none());
    }
    assert_eq!((parts.len(), pins.len()), (481 + 10, 1426 - 12 + 10));
    // TP14–17 now observe the qualified signals downstream of the interlock.
    let probes = [
        "leg_a-out_l",
        "n_ls",
        "v15_ls",
        "v24_raw",
        "ocp_node",
        "hot5",
        "bus_fault_hot",
        "n_ha",
        "p_ha",
        "n_hb",
        "p_hb",
        "v15_selv",
        "v3v3",
        "g_ha",
        "g_la",
        "g_hb",
        "permit_safe",
        "bias_bad",
        "bus_fault",
        "ct_mon",
        "n_ls",
        "leg_ret",
        "leg_ret",
        "n_ls",
        "ocp_kelvin_p",
        "ocp_kelvin_p",
        "ocp_kelvin_p",
        "sw_a",
        "sw_a",
        "sw_b",
        "sw_b",
        "selv_gnd",
        "selv_gnd",
        "selv_gnd",
        "selv_gnd",
        "selv_gnd",
        "selv_gnd",
    ];
    for (i, n) in probes.into_iter().enumerate() {
        let id = format!("TP{}", i + 1);
        assert!(pins.insert(format!("{id}.1"), n.into()).is_none());
        assert!(parts
            .insert(id, format!("{n}\tTestPoint_Pad_D1.0mm"))
            .is_none());
    }
    for i in 1..=7 {
        let value = if i == 1 { "M3" } else { "M3 NYLON ONLY" };
        assert!(parts
            .insert(format!("H{i}"), format!("{value}\tMountingHole_3.2mm_M3"))
            .is_none());
    }
    for i in 1..=3 {
        assert!(parts
            .insert(format!("FID{i}"), "FIDUCIAL\tFiducial_1mm_Mask3mm".into())
            .is_none());
    }
    assert_eq!((parts.len(), pins.len()), (538, 1461));
    for (n, list) in [
        ("v15_selv", "PS1.4 F2.1 TP12.1"),
        ("bias_good", "J4.1 R154.2"),
        ("permit", "J4.9 R152.1 U59.2"),
        ("permit_safe", "TP17.1 U55.4 R6.1 R14.1"),
        ("bridge_feed", "BR1.2 TP38.1"),
        ("l_filt", "C2.1 C3.1 J3.1 L1.4 PS1.1 R67.1 TP39.1"),
        ("series_mid", ""),
    ] {
        let got: BTreeSet<_> = pins
            .iter()
            .filter(|(_, v)| *v == n)
            .map(|(k, _)| k.as_str())
            .collect();
        assert_eq!(got, list.split_whitespace().collect(), "{n}");
    }
}

fn main() -> Result<(), String> {
    let mut parts = table("../Temper-Shutdown-Study/new.tsv");
    let mut pins = table("../Temper-Shutdown-Study/pins.tsv");
    assert_eq!((parts.len(), pins.len()), (483, 1426));
    let ps2 = parts.get_mut("PS2").unwrap();
    assert_eq!(
        ps2,
        "MPM-20-24\tConverter_ACDC:Converter_ACDC_MeanWell_IRM-20-xx_THT\t-"
    );
    *ps2 = "MPM-30-24\tConverter_ACDC:MPM30_ReviewOnly\t-".into();
    let r = parts.get_mut("R159").unwrap();
    assert_eq!(
        r,
        "RC1206FR-07220KL\tResistor_SMD:R_1206_3216Metric\t220kohm"
    );
    *r = "RC2512FK-07220KL\tResistor_SMD:R_2512_6332Metric\t220kohm".into();
    compare("part", &parts, &table("new.tsv"))?;
    let mut compiled = net::pins(&read("build/default.net"), &read("new.tsv"), 277);
    // The two compiler aliases are permitted only for these exact five-pin nets.
    for (alias, label) in [("a", "leg_a-driver_dis"), ("b", "leg_b-driver_dis")] {
        assert!(!compiled.values().any(|n| n == label));
        assert_eq!(compiled.values().filter(|n| n.as_str() == alias).count(), 5);
        for n in compiled.values_mut().filter(|v| *v == alias) {
            *n = label.into();
        }
    }
    compare("Atopile pin", &pins, &compiled)?;
    for part in parts.values_mut() {
        part.truncate(part.rfind('\t').unwrap());
    }
    compare("KiCad part", &parts, &table("xml-parts.tsv"))?;
    compare("KiCad pin", &pins, &table("xml-pins.tsv"))?;
    println!("483 parts, 277 nets, 1426 terminals matched U806 with the PS2 and R159 substitutions in Atopile and KiCad XML.");
    board_targets(&mut parts, &mut pins);
    let mut bodies = Table::new();
    let mut pads = Table::new();
    let mut repeated = BTreeMap::new();
    let mut supply = BTreeMap::new();
    let dump = read("dump");
    let mut rows = dump.lines();
    let opens = rows
        .next()
        .unwrap()
        .strip_prefix("unconnected ")
        .unwrap()
        .parse::<usize>()
        .unwrap();
    for row in rows {
        let fields: Vec<_> = row.split('\t').collect();
        match fields[..] {
            ["body", id, _, _, _, value, fp] => assert!(
                bodies.insert(id.into(), format!("{value}\t{fp}")).is_none(),
                "duplicate body {id}"
            ),
            ["pin", pin, n, x, y, d] => {
                if let Some(id) = pin.strip_prefix("PS2.") {
                    let xy = (
                        x.parse::<i64>().unwrap(),
                        y.parse::<i64>().unwrap(),
                        d.parse::<i64>().unwrap(),
                    );
                    assert!(supply.insert(id, xy).is_none());
                    if id.is_empty() {
                        assert!(n.is_empty(), "PS2 reservation is not an electrical pad");
                        continue;
                    }
                }
                if let Some(previous) = pads.insert(pin.into(), n.into()) {
                    assert_eq!(n, previous, "inconsistent parallel pad {pin}");
                    *repeated.entry(pin).or_insert(0) += 1;
                }
            }
            ["zone", ..] => (),
            _ => panic!("unrecognized board row"),
        }
    }
    compare("Board part", &parts, &bodies)?;
    compare("Board pin", &pins, &pads)?;
    assert_eq!(
        repeated,
        BTreeMap::from([
            ("F1.1", 1),
            ("F1.2", 1),
            ("J2.1", 3),
            ("J5.1", 3),
            ("J7.1", 3),
            ("J8.1", 3),
            ("J9.1", 3),
            ("J10.1", 3),
        ])
    );
    let (x, y, _) = supply["1"];
    assert_eq!(
        supply,
        BTreeMap::from([
            ("", (x, y + 5_500_000, 2_200_000)),
            ("1", (x, y, 1_600_000)),
            ("2", (x, y + 30_000_000, 1_600_000)),
            ("3", (x + 61_500_000, y + 9_000_000, 1_600_000)),
            ("4", (x + 61_500_000, y, 1_600_000)),
        ])
    );
    println!("481 board components, 47 test or harness points, 10 mechanical features. 1481 numbered pads on 1461 logical pins. KiCad opens: {opens}.");
    // Challenge every on-board pin including each qualifier and harness bypass.
    for (id, n) in &pins {
        let bad = match id.as_str() {
            "BR1.2" | "TP38.1" | "PS2.1" => "l_filt",
            "J4.1" => "v15_selv",
            "TP17.1" | "R6.1" | "R14.1" => "permit",
            "U1.1" => "pwm_ha",
            "U1.2" => "pwm_la",
            "U2.1" => "pwm_hb",
            "U2.2" => "pwm_lb",
            _ => "wrong",
        };
        pads.insert(id.clone(), bad.into());
        assert!(
            compare("Board pin", &pins, &pads).is_err(),
            "accepted {id} on {bad}"
        );
        pads.insert(id.clone(), n.clone());
    }
    println!("Rejected 1461 board pin mutations, including J4.1 supply restoration and bridge, permit and PWM bypasses.");
    Ok(())
}
