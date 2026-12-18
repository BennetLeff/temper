// Narrow readers for the hash-pinned Atopile and KiCad exports.
use std::{
    collections::{BTreeMap, BTreeSet},
    fs,
};
fn read(path: &str) -> String {
    fs::read_to_string(path).unwrap()
}
fn between<'a>(s: &'a str, a: &str, b: &str) -> &'a str {
    s.split_once(a).unwrap().1.split_once(b).unwrap().0
}
fn evidence() {
    let net = read("default.net");
    let xml = read("net.xml");
    let values = read("values.tsv");
    let csv = read("default.csv");
    let warnings = read("erc.tsv");
    let mut native = BTreeMap::new();
    let mut label = "";
    for line in net.lines() {
        let s = line.trim_start();
        if s.starts_with("(net (code ") {
            label = between(s, "(name \"", "\"");
        }
        if s.starts_with("(node (ref ") {
            let r = between(s, "(ref \"", "\"");
            let p = between(s, "(pin \"", "\"");
            assert!(native.insert(format!("{r}.{p}"), label).is_none());
        }
    }
    let mut sheet = BTreeMap::new();
    for line in xml.lines() {
        let s = line.trim_start();
        if s.starts_with("<net code=") {
            label = between(s, "name=\"", "\"");
        }
        if s.starts_with("<node ref=") {
            let r = between(s, "ref=\"", "\"");
            let p = between(s, "pin=\"", "\"");
            assert!(sheet.insert(format!("{r}.{p}"), label).is_none());
        }
    }
    assert_eq!(native.len(), 1063);
    assert_eq!(
        native.insert("J4.1".into(), "unconnected-(J4-Pad1)"),
        Some("j4-p1")
    );
    assert_eq!(sheet, native);
    let mut by_address = BTreeMap::new();
    for line in values.lines() {
        let f: Vec<_> = line.split('\t').collect();
        assert_eq!(f.len(), 3);
        assert!(by_address.insert(f[0], (f[1], f[2])).is_none());
    }
    let mut rows =
        String::from("reference\tsource_instance\tresolved_MPN\tvalue\tpin_nets_in_order\n");
    let mut mpns = BTreeMap::new();
    for r in "U1 U2 U51 U3 U34 U14 U29 R13 R14 R20 R21 R22 R23 R24 R27 R28 R47 R48 R49 R50 R53 R54 R55 R101 R104 R105 R152 R153 C2 C10 C11 C19 C32 C36 C80 C81 C82 C83 C84 C120".split_whitespace(){
        let comp=between(&net,&format!("(comp (ref \"{r}\")"),"(tstamps ");
        let address=between(comp,"(names \"","\"");
        let source=address.split_once("::").unwrap().1;
        let (mpn,v)=by_address[address];
        let k=between(&xml,&format!("<comp ref=\"{r}\">"),"</comp>");
        assert_eq!(between(k,"<value>","</value>"),mpn);
        assert_eq!(between(k,"<field name=\"MPN\">","</field>"),mpn);
        assert_eq!(between(k,"<field name=\"SourceInstance\">","</field>"),source);
        let mut matching=csv.lines().filter(|line|{
            let Some((_,rest))=line.split_once(',') else{return false};
            let refs=if rest.starts_with('"'){between(rest,"\"","\"")}else{rest.split(',').next().unwrap()};
            refs.split(',').any(|x|x==r)
        });
        assert_eq!(matching.next().unwrap().split(',').next(),Some(mpn));assert!(matching.next().is_none());
        if matches!(r,"U2"|"U51"|"U29"){
            assert_eq!(between(comp,"(part \"","\""),if r=="U29"{"TLV3201AIDBVR"}else{"TPS62933FDRLR"});
        }
        assert!(mpns.insert(r,mpn).is_none());
        let pins:Vec<_>=(1..).map_while(|n|native.get(&format!("{r}.{n}")).copied()).collect();
        assert_eq!(pins.len(),native.keys().filter(|q|q.starts_with(&format!("{r}."))).count());
        assert!(!pins.is_empty());
        rows.push_str(&format!("{r}\t{source}\t{mpn}\t{v}\t{}\n",pins.join(",")));
    }
    let mut seen = BTreeSet::new();
    for row in include_str!("pins.tsv").lines().skip(1) {
        let f: Vec<_> = row.split('\t').collect();
        assert_eq!(f.len(), 6);
        assert!(seen.insert(f[1]));
        assert_eq!(native[f[1]], f[2]);
        assert_eq!(native.values().filter(|s| **s == f[2]).count(), 1);
        assert_eq!(mpns[f[1].split_once('.').unwrap().0], f[3]);
        assert_eq!(
            warnings
                .lines()
                .filter(|w| w.starts_with(&format!("Global Label '{}'\t", f[2])))
                .count(),
            1
        );
    }
    assert_eq!(seen.len(), 12);
    fs::write("components.tsv", &rows).unwrap();
    assert_eq!(rows, include_str!("components.tsv"));
}
fn checks() {
    // Inputs and tolerances are fixed by the checked component record.
    let nominal = |top: f64, bottom: f64| 0.8 * (1. + top / bottom);
    let buck = |top: f64, bottom: f64| {
        (
            0.784 * (1. + top * 0.999 / (bottom * 1.001)),
            0.816 * (1. + top * 1.001 / (bottom * 0.999)),
        )
    };
    println!("buck\tnominal_V\tstatic_min_V\tstatic_max_V");
    for (name, t, b) in [("U1", 22.1, 7.06), ("U51", 140., 10.)] {
        let (lo, hi) = buck(t, b);
        println!("{name}\t{:.6}\t{lo:.6}\t{hi:.6}", nominal(t, b));
    }
    let base = nominal(140., 11.5);
    let out = |d: f64| base + (0.8 - 3.3 * d) * 140. / (12.1 + 56.2);
    println!("U2_PWM\tmean_V");
    for (label, v) in [
        ("low", out(0.)),
        ("85%", out(0.85)),
        ("high", out(1.)),
        ("external_100k_only", base + 0.8 * 140. / 168.3),
    ] {
        println!("{label}\t{v:.6}");
    }
    assert!(out(1.) < 5.5 && out(0.85) > 5.5);
    let uv = 3.3 * 0.96;
    let ov = 3.3 * 1.04;
    let uv_release = uv * 1.007 * 1.008;
    let ov_release = ov * 0.993 * 0.992;
    let (low, high) = buck(22.1, 7.06);
    assert!(low > uv_release && high < ov_release);
    println!("U3\tmin_V\tnominal_V\tmax_V");
    println!("UV\t{:.6}\t{uv:.6}\t{:.6}", uv * 0.993, uv * 1.007);
    println!("OV\t{:.6}\t{ov:.6}\t{:.6}", ov * 0.993, ov * 1.007);
    println!("hot_static_release_margin_mV\tUV\tOV");
    println!(
        "divider_only\t{:.6}\t{:.6}",
        (low - uv_release) * 1e3,
        (ov_release - high) * 1e3
    );
    println!("step_end_V\ttau_ms\tUV_nominal_crossing_ms\tSENSE_after_1ms_V");
    let step: f64 = 3.14;
    let delay = ((3.3 - step) / (uv - step)).ln();
    let after = step + (3.3 - step) * (-1.0_f64).exp();
    assert!(delay > 1. && after > uv);
    println!("{step}\t1\t{delay:.6}\t{after:.6}");
    let factor = |s: f64| 1. + 16.5 * (1. + s * 0.001) / (10. * (1. - s * 0.001));
    println!("U34\tmin_V\tnominal_V\tmax_V");
    for (direction, trip) in [("fall", 1.15), ("rise", 1.157)] {
        let lo = trip * 0.99 * factor(-1.);
        let hi = trip * 1.01 * factor(1.);
        println!("{direction}\t{lo:.6}\t{:.6}\t{hi:.6}", trip * factor(0.));
        assert!(lo > 3.0 && hi < 3.135);
    }
    println!("U29_VBIAS_V\tlow_offset_V\tlow_RTD_N_factor\thigh_V");
    println!(
        "1.25\t{:.6}\t{:.6}\t{:.6}",
        1.25 * 10. / 71.9,
        61.9 / 71.9,
        1.25 * 10. / 15.9
    );
    println!("U14_input_gain\toutput_gain\tCAVG_nF\tLPF_nF\tCCF");
    println!("1\t{}\t100\t10\topen", 1. + 30. / 10.);
}
fn main() {
    evidence();
    checks();
}
