use std::{collections::BTreeMap, fs};
const HEADER: &str = "BM02B-GHS-TBT(LF)(SN)";
const FOOT: &str = "Connector_JST:JST_GH_BM02B-GHS-TBT_1x02-1MP_P1.25mm_Vertical";
fn attr<'a>(line: &'a str, key: &str) -> &'a str {
    line.split_once(&format!(" {key}=\""))
        .unwrap()
        .1
        .split_once('"')
        .unwrap()
        .0
}
fn component<'a>(xml: &'a str, id: &str) -> &'a str {
    let tag = format!("<comp ref=\"{id}\">");
    assert_eq!(xml.matches(&tag).count(), 1);
    xml.split_once(&tag)
        .unwrap()
        .1
        .split_once("</comp>")
        .unwrap()
        .0
}
fn require(s: &str, v: &str) {
    assert_eq!(
        s.lines().filter(|l| l.trim() == v).count(),
        1,
        "missing or repeated {v}"
    );
}
fn main() {
    let src = fs::read_to_string("elec/src/controller.ato").unwrap();
    let parts = fs::read_to_string("elec/src/controller_parts.ato").unwrap();
    let xml = fs::read_to_string("pcb/endpoints.xml").unwrap();
    let gh = parts
        .split_once("component GhFeedback2:")
        .unwrap()
        .1
        .split_once("\ncomponent ")
        .unwrap()
        .0;
    for row in [
        "signal p1 ~ pin 1",
        "signal p2 ~ pin 2",
        "manufacturer = \"JST\"",
        &format!("mpn = \"{HEADER}\""),
        &format!("footprint = \"{FOOT}\""),
    ] {
        require(gh, row)
    }
    require(&parts, "signal IO35 ~ pin 28");
    require(&src, "j_feedback = new GhFeedback2");
    require(&src, "r_bias_ser.value = 10kohm +/- 1%");
    require(&src, "r_bias_pd.value = 1Mohm +/- 1%");
    require(&src, "c_bias.value = 1nF +/- 5%");
    require(
        component(&xml, "J16"),
        &format!("<footprint>{FOOT}</footprint>"),
    );
    require(
        component(&xml, "J16"),
        "<field name=\"SourceInstance\">j_feedback</field>",
    );
    let mut pins = BTreeMap::new();
    let mut net = "";
    for l in xml.lines().map(str::trim) {
        if l.starts_with("<net ") {
            net = attr(l, "name")
        }
        if l == "</net>" {
            net = ""
        }
        if l.starts_with("<node ") {
            assert!(!net.is_empty());
            assert!(pins
                .insert((attr(l, "ref"), attr(l, "pin")), (net, attr(l, "pintype")))
                .is_none());
        }
    }
    assert_eq!(pins.len(), 1063);
    let nc = "unconnected-(J4-Pad1)";
    assert_eq!(pins[&("J4", "1")], (nc, "passive+no_connect"));
    assert_eq!(pins.values().filter(|p| p.0 == nc).count(), 1);
    assert_eq!(pins.values().filter(|p| p.0 == "bias_good_j16").count(), 2);
    assert_eq!(pins.values().filter(|p| p.0 == "BIAS_GOOD_RB").count(), 4);
    let mut names = BTreeMap::new();
    let mut endpoints = BTreeMap::new();
    for row in src.lines().map(|l| l.split('#').next().unwrap().trim()) {
        if let Some((k, v)) = row.split_once(".override_net_name = ") {
            assert!(names.insert(k, v.trim_matches('"')).is_none())
        }
        if let Some((a, b)) = row.split_once(" ~ ") {
            for (pin, target) in [(a, b), (b, a)] {
                if pin == "mcu.IO35"
                    || ["j4.", "j_feedback.", "r_bias_pd.", "r_bias_ser.", "c_bias."]
                        .iter()
                        .any(|p| pin.starts_with(p))
                {
                    assert!(endpoints.insert(pin, target).is_none());
                }
            }
        }
    }
    assert_eq!(endpoints.len(), 24);
    assert!(!endpoints.contains_key("j4.p1"));
    for (part, id, start, end) in [
        ("j4", "J4", 2, 16),
        ("j_feedback", "J16", 1, 2),
        ("r_bias_ser", "R124", 1, 2),
        ("r_bias_pd", "R123", 1, 2),
        ("c_bias", "C97", 1, 2),
        ("mcu", "U4", 28, 28),
    ] {
        require(&src, &format!("{part}.designator = \"{id}\""));
        for i in start..=end {
            let key = if part == "mcu" {
                "mcu.IO35".into()
            } else {
                format!("{part}.p{i}")
            };
            let signal = endpoints[key.as_str()];
            assert_eq!(
                pins[&(id, i.to_string().as_str())],
                (names[signal], "passive"),
                "{key}"
            );
        }
    }
    println!("U517 checked 24 connected endpoints and the isolated J4.1 against the trial XML.");
    let data = fs::read_to_string("sourcing.tsv").unwrap();
    let rows: Vec<_> = data
        .lines()
        .skip(1)
        .map(|l| l.split('\t').collect::<Vec<_>>())
        .collect();
    let mut shortage = 0;
    let mut demand = [0; 4];
    let lot: usize = 3;
    let required = [
        ("U14", "JLC", "C495329", "Analog Devices", "AD8436ARQZ-R7"),
        (
            "U21",
            "JLC",
            "C702191",
            "Texas Instruments",
            "TPS3823A-33DBVR",
        ),
        (
            "U34",
            "JLC",
            "C1509297",
            "Texas Instruments",
            "TPS389001DSER",
        ),
        ("J16", "JLC", "C161690", "JST", HEADER),
        ("housing", "JLC", "C50396276", "JST", "GHR-02V-S"),
        ("terminal", "JLC", "C189897", "JST", "SSHL-002T-P0.2"),
        (
            "housing",
            "DigiKey",
            "455-1592-ND",
            "JST Sales America Inc.",
            "GHR-02V-S",
        ),
    ];
    assert_eq!(rows.len(), required.len());
    for (i, (id, vendor, code, mfr, mpn)) in required.into_iter().enumerate() {
        let r = &rows[i];
        assert_eq!(r.len(), 7);
        assert_eq!(r[..5], [id, vendor, code, mfr, mpn]);
        let qty: usize = r[5].parse().unwrap();
        if i < 4 {
            // Do not allow a native non-A field to silently replace the quoted A variant.
            let native = if id == "U21" { "TPS3823-33DBVR" } else { mpn };
            require(
                component(&xml, id),
                &format!("<field name=\"MPN\">{native}</field>"),
            );
        }
        if i < 3 {
            let missing = lot.saturating_sub(qty);
            assert_eq!(missing, [3, 3, 2][i]);
            let route = include_str!("../stockroute/routes.tsv")
                .lines()
                .nth(i + 1)
                .unwrap();
            assert!(route.starts_with(&format!("{code}\t{missing}\t{lot}\t{mpn}\t")));
            shortage += missing;
        } else {
            demand[i - 3] = lot * if id == "terminal" { 2 } else { 1 };
            assert_eq!(qty >= demand[i - 3], code != "C50396276");
        }
    }
    assert_eq!(shortage, 8);
    assert_eq!(demand, [3, 3, 6, 3]);
    println!(
        "U518 three controller ends require 3 headers, 3 housings and 6 terminals before loss."
    );
}
