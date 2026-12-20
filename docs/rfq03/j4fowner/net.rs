// Read the pinned Atopile 0.2.69 netlist. Codes and timestamps are build-local.
use std::collections::{BTreeMap as Map, BTreeSet as Set};

fn field<'a>(line: &'a str, key: &str) -> &'a str {
    line.split_once(key).unwrap().1.split_once('"').unwrap().0
}

pub fn pins(text: &str, attributes: &str, net_count: usize) -> Map<String, String> {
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
    assert_eq!(
        mismatches,
        match net_count {
            194 => 191,
            221 => 216, // Discrete source-interruption study.
            226 => 218,
            236 => 236, // PS1-powered bus observer study.
            262 => 251, // Series contactor harness study.
            273 => 255,
            277 if mpns.get("PS2") == Some(&"MPM-30-24") => 264, // Unified board study.
            277 if mpns.get("R127") == Some(&"0603WAF2002T5E") => 266, // Shutdown sizing study.
            277 => 264,                                          // Field loss and CT inhibit study.
            357 => 320,
            430 => 350,
            _ => panic!("unknown build"),
        }
    );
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
