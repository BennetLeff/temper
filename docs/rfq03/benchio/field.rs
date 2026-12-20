// Independent current allocation, tied to the compiled field branch values.
// Not a transient, an operating rating or a test of the contactors.
use std::{collections::BTreeMap, fs};
fn main() {
    let data = fs::read_to_string("trial/new.tsv").unwrap();
    let parts: BTreeMap<_, _> = data
        .lines()
        .map(|r| {
            let t: Vec<_> = r.split('\t').collect();
            (t[0], (t[1], t[3]))
        })
        .collect();
    let mut raw = fs::read_to_string("trial/xml-pins.tsv").unwrap();
    raw.make_ascii_lowercase();
    let field: Vec<_> = raw
        .lines()
        .filter_map(|l| {
            let (id, net) = l.split_once('\t').unwrap();
            (net == "field_24").then_some(id)
        })
        .collect();
    assert_eq!(
        field,
        [
            "d18.1", "d19.1", "j12.1", "j12.4", "j12.6", "k1.3", "k1.5", "k2.3", "k2.5", "r173.1",
            "r180.1", "r185.1", "r187.1"
        ]
    );
    for k in ["K1", "K2"] {
        assert_eq!(parts[k].0, "LC1D18BL");
    }
    let ohms = |r: &str, mpn: &str| {
        let (actual, value) = parts[r];
        assert_eq!(actual, mpn);
        value.strip_suffix("kohm").unwrap().parse::<f64>().unwrap() * 1000.
    };
    let mirror = |r| ohms(r, "RC2010FR-073K3L");
    let gate = |r| ohms(r, "0603WAF1002T5E");
    let divider = ohms("R185", "RT0603BRD0771K5L");
    assert_eq!(ohms("R186", "RT0603BRD0710KL"), 10000.);
    // Take a full rail across each first resistor. Include both mirrors, even
    // during the assumed simultaneous pickup. No credit for semiconductor drops.
    let loads = (1. / gate("R173")
        + 1. / gate("R180")
        + 1. / mirror("R175")
        + 1. / mirror("R182")
        + 1. / mirror("R187"))
        / 0.99
        + 1. / (divider * 0.999);
    let coil = 24_f64.powi(2) / 2.4;
    println!("rail_V\tcoil_ohm_each\tpair_mA\tresistor_branches_mA\tcombined_mA\tload_W\tremaining_of_12W");
    for v in [22.8, 24., 25.2] {
        // Sensitivities only. The winding resistance distribution is unknown.
        for frac in [1., 0.8, 0.6, 0.4] {
            let winding = coil * frac;
            let pair = 2. * v / winding;
            let aux = v * loads;
            let w = v * (pair + aux);
            println!(
                "{v:.1}\t{winding:.1}\t{:.2}\t{:.2}\t{:.2}\t{w:.3}\t{:.3}",
                pair * 1000.,
                aux * 1000.,
                (pair + aux) * 1000.,
                12. - w
            );
        }
    }
}
