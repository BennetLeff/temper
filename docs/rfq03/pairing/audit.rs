//! Isolated historical s57 comparison. Never treats this pair as the root baseline.
use std::collections::{BTreeMap as Map, BTreeSet as Set};
use std::{env, fs};

#[path = "../protection/logic.rs"]
mod logic;
#[path = "../protection/path.rs"]
mod protection;

const PINS: [&str; 16] = [
    "bias_good_j4",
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
const EXTRA: &str = "PERMIT_RB U9.18 U4.29
RUN_EN U37.2 U4.22 R102.1
PERMIT_LATCH U20.5 U37.1 R71.1
permit R103.1
selv_gnd R102.2 R103.2 R71.2 U9.1 U9.19 U37.3
v3v3 U37.5 U9.20";

fn check_board<'a>(data: &'a str, side: &str) -> logic::Pads<'a> {
    let power = side == "section";
    let mut pads = Map::new();
    let mut sch = Map::new();
    let mut refs = Map::new();
    let mut bom = Map::new();
    let mut cpl = Map::new();
    let mut points = Map::new();
    let mut twins = Set::new();
    for line in data.lines() {
        let fields: Vec<_> = line.split('\t').collect();
        let &[board, source, id, n, val, net, _, kind] = fields.as_slice() else {
            panic!("Malformed record")
        };
        assert!(matches!(board, "section" | "controller"));
        if board != side {
            continue;
        }
        let pin = format!("{id}.{n}");
        match source {
            "pcb" if n.is_empty() => assert!(net.is_empty()),
            "pcb" if power && id.starts_with("TP") => {
                assert!(
                    n == "1" && net == val && !net.is_empty() && points.insert(id, net).is_none()
                );
            }
            "pcb" => {
                if let Some(prior) = pads.insert(pin.clone(), (val, net)) {
                    assert!(
                        power && prior == (val, net) && twins.insert(pin),
                        "unexpected repeated pad"
                    );
                }
            }
            "sch" => {
                assert!(sch.insert(pin, (val, net)).is_none());
                if let Some(prev) = refs.insert(id, val) {
                    assert_eq!(prev, val);
                }
                if power && net == "v3v3" && id != "J4" {
                    assert!(!matches!(kind, "output" | "power_out"));
                }
                if power
                    && matches!(
                        (id, n),
                        ("U40", "4")
                            | ("U13", "4")
                            | ("U12", "1")
                            | ("U24", "4")
                            | ("U4", "6" | "7")
                    )
                {
                    assert_eq!(kind, "output");
                }
            }
            "bom" => assert!(bom.insert(id, (val, net)).is_none()),
            "cpl" => assert!(cpl.insert(id, (val, net)).is_none()),
            _ => panic!("bad input"),
        }
    }
    if power {
        assert_eq!(
            twins.iter().map(String::as_str).collect::<Vec<_>>(),
            ["C151.2", "C152.2", "C21.2", "C22.2", "C23.2", "F1.1", "F1.2"]
        );
        assert_eq!(points.len(), 59);
        for i in 1..=59 {
            assert!(points.contains_key(format!("TP{i}").as_str()));
        }
        assert!(!refs.contains_key("PS1"));
    } else {
        assert!(points.is_empty() && twins.is_empty());
    }
    let counts = (pads.len(), refs.len(), bom.len(), cpl.len());
    assert_eq!(
        counts,
        if power {
            (1046, 374, 371, 374)
        } else {
            (1061, 344, 343, 343)
        }
    );
    for (pin, expected) in &sch {
        assert_eq!(pads.get(pin), Some(expected), "{side} {pin}");
    }
    assert_eq!(pads.len(), sch.len());
    // Require every change of value and every deliberate omission on this exact job.
    let mut expected = refs.clone();
    for row in include_str!("deltas.txt").lines() {
        let mut f = row.split_whitespace();
        if f.next() != Some(side) {
            continue;
        }
        let (old, new) = (f.next().unwrap(), f.next().unwrap());
        for id in f {
            assert_eq!(expected.remove(id), Some(old));
            if new != "-" {
                expected.insert(id, new);
            }
        }
    }
    assert_eq!(expected.len(), bom.len());
    for (id, value) in &expected {
        assert_eq!(bom.get(id).map(|x| x.0), Some(*value), "{side} {id} value");
        assert!(cpl.contains_key(id), "{side} {id} placement");
    }
    if power {
        for id in ["BR1", "F1", "RV1"] {
            assert!(cpl.contains_key(id) && !bom.contains_key(id));
        }
    }
    assert_eq!(cpl["J4"], ("Top", "THT"));
    let selected: &[(&str, &str, &str)] = if power {
        &[
            ("J4", "0430451612", "C491447"),
            ("R135", "0603WAF1003T5E", "C25803"),
            ("U46", "SN74LVC1G132DBVR", "C403723"),
            ("U40", "SN74LVC1G17DBVR", "C7836"),
            ("R146", "RC1206FR-07220KL", "C130275"),
        ]
    } else {
        &[
            ("J4", "430451600", "C277731"),
            ("R124", "RC0603FR-0710KL", "C98220"),
            ("R123", "RC0603FR-071ML", "C105578"),
            ("C97", "CL10C102JB8NNNC", "C163508"),
            ("U4", "ESP32-S3-WROOM-1U-N8", "C2980297"),
            ("U37", "SN74LVC1G08QDBVRQ1", "C840098"),
            ("U9", "SN74LVC244APWR", "C7668"),
        ]
    };
    for &(id, value, code) in selected {
        assert_eq!(bom[id], (value, code), "{side} {id} identity");
    }
    let groups = if power {
        include_str!("s57.txt").to_string()
    } else {
        format!("{}\n{EXTRA}", include_str!("../interface/controller.txt"))
    };
    let mut expected_nets: Map<&str, Set<&str>> = Map::new();
    for row in groups.lines().filter(|s| !s.is_empty()) {
        let mut f = row.split_whitespace();
        let net = f.next().unwrap();
        for pin in f {
            assert_eq!(pads[pin].1, net, "{side} {pin} role");
            assert!(expected_nets.entry(net).or_default().insert(pin));
        }
    }
    for net in if power {
        &[
            "bias_good",
            "bias_good_j4",
            "hsb_good",
            "hb_rx",
            "hb_hold",
            "hb_bufo",
            "hb_s",
            "hb_m",
            "hb_x",
            "permit",
        ][..]
    } else {
        &["bias_good_j4", "BIAS_GOOD_RB", "PERMIT_RB", "permit"][..]
    } {
        let found: Set<_> = pads
            .iter()
            .filter_map(|(id, x)| (x.1 == *net).then_some(id.as_str()))
            .collect();
        assert_eq!(found, expected_nets[net], "{side} {net} unexpected branch");
    }
    for (i, net) in PINS.iter().enumerate() {
        assert_eq!(&pads[&format!("J4.{}", i + 1)].1, net);
    }
    assert_eq!(pads.keys().filter(|x| x.starts_with("J4.")).count(), 16);
    // Include the PCB-only test points when checking for extra branches.
    for (id, net) in points {
        assert!(pads.insert(format!("{id}.1"), (net, net)).is_none());
    }
    protection::check(side, &pads, &bom);
    if power {
        for (id, mpn, catalog) in [
            ("F2", "3403.0279.23", "C3163739"),
            ("R130", "AC05000001507JAC00", "C1382388"),
            ("J11", "B2P3-VH-H(LF)(SN)", "C160900"),
        ] {
            assert_eq!(bom[id], (mpn, catalog), "tap part {id}");
        }
        assert_eq!(pads["F2.1"].1, "l_filt", "tap input");
        assert_eq!(pads["J11.2"].1, "n_filt", "tap return");
        for (net, pair) in [
            ("blw_l", ["F2.2", "R130.1"]),
            ("blw_lr", ["J11.1", "R130.2"]),
        ] {
            let endpoints: Vec<_> = pads
                .iter()
                .filter_map(|(id, p)| (p.1 == net).then_some(id.as_str()))
                .collect();
            assert_eq!(endpoints, pair, "tap series {net}");
        }
        println!("Archived F2, R130 and J11 series path verified against pads and order BOM.");
    }
    println!("{side}: {} schematic pins agree with numbered pads, {} BOM references, {} placement rows. {} role checks.",counts.0,counts.2,counts.3,expected_nets.values().map(Set::len).sum::<usize>());
    pads
}

