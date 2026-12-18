//! Compare each recorded observation by area, scope and item. A matching hold is intentional.
use std::{collections::BTreeMap, env, fs};

type Key<'a> = (&'a str, &'a str, &'a str);
type Values<'a> = [&'a str; 3];
type Table<'a> = BTreeMap<Key<'a>, Values<'a>>;

fn read(input: &str) -> Result<Table<'_>, String> {
    let mut lines = input.lines();
    if lines.next() != Some("Area\tScope\tItem\tStatus\tEvidence\tNext check") {
        return Err("missing header".into());
    }
    let mut rows = Table::new();
    for (index, line) in lines.enumerate() {
        let fields: Vec<_> = line.split('\t').collect();
        if fields.len() != 6
            || fields
                .iter()
                .any(|v| v.trim().is_empty() || v.contains('\r'))
        {
            return Err(format!("invalid row {}", index + 2));
        }
        let key = (fields[0], fields[1], fields[2]);
        if rows
            .insert(key, [fields[3], fields[4], fields[5]])
            .is_some()
        {
            return Err(format!("duplicate {key:?}"));
        }
    }
    Ok(rows)
}

fn check(rows: &Table) {
    let count = |area: &str, scope: &str, status: &str| {
        rows.iter()
            .filter(|((a, s, _), v)| {
                *a == area
                    && (scope.is_empty() || *s == scope)
                    && (status.is_empty() || v[0] == status)
            })
            .count()
    };
    for (scope, total, features) in [
        ("Stage15b", 398, 47),
        ("U61", 446, 72),
        ("R8", 347, 4),
        ("UI", 54, 7),
        ("Tab", 9, 3),
    ] {
        assert_eq!(count("Footprints", scope, ""), total, "{scope}");
        assert_eq!(count("Footprints", scope, "Feature"), features, "{scope}");
    }
    for (a, status, n) in [
        ("Connector nets", "", 33),
        ("Pin pairs", "", 54),
        ("Pin pairs", "Blocked", 1),
        ("Rule coverage", "", 15),
        ("DRC warnings", "Review", 30),
        ("Edge limits", "Review", 31),
        ("R8 connectors", "Blocked", 4),
        ("Route ends", "", 50),
        ("Route changes", "Review", 4),
        ("R8 proximity", "Review", 8),
        ("Access columns", "Screened", 3),
        ("Fit findings", "Blocked", 5),
        ("Intended contacts", "Review", 38),
        ("Enclosure", "", 228),
        ("Prior ledger", "Review", 92),
        ("Ledger gaps", "Review", 211),
        ("Layout checks", "Review", 17),
        ("Assumptions", "", 19),
    ] {
        assert_eq!(count(a, "", status), n, "{a} {status}");
    }
    assert_eq!(
        rows[&("Pin pairs", "Stage15b / R8", "J4.1 to J4.1")][..2],
        ["Blocked", "v15_selv → bias_good_j4"]
    );
    for ref_ in ["J9", "J12", "J14", "J15"] {
        assert_eq!(rows[&("R8 connectors", "R8", ref_)][0], "Blocked");
    }
    for ref_ in ["U14", "U21"] {
        assert_eq!(rows[&("Footprints", "R8", ref_)][0], "Blocked");
    }
    assert_eq!(rows.len(), 2106);
}

fn compare(reference: &Table, candidate: &Table) -> Result<(), String> {
    if reference.len() != candidate.len() {
        return Err("different number of records".into());
    }
    for ((key, value), (other, v)) in reference.iter().zip(candidate) {
        if key != other || value != v {
            return Err(format!("changed {key:?}"));
        }
    }
    Ok(())
}

fn main() {
    let args: Vec<_> = env::args().collect();
    let pinned = fs::read_to_string(&args[1]).unwrap();
    let fresh = fs::read_to_string(&args[2]).unwrap();
    let reference = read(&pinned).unwrap();
    let rows = read(&fresh).unwrap();
    check(&rows);
    compare(&reference, &rows).unwrap();
    assert!(pinned == fresh, "order or line endings changed");
    let data = fresh
        .replace('&', "&amp;")
        .replace('<', "&lt;")
        .replace('>', "&gt;");
    fs::write(
        &args[3],
        include_str!("report.html.in").replace("{{ROWS}}", &data),
    )
    .unwrap();
    println!(
        "Matched {} keyed records. Stage15b / R8 blocked. Manufacturing hold remains.",
        rows.len()
    );
}

#[test]
fn malformed() {
    let file = include_str!("coverage.tsv");
    let first = file.lines().nth(1).unwrap();
    assert!(read(&format!("{file}{first}\n")).is_err());
    assert!(read(&format!("{file}{first}\textra\n")).is_err());
    assert!(read(&file.replacen("Next check", "", 1)).is_err());
    assert!(read(&file.replacen("Screened", "", 1)).is_err());
}

#[test]
fn omissions_and_changed_cells() {
    let reference = read(include_str!("coverage.tsv")).unwrap();
    check(&reference);
    let mut candidate = reference.clone();
    for (key, value) in &reference {
        candidate.remove(key);
        assert!(compare(&reference, &candidate).is_err());
        for i in 0..3 {
            let mut v = *value;
            v[i] = "altered";
            candidate.insert(*key, v);
            assert!(compare(&reference, &candidate).is_err());
        }
        candidate.insert(*key, *value);
    }
    assert_eq!(candidate, reference);
}
