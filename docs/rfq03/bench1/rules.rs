// Extend the two existing SELV selectors without weakening the parent rules.
use std::fs;
fn main() {
    let file = "section.kicad_dru";
    let mut text = fs::read_to_string(file).unwrap();
    let mut tags = fs::read_to_string("domains").unwrap();
    let mut names = Vec::new();
    for row in include_str!("ports.tsv").lines().skip(4) {
        let n = row.split_whitespace().last().unwrap();
        assert!(n.starts_with("sense_") && !tags.contains(n));
        tags.push_str(&format!("{n} logic\n"));
        names.push(n);
    }
    assert_eq!(names.len(), 4);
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
    text.push_str("\n(rule \"Tank terminal margin\"\n  (layer B.Cu)\n  (condition \"A.NetName == 'res_a' && B.NetName == 'sw_b'\")\n  (constraint clearance (min 5.4mm)))\n");
    fs::write(file, text).unwrap();
    fs::write("domains", tags).unwrap();
}
