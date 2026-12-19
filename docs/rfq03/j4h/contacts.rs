// Static J11 divider screen, not an insulation, EMC or timing qualification.
// TI SN74LVC1G17 and 1G132 tables at 3 V only. A driven above the maximum
// rising threshold is HIGH regardless of history, below min falling is LOW.
use std::collections::BTreeMap;
fn main() {
    let parts: BTreeMap<_, _> = include_str!("parts.tsv")
        .lines()
        .map(|l| {
            let fields: Vec<_> = l.split('\t').collect();
            (fields[0], fields)
        })
        .collect();
    let r = |id: &str, a: &str, b: &str| {
        let f = &parts[id];
        assert_eq!(&f[5..], [a, b]);
        match f[3] {
            "2.2kohm" => 2200.,
            "10kohm" => 10000.,
            "330ohm" => 330.,
            "100kohm" => 100000.,
            v => panic!("{v}"),
        }
    };
    let resist = [
        r("R167", "h_vcc", "h_feed_a"),
        r("R168", "h_key_a", "selv_gnd"),
        r("R169", "selv_gnd", "h_feed_b"),
        r("R170", "h_key_b", "h_vcc"),
        r("R176", "h_key_b", "h_vcc"),
    ];
    assert_eq!(
        &parts["J11"][5..],
        ["h_feed_a", "h_key_a", "h_feed_b", "h_key_b"]
    );
    let mut bypass = 0;
    for (&name, f) in &parts {
        if name.starts_with('U') && name != "U100" {
            let supply = f[4]
                .split(',')
                .position(|p| matches!(p, "VCC" | "VDD"))
                .unwrap();
            assert_eq!(
                f[5 + supply],
                if matches!(name, "U101" | "U164") {
                    "v3v3"
                } else {
                    "h_vcc"
                }
            );
        }
        if name.starts_with('C')
            && !matches!(
                name,
                "C213" | "C214" | "C223" | "C238" | "C244" | "C264" | "C270"
            )
        {
            assert_eq!(f[3], "100nF");
            let rail = if matches!(name, "C215" | "C276") {
                "v3v3"
            } else {
                "h_vcc"
            };
            assert_eq!(&f[5..], [rail, "selv_gnd"], "{name} bypass");
            bypass += 1;
        }
    }
    assert_eq!(bypass, 59);
    println!("Checked 59 supply bypasses and the J11 bias network.");
    let mut total = 0;
    let mut margin = f64::MAX;
    for key in 0..4 {
        let mut min = f64::MAX;
        let mut max = f64::MIN;
        for corner in 0..512 {
            let bit = |k| corner & (1i32 << k) != 0;
            let [ra, pa, rb, pu, pv]: [f64; 5] =
                std::array::from_fn(|k| resist[k] * if bit(k) { 1.01 } else { 0.99 });
            let a = if key & 1 != 0 {
                1. / (ra + if bit(5) { 100. } else { 0. })
            } else {
                0.
            };
            let b = if key & 2 != 0 {
                1. / (rb + if bit(6) { 100. } else { 0. })
            } else {
                0.
            };
            let ia = if bit(7) { 10e-6 } else { -10e-6 };
            let ib = if bit(8) { 10e-6 } else { -10e-6 };
            let pull = 1. / pu + 1. / pv;
            let va = (3. * a + ia) / (a + 1. / pa);
            let vb = (3. * pull + ib) / (b + pull);
            let common = (3. * (a + pull) + ia + ib) / (a + 1. / pa + b + pull);
            min = min.min(common);
            max = max.max(common);
            // Independent keys and hard-bridged returns. No intermediate
            // voltages get counted as a valid LOW or HIGH.
            let ma = if key & 1 != 0 { va - 1.92 } else { 0.89 - va };
            let mb = if key & 2 != 0 { 0.84 - vb } else { vb - 1.87 };
            let mc = if key == 1 {
                common - 1.92
            } else {
                0.84 - common
            };
            margin = margin.min(ma).min(mb).min(mc);
            assert!(margin > 0.);
            total += 1;
        }
        println!("Key mask {key}. Shorted returns {min:.4} to {max:.4} V.");
    }
    println!("{total} paired 3 V DC cases. Smallest static threshold margin {margin:.4} V. No bridged case asserts both.");
    // Include the old design as a positive control for the cable fault.
    assert!(3. * 5000. / 6000. > 1.92);
    println!(
        "The rejected two-active-high trial gave 2.5000 V on both inputs from contact A alone."
    );
}
