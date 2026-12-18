// Offline RFQ03 replay. All input files are pinned by check.sh.
use std::{
    collections::{BTreeMap, BTreeSet},
    fs,
};

fn rows(s: &str) -> impl Iterator<Item = Vec<&str>> {
    s.lines().skip(1).map(|line| line.split('\t').collect())
}

fn csv(s: &str) -> String {
    assert!(!s.contains('"'));
    if s.contains(',') {
        format!("\"{s}\"")
    } else {
        s.to_owned()
    }
}

fn main() {
    let catalog = include_str!("../panel/stock.tsv");
    let prior: BTreeMap<_, _> = rows(catalog).map(|r| (r[0], r)).collect();
    let req = fs::read_to_string("requirements.tsv").unwrap();
    let mut demand = BTreeMap::new();
    let mut jobs = 0;
    let mut refs = 0;
    let mut faces = 0;
    for (job, prefix, count) in [
        ("r8", "r8/REVIEW", 3),
        ("ui", "ui/REVIEW-ui", 2),
        ("tab", "tab/REVIEW-tab", 4),
    ] {
        let bom = fs::read_to_string(format!("{prefix}-bom.csv")).unwrap();
        let cpl = fs::read_to_string(format!("{prefix}-cpl.csv")).unwrap();
        let mut parts: BTreeSet<_> = bom.lines().skip(1).map(str::to_owned).collect();
        assert_eq!(parts.len() + 1, bom.lines().count());
        // The pinned placement lists contain no quoted fields.
        assert!(!cpl.contains('"'));
        let mut positions = BTreeMap::new();
        for line in cpl.lines().skip(1) {
            let cols: Vec<_> = line.split(',').collect();
            assert!(positions.insert(cols[0], cols[3]).is_none());
        }
        refs += positions.len();
        for r in rows(&req).filter(|r| r[0] == job) {
            let code = r[1];
            let stock = &prior[code];
            assert_eq!((stock[1], stock[2]), (r[4], r[2]));
            let line = [r[4], r[5], stock[3], code].map(csv).join(",");
            assert!(parts.remove(&line), "{job} missing {line}");
            assert_eq!(r[6], count.to_string());
            let mut sides = [0, 0];
            for name in r[5].split(',') {
                let index = match positions.remove(name) {
                    Some("Top") => 0,
                    Some("Bottom") => 1,
                    _ => panic!("{job} {name}"),
                };
                sides[index] += count;
            }
            for (i, n) in sides.iter().enumerate() {
                assert_eq!(r[8 + i], n.to_string());
                assert_eq!(r[10 + i], if *n > 0 { "?" } else { "-" });
                faces += usize::from(*n > 0);
            }
            let total = sides.iter().sum::<i32>();
            assert_eq!(r[7], total.to_string());
            let entry = demand.entry(code).or_insert((r[3], 0, Vec::new()));
            assert_eq!(entry.0, r[3]);
            entry.1 += total;
            entry.2.push(format!("{job} {}", r[5]));
            jobs += 1;
        }
        assert!(parts.is_empty() && positions.is_empty());
    }
    assert_eq!((jobs, refs, faces, demand.len()), (119, 396, 124, 110));
    assert_eq!(demand.values().map(|v| v.1).sum::<i32>(), 1147);

    let observations = fs::read_to_string("lookups.tsv").unwrap();
    let mut by_code = BTreeMap::new();
    let mut by_model = BTreeMap::new();
    for r in rows(&observations) {
        assert_eq!(r.len(), 9);
        assert_eq!(&r[6..8], ["JLCPCB", "live_lookup"]);
        assert!(r[8].starts_with("2026-12-17T15:") && r[8].ends_with("+00:00"));
        if r[0] == r[1] {
            assert!(by_code.insert(r[1], r).is_none());
        } else if r[0] == r[2] {
            assert!(by_model.insert(r[1], r).is_none());
        } else {
            // Only one incidental prefix hit in this capture. Never count it.
            assert_eq!(
                &r[..3],
                ["TPS3823A-33DBVR", "C43695307", "TPS3823A-33DBVRG4"]
            );
        }
    }
    assert_eq!(by_code.len(), 20);
    for code in ["C495329", "C702191", "C1509297"] {
        assert_eq!(by_model.remove(code).unwrap()[1..6], by_code[code][1..6]);
    }
    assert!(by_model.is_empty());
    let daily = fs::read_to_string("daily.tsv").unwrap();
    let mut snapshot = BTreeMap::new();
    for r in rows(&daily) {
        assert_eq!(r.len(), 12);
        assert_eq!(r[0], r[1]);
        assert_eq!(r[7], "2026-12-17T11:54:01Z");
        assert_eq!(&r[1..5], &prior[r[1]][..4]);
        assert!(snapshot.insert(r[1], r).is_none());
    }
    assert_eq!(snapshot.len(), 91);
    let mut output = Vec::new();
    for (code, (drawing, fitted, locations)) in demand {
        let old = &prior[code];
        let day = snapshot.remove(code);
        let (r, method) = match by_code.remove(code) {
            Some(live) => {
                assert_eq!(day.is_some(), code == "C350561");
                (live, "live")
            }
            None => (day.unwrap(), "daily"),
        };
        assert_eq!(&r[1..5], &old[..4]);
        let stock = r[5].parse::<i32>().unwrap();
        assert!(stock >= 0);
        let balance = stock - fitted;
        output.push((
            balance,
            format!(
                "{code}\t{}\t{drawing}\t{}\t{fitted}\t{}\t{stock}\t{balance}\t{method}",
                locations.join(" + "),
                r[2],
                old[4]
            ),
        ));
    }
    assert!(snapshot.is_empty() && by_code.is_empty());
    output.sort();
    println!("Code\tLocations\tDrawing_MPN\tJLC_model\tFitted\tPanel_stock\tStock\tBefore_loss_balance\tMethod");
    for (_, line) in output {
        println!("{line}");
    }
}
