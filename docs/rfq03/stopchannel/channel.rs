// U466. This reuses the two-board exporter. Its first argument is the UI.
use std::{collections::BTreeMap, fs};

fn main() {
    let data = fs::read_to_string("pins.tsv").unwrap();
    let mut nets = BTreeMap::new();
    let mut contacts = vec![];
    for line in data.lines() {
        let row: Vec<_> = line.split('\t').collect();
        let [unit, kind, id, pad, value, net, _, _]: [&str; 8] = row.try_into().unwrap();
        let ui = unit == "section";
        assert!(ui || unit == "controller");
        assert!(matches!(kind, "sch" | "pcb"));
        let selected = id == "J7"
            || net == "V5_UI"
            || if ui {
                matches!(id, "SW2" | "R2" | "R5" | "R23" | "C11")
                    || matches!(net, "BTN_STOP_RAW" | "GP1_BTN_STOP" | "int")
            } else {
                matches!(id, "U37" | "U20")
                    || matches!(
                        net,
                        "all_good" | "PERMIT_LATCH" | "RUN_EN" | "permit" | "reset_clock"
                    )
            };
        if !selected {
            continue;
        }
        let board = if ui { "ui" } else { "controller" };
        let by_kind = nets.entry((board, id, pad, value, net)).or_insert([0, 0]);
        by_kind[usize::from(kind == "pcb")] += 1;
    }
    for (&(board, id, pad, value, net), &counts) in &nets {
        let copies = if board == "ui" && id == "SW2" { 2 } else { 1 };
        assert_eq!(
            counts,
            [1, copies],
            "schematic/PCB disagreement on {board} {id}.{pad} {net}"
        );
        contacts.push(format!("{board}\t{id}\t{pad}\t{value}\t{net}\t{copies}\n"));
    }
    let mut matched = 0;
    for board in ["ui", "controller"] {
        let map: Vec<_> = nets
            .keys()
            .filter(|&&(unit, id, ..)| unit == board && id == "J7")
            .collect();
        assert_eq!(map.len(), 12);
        for (i, role) in [
            "V5_UI",
            "V3V3",
            "GND",
            "J7_SCK",
            "GND",
            "J7_MOSI",
            "J7_MISO",
            "GND",
            "J7_CS_OLED_N",
            "J7_DC",
            "GND",
            "J7_CS_EXP_N",
        ]
        .iter()
        .enumerate()
        {
            let net = match (board, *role) {
                ("controller", "GND") => "selv_gnd",
                ("controller", "V3V3") => "v3v3",
                (_, other) => other,
            };
            assert!(nets.contains_key(&(
                board,
                "J7",
                &(i + 1).to_string(),
                "B12B-XH-A(LF)(SN)",
                net
            )));
            matched += 1;
        }
    }
    assert_eq!(matched, 24);
    for key in [
        ("ui", "SW2", "1", "Y31B13136FPLFG", "BTN_STOP_RAW"),
        ("ui", "SW2", "2", "Y31B13136FPLFG", "GND"),
        ("ui", "U1", "11", "MCP23S08-E/SO", "GP1_BTN_STOP"),
        ("ui", "U1", "8", "MCP23S08-E/SO", "int"),
        ("controller", "U16", "1", "TLV76050DBZR", "V5_UI"),
        ("controller", "U24", "4", "SN74LVC14ADR", "all_good"),
        ("controller", "U20", "6", "SN74LVC1G74DCUR", "all_good"),
        ("controller", "U37", "2", "SN74LVC1G08QDBVRQ1", "RUN_EN"),
    ] {
        assert!(nets.contains_key(&key), "{key:?}");
    }
    assert_eq!(
        nets.keys().filter(|k| k.0 == "ui" && k.4 == "int").count(),
        1
    );
    assert_eq!(
        nets.keys().filter(|k| k.0 == "ui" && k.1 == "SW2").count(),
        2
    );
    let header = "Board\tRef\tPin\tNative_value\tNet\tPCB_pad_count\n";
    fs::write("contacts.tsv", format!("{header}{}", contacts.join(""))).unwrap();
    println!(
        "U466 matched {} named terminals on both PCB and schematic. J7 has 12 assigned positions.",
        contacts.len()
    );
}
