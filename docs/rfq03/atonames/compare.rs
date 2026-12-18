// Only the pinned Atopile 0.2.69 E and KiCad 10.0.4 XML formats.
// Net codes and drawing IDs are local to each export. Match by ref and pad.
use std::{
    collections::{BTreeMap as Map, BTreeSet as Set},
    env, fs,
};
type Pins = Map<(String, String), String>;
type Parts = Map<String, String>;

fn field(line: &str, prefix: &str) -> String {
    line.split_once(prefix)
        .unwrap()
        .1
        .split_once('"')
        .unwrap()
        .0
        .into()
}

fn read_net(path: &str) -> (Parts, Pins) {
    let text = fs::read_to_string(path).unwrap();
    let (top, nets) = text.split_once("  (nets\n").unwrap();
    let mut parts = Parts::new();
    let mut id = None;
    let mut paths = Set::new();
    for line in top.lines().map(str::trim) {
        if line.starts_with("(comp ") {
            assert!(id.replace(field(line, "(ref \"")).is_none());
        }
        if line.starts_with("(sheetpath ") {
            let path = field(line, "(names \"");
            assert!(path.starts_with("UNIT/elec/src/controller.ato:SelvController::"));
            assert!(paths.insert(path.clone()));
            assert!(parts.insert(id.take().unwrap(), path).is_none());
        }
    }
    assert!(id.is_none());
    assert_eq!(parts.len(), text.matches("(comp ").count());
    let mut pins = Pins::new();
    let mut names = Set::new();
    let mut codes = Set::new();
    let mut active = None;
    // The final two parentheses close nets and export.
    for line in nets
        .trim_end()
        .strip_suffix("))")
        .unwrap()
        .lines()
        .map(str::trim)
    {
        let row = if line.starts_with("(net ") {
            assert!(active.is_none(), "unterminated net");
            let name = field(line, "(name \"");
            let code = field(line, "(code \"");
            assert!(codes.insert(code.parse::<u32>().unwrap()), "duplicate code");
            assert!(
                !name.is_empty() && names.insert(name.clone()),
                "duplicate name"
            );
            let row = format!("(net (code \"{code}\") (name \"{name}\")");
            active = Some(name);
            row
        } else {
            let r = field(line, "(ref \"");
            let p = field(line, "(pin \"");
            assert!(parts.contains_key(&r));
            let row = format!("(node (ref \"{r}\") (pin \"{p}\") (pintype \"stereo\"))");
            assert!(
                pins.insert((r, p), active.clone().unwrap()).is_none(),
                "duplicate endpoint"
            );
            row
        };
        match line.strip_prefix(&row).expect("unexpected net syntax") {
            "" => (),
            ")" => active = None,
            _ => panic!("unexpected trailing data"),
        }
    }
    assert!(active.is_none());
    assert_eq!(pins.len(), text.matches("(node ").count());
    (parts, pins)
}

fn read_xml() -> Pins {
    let mut pins = Pins::new();
    let mut name = None;
    for line in fs::read_to_string("guarded.xml")
        .unwrap()
        .lines()
        .map(str::trim)
    {
        if line.starts_with("<net ") {
            name = Some(field(line, "name=\""));
        }
        if line == "</net>" {
            name = None;
        }
        if line.starts_with("<node ") {
            let key = (field(line, "ref=\""), field(line, "pin=\""));
            let mut label = name.clone().unwrap();
            if key == pad("J4", 1) {
                assert_eq!(label, "unconnected-(J4-Pad1)");
                assert_eq!(field(line, "pintype=\""), "passive+no_connect");
                label = "j4-p1".into();
            }
            assert!(pins.insert(key, label).is_none());
        }
    }
    pins
}

fn pad(r: &str, p: u8) -> (String, String) {
    (r.into(), p.to_string())
}

fn main() {
    let (mut parts, mut pins) = read_net("before/default.net");
    assert_eq!((parts.len(), pins.len()), (344, 1061));
    let rtd: Set<_> = pins
        .iter()
        .filter(|(_, n)| *n == "p1")
        .map(|(k, _)| k.clone())
        .collect();
    assert_eq!(
        rtd,
        Set::from([
            pad("R39", 1),
            pad("U30", 5),
            pad("U30", 4),
            pad("R40", 2),
            pad("R41", 2),
            pad("R76", 1)
        ])
    );
    assert!(parts["R76"].ends_with("::r_runaway_top"));
    assert!(parts["J4"].ends_with("::j4"));
    // Derive the only permissible delta from R8, independently of model.rs.
    assert!(parts
        .insert(
            "J16".into(),
            "UNIT/elec/src/controller.ato:SelvController::j_feedback".into()
        )
        .is_none());
    for (key, new) in [(pad("R124", 1), "bias_good_j16"), (pad("J4", 1), "j4-p1")] {
        assert_eq!(pins.insert(key, new.into()).unwrap(), "bias_good_j4");
    }
    assert!(pins.insert(pad("J16", 1), "bias_good_j16".into()).is_none());
    assert!(pins.insert(pad("J16", 2), "selv_gnd".into()).is_none());
    assert_eq!(pins.values().collect::<Set<_>>().len(), 241);
    assert_eq!(pins, read_xml(), "trial XML disagrees with R8 delta");
    let file = env::args().nth(1).unwrap();
    let (actual, connected) = read_net(&file);
    assert_eq!(actual.len(), parts.len(), "component count");
    for (r, path) in parts {
        assert_eq!(actual.get(&r), Some(&path), "instance {r}");
    }
    assert_eq!(connected.len(), pins.len(), "endpoint count");
    for ((r, p), label) in &pins {
        assert_eq!(
            connected.get(&(r.clone(), p.clone())),
            Some(label),
            "net at {r}.{p}"
        );
    }
    println!("Matched 345 instances, 241 populated nets and 1063 assignments, including six p1 endpoints.");
}
