// Adapt only the pinned two-wire study. This does not parse general
// Atopile or compile a circuit. The generated files are renderer fixtures.
use std::fs;
const MPN: &str = "BM02B-GHS-TBT(LF)(SN)";
const FP: &str = "Connector_JST:JST_GH_BM02B-GHS-TBT_1x02-1MP_P1.25mm_Vertical";
const ID: &str = "10eaf334-1992-4679-8dd8-c3a79ecb0003";
const SRC: &str = "UNIT/elec/src/controller.ato:SelvController::j_feedback";
fn read(file: &str) -> String {
    fs::read_to_string(file).unwrap()
}
fn once(s: &mut String, old: &str, new: &str) {
    assert_eq!(s.matches(old).count(), 1, "ambiguous template {old}");
    *s = s.replacen(old, new, 1);
}
fn main() {
    let table = read("header.tsv");
    let lines: Vec<_> = table.lines().collect();
    assert_eq!(lines.len(), 2);
    assert_eq!(
        lines[1].split('\t').collect::<Vec<_>>(),
        ["J16", "JST", MPN, "C161690", FP, "1.25", "2", "vertical", "HOLD"],
        "part identity"
    );
    let ctl = read("elec/src/controller.ato");
    let defs = read("elec/src/controller_parts.ato");
    let code: Vec<_> = ctl
        .lines()
        .map(|x| x.split('#').next().unwrap().trim())
        .collect();
    let pair: Vec<_> = code
        .iter()
        .filter(|s| s.contains("j_feedback"))
        .copied()
        .collect();
    assert_eq!(
        pair,
        [
            "j_feedback = new GhFeedback2",
            "j_feedback.designator = \"J16\"",
            "j_feedback.p1 ~ bias_good",
            "j_feedback.p2 ~ selv_gnd"
        ],
        "pair assignments"
    );
    assert_eq!(
        code.iter()
            .filter(|l| l.contains("bias_good.override_net_name"))
            .copied()
            .collect::<Vec<_>>(),
        ["bias_good.override_net_name = \"bias_good_j16\""]
    );
    assert!(code.contains(&"r_bias_ser.p1 ~ bias_good"));
    assert_eq!(
        code.iter()
            .filter(|l| l.split_whitespace().any(|t| t == "j4.p1"))
            .count(),
        0,
        "J4.1 used"
    );
    let block = defs
        .split_once("component GhFeedback2:\n")
        .unwrap()
        .1
        .split_once("\ncomponent ")
        .unwrap()
        .0;
    for line in [
        format!("mpn = \"{MPN}\""),
        format!("footprint = \"{FP}\""),
        "manufacturer = \"JST\"".into(),
        "signal p1 ~ pin 1".into(),
        "signal p2 ~ pin 2".into(),
    ] {
        assert!(block.lines().any(|l| l.trim() == line));
    }
    let mut net = read("frozen/default.net");
    assert!(!net.contains("\"J16\"") && !net.contains("\"j4-p1\""));
    once(
        &mut net,
        "(tool \"atopile\")",
        "(tool \"Synthetic J16 renderer fixture\")",
    );
    once(
        &mut net,
        "    (comp (ref \"J4\")",
        &format!(
            r#"    (comp (ref "J16")
      (value "?")
      (footprint "{FP}")
      (libsource (lib "lib") (part "{MPN}") (description "elec/src/controller_parts.ato:GhFeedback2"))
      (sheetpath (names "{SRC}") (tstamps "{ID}"))
      (tstamps "{ID}"))
    (comp (ref "J4")"#
        ),
    );
    once(
        &mut net,
        "  (libparts\n",
        &format!(
            r#"  (libparts
    (libpart (lib "lib") (part "{MPN}")
      (description "elec/src/controller_parts.ato:GhFeedback2")
      (docs "~")
      (footprints
        (fp "*"))
      (pins
        (pin (num "1") (name "1") (type "stereo"))
        (pin (num "2") (name "2") (type "stereo"))))
"#
        ),
    );
    once(
        &mut net,
        r#"(net (code "2") (name "bias_good_j4")
      (node (ref "R124") (pin "1") (pintype "stereo"))
      (node (ref "J4") (pin "1") (pintype "stereo")))"#,
        r#"(net (code "2") (name "bias_good_j16")
      (node (ref "R124") (pin "1") (pintype "stereo"))
      (node (ref "J16") (pin "1") (pintype "stereo")))
    (net (code "244") (name "j4-p1")
      (node (ref "J4") (pin "1") (pintype "stereo")))"#,
    );
    once(
        &mut net,
        r#"(net (code "4") (name "selv_gnd")"#,
        r#"(net (code "4") (name "selv_gnd")
      (node (ref "J16") (pin "2") (pintype "stereo"))"#,
    );
    fs::write("frozen/default.net", net).unwrap();
    let previous = read("frozen/resolved-components.json");
    let records = previous
        .split_once("  \"components\": [\n")
        .unwrap()
        .1
        .split_once("\n  ],\n")
        .unwrap()
        .0;
    // The old source and compiler digests do not describe the new connector.
    let attrs = format!(
        r#"{{
  "schema": "review.synthetic.j16",
  "components": [
    {{
      "address": "{SRC}",
      "attributes": {{
        "designator": "J16",
        "designator_prefix": "J",
        "footprint": "{FP}",
        "manufacturer": "JST",
        "mpn": "{MPN}"
      }}
    }},
{records}
  ]
}}
"#
    );
    fs::write("frozen/resolved-components.json", attrs).unwrap();
    let mut parts = read("bom/controller-parts.json");
    assert!(!parts.contains(MPN) && !parts.contains("C161690"));
    once(
        &mut parts,
        "  \"parts\": {\n",
        &format!(
            r#"  "parts": {{
    "{MPN}": {{
      "manufacturer": "JST",
      "lcsc": "C161690",
      "origin": "U522 synthetic J16 trial only",
      "basis": "JLC exact MPN, vertical GH two-position header",
      "disposition": "HOLD"
    }},
"#
        ),
    );
    fs::write("bom/controller-parts.json", parts).unwrap();
}
