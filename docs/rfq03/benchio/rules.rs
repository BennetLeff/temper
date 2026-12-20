// Extend the two existing SELV selectors without weakening the parent rules.
use std::fs;
fn main() {
    let file = "section.kicad_dru";
    let mut text = fs::read_to_string(file).unwrap();
    let mut tags = fs::read_to_string("domains").unwrap();
    let mut names = Vec::new();
    for row in include_str!("ports.tsv").lines() {
        for n in row.split_whitespace().skip(1) {
            if !n.starts_with("j11_") && !n.starts_with("ct_trial") && !n.starts_with("io_unused_")
            {
                continue;
            }
            if names.contains(&n) {
                continue;
            }
            assert!(!tags.lines().any(|s| s.split_whitespace().next() == Some(n)));
            tags.push_str(&format!("{n} logic\n"));
            names.push(n);
        }
    }
    assert_eq!(names.len(), 14);
    let mut changes = 0;
    for side in ["A", "B"] {
        let key = format!("{side}.NetName == 'window'");
        changes += text.matches(&key).count();
        let extra = names
            .iter()
            .map(|n| format!(" || {side}.NetName == '{n}'"))
            .collect::<String>();
        text = text.replace(&key, &format!("{key}{extra}"));
    }
    assert_eq!(changes, 2);
    fs::write(file, text).unwrap();
    fs::write("domains", tags).unwrap();
}