// A detached harness has no common board returns. Require the identity matrix,
// even where a pair of conductors would have the same signal name on a board.
fn wiring(s: &str) -> bool {
    let mut rows = s.lines();
    for i in 0..16 {
        let Some(row) = rows.next() else { return false };
        if row.len() != 16
            || row
                .bytes()
                .enumerate()
                .any(|(j, b)| b != if i == j { b'1' } else { b'0' })
        {
            return false;
        }
    }
    rows.next().is_none()
}
fn challenge() {
    let render = |m: [[u8; 16]; 16]| {
        m.iter()
            .map(|row| std::str::from_utf8(row).unwrap())
            .collect::<Vec<_>>()
            .join("\n")
    };
    let mut good = [[b'0'; 16]; 16];
    for (i, row) in good.iter_mut().enumerate() {
        row[i] = b'1';
    }
    assert!(wiring(&render(good)));
    let (mut swaps, mut same, mut bridges) = (0, 0, 0);
    for i in 0..16 {
        let mut missing = good;
        missing[i][i] = b'0';
        assert!(!wiring(&render(missing)));
        for j in i + 1..16 {
            let mut cross = good;
            cross.swap(i, j);
            assert!(!wiring(&render(cross)));
            swaps += 1;
            if PINS[i] == PINS[j] {
                same += 1;
            }
            let mut short = good;
            short[i][j] = b'1';
            short[j][i] = b'1';
            assert!(!wiring(&render(short)));
            bridges += 1;
        }
    }
    assert_eq!((swaps, same, bridges), (120, 3, 120));
    for bad in [
        render(good).replace('1', "X"),
        render(good) + "\n0",
        render(good)[1..].to_owned(),
    ] {
        assert!(!wiring(&bad));
    }
    println!("Synthetic harness: rejected 16 opens, {swaps} swaps (including {same} return pairs), {bridges} bridges, 3 malformed records.");
}
fn main() {
    let data = fs::read_to_string("pins.tsv").unwrap();
    let power = check_board(&data, "section");
    let controller = check_board(&data, "controller");
    logic::exercise(&power, &controller);
    challenge();
    if let Some(path) = env::args().nth(1) {
        assert!(
            wiring(&fs::read_to_string(path).unwrap()),
            "HOLD: continuity matrix"
        );
        println!(
            "Saved matrix has only the 16 same-number paths. Measurement validity unverified."
        );
    }
    println!("Historical s57 and R8-VIA: all 16 J4 names agree. No physical or operating release.");
}
