use std::{collections::BTreeSet, env, fs};

fn witness() {
    let log = fs::read_to_string("witness.log").unwrap();
    let mut levels = Vec::new();
    for line in fs::read_to_string("levels.txt").unwrap().lines() {
        let v: Vec<_> = line.split_whitespace().collect();
        if v.len() == 3 {
            levels.push(
                v.iter()
                    .map(|x| x.parse::<f64>().unwrap())
                    .collect::<Vec<_>>(),
            );
        }
    }
    assert_eq!(levels.len(), 18);
    let numeric = fs::read_to_string("numeric").unwrap();
    let early = |prefix: &str, marker: &str| {
        let row = numeric
            .lines()
            .find(|line| line.starts_with(prefix))
            .unwrap();
        row.split_once(marker)
            .unwrap()
            .1
            .split_whitespace()
            .next()
            .unwrap()
            .parse::<f64>()
            .unwrap()
    };
    println!("measurement\tngspice_V\tanalytical_V\tlogic");
    for (name, reference, high) in [
        ("healthy_early", early("intact, GPIO35", "healthy "), false),
        ("healthy_high", levels[0][0], true),
        ("masked_early", early("47k, GPIO35", "low "), false),
        ("masked_high", levels[9][1], true),
        ("loss_intact", levels[2][2], false),
        ("loss_masked", levels[11][2], true),
    ] {
        let line = log
            .lines()
            .find(|l| l.split_whitespace().next() == Some(name))
            .unwrap();
        let value = line
            .split_whitespace()
            .nth(2)
            .unwrap()
            .parse::<f64>()
            .unwrap();
        assert!(
            (value - reference).abs() < 12e-6,
            "{name}: {value} vs {reference}"
        );
        assert!(if high {
            value >= 0.75 * 3.135
        } else {
            value <= 0.25 * 3.135
        });
        println!(
            "{name}\t{value:.6}\t{reference:.6}\t{}",
            if high { "HIGH" } else { "LOW" }
        );
    }
}

fn check(data: &str) -> String {
    let rows: Vec<_> = data
        .lines()
        .map(|line| line.split('\t').collect::<Vec<_>>())
        .collect();
    let mut out = String::from("board\tnet\tpad\tvalue\tschematic_role\torder_MPN\torder_code\n");
    for line in include_str!("nets.txt")
        .lines()
        .filter(|l| !l.starts_with('#'))
    {
        let rule: Vec<_> = line.split_whitespace().collect();
        let (board, net) = (rule[0], rule[1].trim_start_matches('+'));
        for kind in ["pcb", "sch"] {
            let want: BTreeSet<_> = rule[2..]
                .iter()
                .copied()
                .filter(|pin| kind == "pcb" || !pin.starts_with("TP"))
                .map(str::to_owned)
                .collect();
            let got: BTreeSet<_> = rows
                .iter()
                .filter(|r| r[0] == board && r[1] == kind && r[5] == net)
                .map(|r| format!("{}.{}", r[2], r[3]))
                .collect();
            assert!(
                want.is_subset(&got) && (rule[1] != net || want == got),
                "{kind} {line}, observed {got:?}"
            );
        }
        for pin in &rule[2..] {
            let (id, n) = pin.split_once('.').unwrap();
            let get = |kind: &str, number: &str| {
                let mut hits = rows
                    .iter()
                    .filter(|r| r[0] == board && r[1] == kind && r[2] == id && r[3] == number);
                let r = hits.next().unwrap();
                assert!(hits.next().is_none());
                r
            };
            let pcb = get("pcb", n);
            let (role, mpn, part) = if id.starts_with("TP") {
                ("pcb-only", "-", "-")
            } else {
                let sch = get("sch", n);
                let bom = get("bom", "-");
                assert_eq!(pcb[4..6], sch[4..6]);
                if (board, id) == ("controller", "J4") {
                    assert_eq!(bom[4], "430451600");
                } else {
                    assert_eq!(pcb[4], bom[4], "{board} {pin}");
                }
                (sch[7], bom[4], bom[5])
            };
            out.push_str(&format!(
                "{board}\t{net}\t{pin}\t{}\t{role}\t{mpn}\t{part}\n",
                pcb[4]
            ));
        }
    }
    out
}

fn main() {
    if env::args().nth(1).as_deref() == Some("--witness") {
        return witness();
    }
    let data = fs::read_to_string("pins.tsv").unwrap();
    let result = check(&data);
    println!(
        "{} feedback and supervision endpoints verified.",
        result.lines().count() - 1
    );
    fs::write("endpoints.tsv", result).unwrap();
}
