// Settled C39 logic for the archived R8 controller only. Pin names are
// checked against both exports. The parent pairing audit checks full parity.
use std::collections::BTreeMap;

fn check() {
    let data = std::fs::read_to_string("pins.tsv").unwrap();
    let mut pins = BTreeMap::new();
    let mut bom = BTreeMap::new();
    for line in data.lines() {
        let fields: Vec<_> = line.split('\t').collect();
        let &[side, source, id, n, value, net, _, _] = fields.as_slice() else {
            panic!("bad pin row")
        };
        if source == "bom" {
            assert!(bom.insert((side, id), (value, net)).is_none());
        } else if side == "controller" && matches!(source, "pcb" | "sch") && !n.is_empty() {
            assert!(pins.insert((source, format!("{id}.{n}")), net).is_none());
        }
    }
    for (side, parts, mpn, code) in [
        ("section", "U22 U23", "SN74LVC1G00DBVR", "C7826"),
        ("controller", "U42", "SN74LVC74APWR", "C350561"),
        ("controller", "U43", "SN74LVC1G86DBVR", "C402161"),
        ("controller", "U44", "SN74LVC1G32DBVR", "C10096"),
        ("controller", "U45 U46", "SN74LVC1G14DBVR", "C7835"),
        ("controller", "R72", "RC0603JR-070RL", "C95177"),
        ("controller", "R73", "RC0603FR-07100KL", "C14675"),
        ("controller", "R74 R75", "RC0603FR-0710KL", "C98220"),
        ("controller", "U8", "TCA9555PWR", "C465732"),
    ] {
        for id in parts.split_whitespace() {
            assert_eq!(bom[&(side, id)], (mpn, code), "part {id}");
        }
    }
    let mut checked = 0;
    for line in include_str!("phase-pins.txt").lines() {
        let mut cols = line.split_whitespace();
        let expected = cols.next().unwrap();
        for id in cols {
            for source in ["pcb", "sch"] {
                assert_eq!(
                    pins.remove(&(source, id.into())),
                    Some(expected),
                    "pin {id} on {source}"
                );
            }
            checked += 1;
        }
    }
    println!("R8 phase path verified on {checked} pins in both exports and 12 order identities including s57 U22/U23.");
}

// Q1 presets high and Q2 clears low with RUN_EN low. With pads forced low,
// neither inverted command produces a new rising clock edge. After release
// the first leg-A turn-off may be HA or LA. Stop at the first fault.
fn first_fault(ha_first: bool, ct_bits: u8, edges: u8) -> Option<u8> {
    let (mut q1, mut q2) = (true, false);
    for i in 0..edges {
        let sign = ct_bits & (1 << i) != 0; // fitted R72 makes U43.B low
        if ha_first == (i % 2 == 0) {
            q1 = sign;
        } else {
            q2 = sign;
        }
        if !q1 || q2 {
            return Some(i + 1);
        }
    }
    None
}

fn main() {
    check();
    for ha_first in [true, false] {
        let mut count = [0; 9];
        for bits in 0..=255u8 {
            assert_eq!(first_fault(ha_first, bits, 0), None);
            let trip = first_fault(ha_first, bits, 8);
            let expected = if ha_first { 0x55u8 } else { 0xaa };
            let differences = bits ^ expected;
            assert_eq!(
                trip,
                (differences != 0).then_some(differences.trailing_zeros() as u8 + 1)
            );
            count[trip.unwrap_or(0) as usize] += 1;
        }
        assert_eq!(count, [1, 128, 64, 32, 16, 8, 4, 2, 1]);
        let low = first_fault(ha_first, 0, 8).unwrap();
        let high = first_fault(ha_first, 255, 8).unwrap();
        let first = if ha_first { "HA" } else { "LA" };
        println!("{first} first: static LOW trips at edge {low}, HIGH at {high}. No trip in 1/256 sign histories over eight edges.");
    }
}
