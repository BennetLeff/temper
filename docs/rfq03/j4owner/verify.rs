// Read the pinned Atopile 0.2.69 netlist. Codes and timestamps are build-local.
use std::collections::{BTreeMap as Map, BTreeSet as Set};
use std::fs;

fn field<'a>(line: &'a str, key: &str) -> &'a str {
    line.split_once(key).unwrap().1.split_once('"').unwrap().0
}

fn pins(text: &str, attributes: &str, net_count: usize) -> Map<String, String> {
    let (parts, nets) = text.split_once("  (nets\n").unwrap();
    let mut footprints = Map::new();
    let mut aliases = Map::new();
    let mut representatives = Map::new();
    let mut mismatches = 0;
    let mut reference = "";
    let mut package = "";
    for line in parts.lines().map(str::trim) {
        if line.starts_with("(comp ") {
            reference = field(line, "(ref \"");
            package = "";
        } else if line.starts_with("(footprint \"") {
            package = field(line, "(footprint \"");
        } else if line.starts_with("(libsource ") {
            let mpn = field(line, "(part \"");
            assert!(!package.is_empty() && !mpn.is_empty());
            let representative = representatives.entry(package).or_insert(reference);
            assert_eq!(
                *aliases.entry(package).or_insert((mpn, *representative)),
                (mpn, *representative)
            );
            assert!(footprints.insert(reference, (mpn, package)).is_none());
        }
    }
    assert_eq!(footprints.len(), parts.matches("(comp ").count());
    assert_eq!(footprints.len(), attributes.lines().count());
    let mut refs = Set::new();
    let mut mpns = Map::new();
    for line in attributes.lines() {
        let columns: Vec<_> = line.split('\t').collect();
        let [r, mpn, fp, _] = columns[..] else {
            panic!("bad attribute row")
        };
        assert!(refs.insert(r));
        assert_eq!(footprints[r].1, fp, "footprint of {r}");
        mpns.insert(r, mpn);
        mismatches += usize::from(footprints[r].0 != mpn);
    }
    // The Atopile libsource reuses the first MPN per footprint. Never treat it as the part selection.
    for (alias, first) in aliases.values() {
        assert_eq!(mpns[first], *alias);
    }
    assert_eq!(mismatches, if net_count == 194 { 191 } else { 208 });
    let mut result = Map::new();
    let mut names = Set::new();
    let mut codes = Set::new();
    let mut net = "";
    for line in nets
        .trim_end()
        .strip_suffix("))")
        .unwrap()
        .lines()
        .map(str::trim)
    {
        if line.starts_with("(net ") {
            assert!(net.is_empty());
            net = field(line, "(name \"");
            let code = field(line, "(code \"");
            assert!(codes.insert(code.parse::<usize>().unwrap()));
            assert!(names.insert(net) && !net.is_empty());
            assert_eq!(line, format!("(net (code \"{code}\") (name \"{net}\")"));
        } else {
            let r = field(line, "(ref \"");
            let p = field(line, "(pin \"");
            assert!(refs.contains(r) && !net.is_empty());
            let node = format!("(node (ref \"{r}\") (pin \"{p}\") (pintype \"stereo\"))");
            assert!(
                result.insert(format!("{r}.{p}"), net.to_owned()).is_none(),
                "duplicate endpoint"
            );
            match line.strip_prefix(&node).unwrap() {
                ")" => net = "",
                "" => (),
                _ => panic!("unexpected suffix"),
            }
        }
    }
    assert!(net.is_empty());
    assert_eq!(names.len(), net_count);
    assert_eq!(result.len(), nets.matches("(node ").count());
    result
}

fn read(path: &str) -> String {
    fs::read_to_string(path).unwrap()
}
fn main() {
    let old = read("old.tsv");
    let mut expected = pins(&read("native-21/frozen/default.net"), &old, 194);
    assert_eq!(expected.len(), 1011);
    let mut touched = Set::new();
    let mut moved = Map::new();
    for line in include_str!("delta.tsv").lines() {
        let (endpoint, net) = line.split_once('\t').unwrap();
        assert!(touched.insert(endpoint));
        if let Some(previous) = expected.insert(endpoint.into(), net.into()) {
            moved.insert(endpoint, previous);
        }
    }
    assert_eq!(
        moved,
        Map::from([
            ("J4.1", "v15_selv".into()),
            ("R6.1", "permit".into()),
            ("R14.1", "permit".into())
        ])
    );
    assert_eq!(touched.len(), 105);
    assert_eq!(expected.len(), 1113);
    let built = pins(
        &read(&std::env::args().nth(1).unwrap()),
        &read("new.tsv"),
        214,
    );
    assert_eq!(built.len(), expected.len());
    for (key, net) in expected {
        assert_eq!(built.get(&key), Some(&net), "endpoint {key}");
    }
    println!("351 original parts plus 29 new. 214 nets and 1113 endpoints checked, including 3 moved and 102 added.");
}
