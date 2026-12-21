//! Parametric screens. The references and operating assumptions are in README.md.
use super::{write, Write};
pub fn calculate((high, low): (f64, f64)) {
    let mut t = String::from("Case\tQuantity\tValue\tUnit\n");
    let mut add = |test: &str, metric: &str, value: f64, u: &str| {
        assert!(value.is_finite());
        writeln!(t, "{test}\t{metric}\t{value:.5}\t{u}").unwrap()
    };
    for vac in [108., 120., 132.] {
        let c = format!("line {vac} Vrms");
        let peak = vac * 2_f64.sqrt();
        add(
            &c,
            "U36 IF peak upper, -1% resistors, zero Vf",
            peak / (66. * 0.99),
            "mA",
        );
        add(
            &c,
            "U36 IF peak example, +1% resistors, 1.5 V drop",
            (peak - 1.5) / (66. * 1.01),
            "mA",
        );
        // One resistor high and others low gives highest individual dissipation.
        for n in [4, 3] {
            let r = 16500. * 1.01;
            let total = r + 16500. * 0.99 * (n - 1) as f64;
            add(
                &c,
                &format!("R67-70 worst individual, {n} remaining"),
                r * (vac / total).powi(2) * 1000.,
                "mW",
            );
        }
        add(
            &c,
            "R67-70 total upper at nominal line case",
            vac * vac / (66000. * 0.99),
            "W",
        );
        for pf in [1., 0.95, 0.90] {
            let i = 1800. / (vac * pf);
            add(&c, &format!("1800 W input, PF {pf}"), i, "Arms");
            add(&c, &format!("input at 15 A, PF {pf}"), 15. * vac * pf, "W");
        }
    }
    add(
        "U36",
        "R125 sink at 3.3 V, -1%, VCE=0",
        3300. / (33. * 0.99),
        "uA",
    );
    add(
        "gate",
        "Qg at 10 V x 60 kHz, typical example",
        234e-9 * 60000. * 1000.,
        "mA",
    );
    add(
        "gate",
        "extra 1 nF x 10 V x 60 kHz",
        1e-9 * 10. * 60000. * 1000.,
        "mA",
    );
    add("split", "U41/U42 programmed span", high, "V");
    add("split", "U26 programmed span", low, "V");
    add(
        "split",
        "nominal without Iref",
        1.24 * (1. + 6.2 / 10.),
        "V",
    );
    add(
        "split",
        "ideal high side positive gate swing",
        high - 1.24 * 1.62,
        "V",
    );
    add(
        "split",
        "ideal low side positive gate swing",
        low - 1.24 * 1.62,
        "V",
    );
    // Static fault screen, conductances in mS. Model the disabled output
    // and its gate as an ideal short to VSS for maximum pull-down load.
    // The extra sink is a KCL residual, not an assumed protection path.
    for (case, supply, legs) in [("U18 or U20 open", high, 1.), ("U16 open", low, 2.)] {
        let up = legs / 4.99;
        let down = 1. / 16.20 + 1. / 14.42 + 1. / 17.68 + legs / 10.;
        let v = supply * up / (up + down);
        let residual = (supply - 6.3) * up - 6.3 * down;
        assert!(residual > 0. && v > 6.3 && v < supply);
        add(case, "resistor-only split, outputs held low", v, "V");
        add(
            case,
            "rail where resistor-only split reaches 6.3 V",
            6.3 * (up + down) / up,
            "V",
        );
        add(
            case,
            "additional sink needed at 6.3 V split",
            residual,
            "mA",
        );
    }
    add(
        "damping",
        "current at 250 mW, R +1%",
        (0.25_f64 / (0.68 * 1.01)).sqrt(),
        "Arms",
    );
    add(
        "damping",
        "resistor loss at capacitor catalog ripple, nominal R",
        2.32_f64.powi(2) * 0.68,
        "W",
    );
    for i in [15., 20., 25.] {
        add(
            "L1",
            &format!("both windings at {i} Arms, 20 C typical DCR only"),
            2. * 0.0045 * i * i,
            "W",
        );
    }
    for a in [17.5, 20., 24., 28.] {
        let case = format!("R5 {a} Arms");
        add(&case, "nominal I squared R", a * a * 0.001, "W");
        let initial = a * a * 0.00101;
        add(&case, "high initial tolerance, no drift", initial, "W");
        add(
            &case,
            "ambient at P curve crossover, high initial R only",
            170. - 100. * initial,
            "degC",
        );
    }
    for temp in [70., 85., 90., 95., 100., 110.] {
        let case = format!("R5 {temp} C ambient");
        let allowance = (170. - temp) / 100.;
        add(&case, "Vishay P curve", allowance, "W");
        add(
            &case,
            "margin at 28 Arms high initial tolerance, no drift",
            1000. * (allowance - 28. * 28. * 0.00101),
            "mW",
        );
    }
    add("F1", "135 percent", 25. * 1.35, "Arms");
    add("F1", "200 percent", 25. * 2., "Arms");
    add(
        "J1",
        "nominal square pin diagonal",
        0.9 * 2_f64.sqrt(),
        "mm",
    );
    add(
        "J1",
        "nominal diameter less square diagonal",
        1.3 - 0.9 * 2_f64.sqrt(),
        "mm",
    );
    add(
        "J1",
        "example diameter at -80 um less square diagonal",
        1.22 - 0.9 * 2_f64.sqrt(),
        "mm",
    );
    add(
        "RV1",
        "diametral play at nominal drill and maximum lead",
        1.2 - 0.86,
        "mm",
    );
    write("Stress.tsv", t).unwrap();
}
