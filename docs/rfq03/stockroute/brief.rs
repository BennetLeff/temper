// Render and check the unsent orientation reference from the two independent
// artwork replays. Integer ticks of 0.0001 mm avoid roundoff in the draft.
use std::{env, fs};

fn table() -> String {
    let mut out = String::from("| Component | Pin | X | Y down |\n|---|---:|---:|---:|\n");
    let mut count = 0;
    let mut add = |name: &str, pin: &str, x: &str, y: &str, scale: u32| {
        let format_mm = |s: &str| {
            let nm = s.parse::<u32>().unwrap() * scale;
            assert_eq!(nm % 100, 0);
            format!("{}.{:04}", nm / 1_000_000, (nm % 1_000_000) / 100)
        };
        out.push_str(&format!(
            "| {name} | {pin} | {} | {} |\n",
            format_mm(x),
            format_mm(y)
        ));
        count += 1;
    };
    for line in include_str!("../shortages/contacts.tsv").lines().skip(1) {
        let f: Vec<_> = line.split('\t').collect();
        add(f[0], f[1], f[4], f[5], 1);
    }
    for line in include_str!("../u34fit/contacts.tsv").lines().skip(1) {
        let f: Vec<_> = line.split('\t').collect();
        add("U34", f[0], f[3], f[4], 1000);
    }
    assert_eq!(count, 31);
    out
}

fn main() {
    let table = table();
    if env::args().nth(1).as_deref() == Some("--table") {
        print!("{table}");
        return;
    }
    let draft = fs::read_to_string("JLC-SUPPLY.md").unwrap();
    let tables: Vec<_> = draft.split("\n\n").filter(|s| s.starts_with('|')).collect();
    assert_eq!(tables.len(), 2);
    assert_eq!(tables[1], table.trim_end());
    let prices: Vec<_> = tables[0].lines().skip(2).collect();
    let routes = fs::read_to_string("routes.tsv").unwrap();
    let offered: Vec<_> = routes.lines().skip(1).collect();
    assert_eq!((offered.len(), prices.len()), (3, 3));
    for ((name, row), lead) in ["U14", "U21", "U34"].into_iter().zip(prices).zip(offered) {
        let fields: Vec<_> = row.split('|').map(str::trim).collect();
        let route: Vec<_> = lead.split('\t').collect();
        assert_eq!(fields.len(), 5);
        assert_eq!(fields[1], name);
        assert!(fields[2].ends_with(&format!(" {}, {}", route[3], route[0])));
        assert!(fields[3].contains(route[7]));
        if route[4] == "carrier review" {
            assert!(fields[3].contains(&format!("for {}.", route[5])));
            assert!(fields[3].contains("needs written approval"));
        }
        assert_eq!(route[11], "HOLD");
    }
    assert!(draft.contains("**Feasibility and pricing only.**"));
    assert!(draft.contains("top view, Y increasing downward"));
}
