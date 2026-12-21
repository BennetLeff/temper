// Illustrative static and thermal screen only. See Electrical.md for each assumption.
use super::{get, row, write, Map, Set, Write};
pub fn check() {
    let mut dc: Map<String, Set<String>> = Map::new();
    let mut pads = Map::new();
    for l in get("assembly/Pad-map.csv").lines().skip(1) {
        let p = row(l);
        if p[0].starts_with('U') || p[0].starts_with('R') {
            dc.entry(p[2].clone()).or_default().insert(p[0].clone());
        }
        pads.insert(format!("{}.{}", p[0], p[1]), p[2].clone());
    }
    for (net, refs) in [
        ("hot5", "R31 R48 R50 U3 U4 U6 U7 U8 U9 U15"),
        ("monitor_ls-v5", "R91 U32 U37"),
        ("bias_ha.monitor-v5", "R109 U33 U38"),
        ("bias_hb.monitor-v5", "R124 U34 U39"),
    ] {
        assert_eq!(
            dc[net],
            refs.split_whitespace().map(String::from).collect(),
            "loads {net}"
        );
    }
    for node in ["U14.3", "R48.2", "R49.1"] {
        assert_eq!(pads[node], "hot5_uv_sense");
    }
    assert_eq!(pads["R49.2"], "ocp_kelvin_p");
    let source = get("resolved.tsv");
    let mpn: Map<_, _> = source
        .lines()
        .map(|l| {
            let mut f = l.split('\t');
            (f.next().unwrap(), f.next().unwrap())
        })
        .collect();
    for (refs, model) in [
        ("U4", "AMC1311BDWVR"),
        ("U6 U7", "TLV3201AIDBVR"),
        ("U8", "SN74LVC1G10DBVR"),
        ("U15", "SN74LVC1G17DBVR"),
        ("U9 U32 U33 U34", "ISO7710DWR"),
        ("U14", "TPS3700DDCR"),
        ("R31", "0603WAF5601T5E"),
        ("R48", "RT0603BRD07105KL"),
        ("R49 R50", "RT0603BRD0710KL"),
        ("R91 R109 R124", "0603WAF1002T5E"),
    ] {
        for r in refs.split_whitespace() {
            assert_eq!(mpn[r], model);
        }
    }
    let low = 5.0 * (1. - 0.02 - 0.005 - 0.01);
    let high = 10.0 - low;
    let uv = 0.404 * (1. + 105. * 1.001 / (10. * 0.999)) + 25e-6 * 105. * 1.001;
    println!(
        "Static HOT5 screen: low {low:.4} V, rising {uv:.4} V, allowance {:.1} mV",
        1000. * (low - uv)
    );
    // Current in mA, resistance in kohm. R31 assumes the reference has not come up.
    let hot = 9.7
        + 2.4
        + 2. * 0.065
        + 2. * 0.010
        + high / (5.6 * 0.99)
        + high / (115. * 0.999)
        + high / (10. * 0.999);
    let monitor = 2.4 + high / (10. * 0.99);
    let mut t=String::from("Refs\tVin_case_V\tStatic_load_mA\tAssumed_overhead_mA\tDissipation_mW\tTj_at_85C\tAmbient_at_Tj125C\n");
    for (refs, vin, i) in [
        ("U3", 15., hot),
        ("U3", 16., hot),
        ("U37", 15., monitor),
        ("U38 U39 each", 17., monitor),
    ] {
        for overhead in [0.7025, 2.0025] {
            let mw = (vin - low) * i + vin * overhead;
            let rise = 235. * mw / 1000.;
            writeln!(
                t,
                "{refs}\t{vin:.1}\t{i:.3}\t{overhead:.4}\t{mw:.2}\t{:.2}\t{:.2}",
                85. + rise,
                125. - rise
            )
            .unwrap();
        }
    }
    write("Rail-screen.tsv", t).unwrap();
}
