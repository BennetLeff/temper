// Strict reader for the pinned Atopile E and KiCad 10.0.4 exports only.
use std::{
    collections::{BTreeMap as Map, BTreeSet as Set},
    fs,
};
type Pins = Map<(String, String), String>;
type Parts = Map<String, (String, String, String)>;
fn field(s: &str, a: &str) -> String {
    s.split_once(a).unwrap().1.split('"').next().unwrap().into()
}
fn load(path: &str) -> String {
    fs::read_to_string(path).unwrap()
}
fn stage(dir: &str, count: usize) -> (Parts, Pins) {
    let mut attrs = Map::new();
    for line in load(&format!("{dir}/attrs.tsv")).lines() {
        let v: Vec<_> = line.split('\t').collect();
        assert_eq!(v.len(), 3);
        assert!(attrs
            .insert(v[0].to_string(), (v[1].to_string(), v[2].to_string()))
            .is_none());
    }
    let mut parts = Parts::new();
    let mut pins = Pins::new();
    let mut nets = Set::new();
    let mut key = String::new();
    let mut name = String::new();
    for l in load(&format!("{dir}/frozen/default.net"))
        .lines()
        .map(str::trim)
    {
        if l.starts_with("(comp (ref ") {
            key = field(l, "(ref \"");
        }
        if l.starts_with("(sheetpath (names ") {
            let addr = field(l, "(names \"");
            let (mpn, fp) = attrs.remove(&addr).unwrap();
            let instance = addr.split_once("::").unwrap().1.to_string();
            assert!(parts.insert(key.clone(), (instance, mpn, fp)).is_none());
        }
        if l.starts_with("(net (code ") {
            name = field(l, "(name \"");
            assert!(nets.insert(name.clone()));
        }
        if l.starts_with("(node (ref ") {
            assert!(
                pins.insert((field(l, "(ref \""), field(l, "(pin \"")), name.clone())
                    .is_none(),
                "duplicate endpoint"
            );
        }
    }
    assert!(attrs.is_empty() && parts.len() == count && nets.len() == 243);
    let mut actual = Pins::new();
    let mut exported = Parts::new();
    let mut seen = Set::new();
    let mut mpn = String::new();
    let mut fp = String::new();
    let mut value = String::new();
    for l in load(&format!("{dir}/out.xml")).lines().map(str::trim) {
        if l.starts_with("<comp ref=") {
            key = field(l, "ref=\"");
            mpn.clear();
            fp.clear();
            value.clear();
        }
        if let Some(v) = l.strip_prefix("<value>") {
            value = v.strip_suffix("</value>").unwrap().into();
        }
        if let Some(v) = l.strip_prefix("<footprint>") {
            fp = v.strip_suffix("</footprint>").unwrap().into();
        }
        if let Some(v) = l.strip_prefix("<field name=\"MPN\">") {
            mpn = v.strip_suffix("</field>").unwrap().into();
        }
        if let Some(v) = l.strip_prefix("<field name=\"SourceInstance\">") {
            let inst = v.strip_suffix("</field>").unwrap().to_string();
            assert_eq!(mpn, value, "MPN vs Value {key}");
            assert!(exported
                .insert(key.clone(), (inst, mpn.clone(), fp.clone()))
                .is_none());
        }
        if l.starts_with("<net code=") {
            name = field(l, "name=\"");
            assert!(seen.insert(name.clone()));
        }
        if l.starts_with("<node ref=") {
            assert!(
                actual
                    .insert((field(l, "ref=\""), field(l, "pin=\"")), name.clone())
                    .is_none(),
                "duplicate KiCad pin"
            );
        }
    }
    assert_eq!(seen.len(), 240);
    let empty: Vec<_> = nets.difference(&seen).map(String::as_str).collect();
    assert_eq!(
        empty,
        ["i2c_scl", "rtd_pan-reference", "rtd_pan-reference-1"]
    );
    assert_eq!(exported.len(), count);
    for (r, a) in &parts {
        assert_eq!(&exported[r], a, "part {r}");
    }
    assert_eq!(pins.len(), actual.len());
    for (pt, n) in &pins {
        assert_eq!(&actual[pt], n, "signal {pt:?}");
    }
    println!(
        "{dir}\t{}\t{}\t{}\t{}",
        parts.len(),
        pins.len(),
        seen.len(),
        parts.get("R159").map(|p| p.1.as_str()).unwrap_or("absent")
    );
    (parts, pins)
}
fn diff(a: &Parts, b: &Parts) -> String {
    let mut out = String::new();
    for (r, (name, mpn, fp)) in a {
        let new = &b[r];
        assert_eq!((name, fp), (&new.0, &new.2));
        if mpn != &new.1 {
            out += &format!("{r}\t{mpn}\t{}\n", new.1);
        }
    }
    out
}
fn main() {
    println!("stage\tsymbols\tconnected_pins\tused_nets\tR159");
    let (a, mut pins) = stage("base", 343);
    let (b, added) = stage("cold", 344);
    let (c, finals) = stage("r8", 344);
    assert_eq!(pins.len(), 1059);
    for (pin, net) in [("1", "COIL_ADC"), ("2", "selv_gnd")] {
        assert!(pins
            .insert(("R159".into(), pin.into()), net.into())
            .is_none());
    }
    assert_eq!(added, pins);
    assert_eq!(finals, added);
    assert_eq!(diff(&a, &b), "R92\tRC0603FR-07100RL\tRT0603BRD071KL\n");
    let changes = diff(&b, &c);
    assert_eq!(changes.lines().count(), 17);
    assert_eq!(changes, load("changed.tsv"));
}
