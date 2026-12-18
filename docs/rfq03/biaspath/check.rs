// Role and steady-state checks only. Run after U34 checks the same export.
use std::collections::{BTreeMap, BTreeSet};
use std::fs;

type Board = BTreeMap<String, (String, String)>; // endpoint -> (net, MPN)
type Export = BTreeMap<(String, String), Board>;
fn load() -> Export {
    let mut boards = Export::new();
    for line in fs::read_to_string("pins.tsv").unwrap().lines() {
        let f: Vec<_> = line.split('\t').collect();
        assert_eq!(f.len(), 8);
        if f[1] == "bom" || f[3].is_empty() {
            continue;
        }
        let key = (f[0].to_owned(), f[1].to_owned());
        let pin = format!("{}.{}", f[2], f[3]);
        let entry = (f[5].to_owned(), f[4].to_owned());
        if let Some(old) = boards
            .entry(key)
            .or_default()
            .insert(pin.clone(), entry.clone())
        {
            assert_eq!(old, entry, "multiple roles on {pin}");
        }
    }
    boards
}
fn source<'a>(db: &'a Export, board: &str, kind: &str) -> &'a Board {
    &db[&(board.into(), kind.into())]
}
fn paths(db: &Export) -> Result<usize, String> {
    let mut checked = 0;
    for rule in include_str!("paths.txt")
        .lines()
        .filter(|l| !l.starts_with('#'))
    {
        let f: Vec<_> = rule.split_whitespace().collect();
        let pcb = source(db, f[0], "pcb");
        let sch = source(db, f[0], "sch");
        assert!(matches!(f[1], "=" | "+"));
        for (kind, board) in [("pcb", pcb), ("sch", sch)] {
            let want: BTreeSet<_> = f[3..]
                .iter()
                .copied()
                .filter(|pin| kind == "pcb" || !pin.starts_with("TP"))
                .collect();
            let got: BTreeSet<_> = board
                .iter()
                .filter(|(_, v)| v.0 == f[2])
                .map(|(pin, _)| pin.as_str())
                .collect();
            if !want.is_subset(&got) || (f[1] == "=" && want != got) {
                return Err(format!("{kind} {rule}, found {got:?}"));
            }
            for pin in want {
                if kind == "sch" && pcb.get(pin) != sch.get(pin) {
                    return Err(format!("PCB/schematic mismatch {} {pin}", f[0]));
                }
                checked += 1;
            }
        }
    }
    // Changing a gate's polarity or an isolator's default invalidates the model
    // even if both design files agree on every net.
    let power = source(db, "section", "sch");
    for (pins, mpn) in [
        ("U29.1 U30.1 U31.1", "LM339BIDR"),
        ("U32.13 U33.13 U34.13", "ISO7710DWR"),
        ("U25.4 U13.4", "SN74LVC1G332DBVR"),
        ("U40.4", "SN74LVC1G17DBVR"),
        ("U22.4 U23.4", "SN74LVC1G32DBVR"),
        ("Q1.1 Q4.1", "AO3400A"),
        ("U1.5 U2.5", "UCC21550BDWKR"),
    ] {
        for pin in pins.split_whitespace() {
            if power[pin].1 != mpn {
                return Err(format!("unexpected part {pin}"));
            }
        }
    }
    Ok(checked)
}
fn mutation_tests(db: &Export) {
    // Change both exports together so agreement between them cannot mask a fault.
    let tests = [
        ("U32.13", "open"),
        ("U25.3", "bias_hb_bad"),
        ("U34.14", "selv_gnd"),
        ("U30.3", "n_ha"),
        ("U30.12", "p_ha"),
        ("U23.2", "selv_gnd"),
        ("U13.1", "bias_bad"),
        ("J4.1", "bias_good_j4"),
        ("TP18.1", "permit"),
        ("J4.3", "v15_selv"),
        ("J4.15", "v3v3"),
        ("U40.4", "invert"),
    ];
    for (pin, new) in tests {
        let mut changed = db.clone();
        for ((name, _), board) in &mut changed {
            if name != "section" {
                continue;
            }
            if let Some(entry) = board.get_mut(pin) {
                if new == "invert" {
                    entry.1 = "INVERTER".into();
                } else {
                    entry.0 = new.into();
                }
            }
        }
        assert!(paths(&changed).is_err(), "accepted {pin} -> {new}");
    }
    println!(
        "Rejected {} source mutations including monitor loss, rail errors and inverted buffer.",
        tests.len()
    );
}
fn roles(board: &Board) -> Vec<&str> {
    (1..=16)
        .map(|i| board[&format!("J4.{i}")].0.as_str())
        .collect()
}
// Each contact can be used at most once. Prune a permutation immediately
// whenever the next wire would have a different electrical role.
fn count(power: &[&str], ctrl: &[&str], used: u16) -> usize {
    let Some((role, remaining)) = ctrl.split_first() else {
        return 1;
    };
    power
        .iter()
        .enumerate()
        .filter(|(i, p)| used & (1 << i) == 0 && *p == role)
        .map(|(i, _)| count(power, remaining, used | (1 << i)))
        .sum()
}
fn matching(db: &Export) {
    let power = roles(source(db, "section", "pcb"));
    let ctrl = roles(source(db, "controller", "pcb"));
    assert_eq!(count(&power, &ctrl, 0), 0);
    let mut deletions = Vec::new();
    let mut substitutions = Vec::new();
    for i in 0..16 {
        let mut subset = ctrl.clone();
        subset.remove(i);
        let n = count(&power, &subset, 0);
        if n > 0 {
            deletions.push((i + 1, n));
        }
        let mut proposed = power.clone();
        proposed[i] = "bias_good_j4";
        let n = count(&proposed, &ctrl, 0);
        if n > 0 {
            substitutions.push((i + 1, n));
        }
    }
    assert_eq!(deletions, [(1, 6)]);
    assert_eq!(substitutions, [(1, 6)]);
    assert_eq!(power[0], "v15_selv");
    assert_eq!(ctrl[0], "bias_good_j4");
    println!("J4 role matches 0 full, 15/16 maximum. Only dropping controller J4.1 leaves 6 permutations.");
    println!("Only replacing the stage15b J4.1 role could match 16/16. The 6 permutations differ by returns.");
}
fn cases() {
    let mut rows=String::from("permit\tls_bad\tha_bad\thb_bad\tbus_fault\theartbeat_valid_required_model_only\tbias_bad\tideal_dis\trequired_good\n");
    let mut mismatches = [0; 6];
    for i in 0u8..64 {
        let bit = |n: u8| (i >> n) & 1;
        let (permit, ls, ha, hb, bus, heartbeat) = (bit(5), bit(4), bit(3), bit(2), bit(1), bit(0));
        let bad = ls | ha | hb;
        let dis = (1 - permit) | bad;
        let required = u8::from(permit == 1 && heartbeat == 1 && [ls, ha, hb] == [0; 3]);
        let proxies = [
            bad,
            1 - bad,
            permit,
            1 - bus,
            1 - dis,
            permit & (1 - bad) & heartbeat,
        ];
        for (n, proxy) in proxies.iter().enumerate() {
            mismatches[n] += usize::from(*proxy != required);
        }
        rows.push_str(&format!(
            "{permit}\t{ls}\t{ha}\t{hb}\t{bus}\t{heartbeat}\t{bad}\t{dis}\t{required}\n"
        ));
    }
    assert_eq!(mismatches, [58, 6, 30, 32, 2, 0]);
    fs::write("cases.tsv", rows).unwrap();
    println!("64 settled contract cases. Mismatches for BAD, !BAD, PERMIT, !BUS_FAULT, !DIS and qualified model: {mismatches:?}.");
}
fn main() {
    let db = load();
    println!(
        "{} PCB and schematic endpoint checks passed.",
        paths(&db).unwrap()
    );
    mutation_tests(&db);
    matching(&db);
    cases();
    println!("BLOCKED. Keep J4 disconnected. No manufacturing or power authorization.");
}
