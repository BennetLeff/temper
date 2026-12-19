use std::{collections::BTreeMap, fmt::Write, fs, process::Command};

// Deliberately narrow reader for the pinned KiCad XML export. No footprint-derived values.
fn inventory(xml: &str) -> BTreeMap<String, &str> {
    let mut pins = BTreeMap::new();
    for c in xml.split(r#"<comp ref=""#).skip(1) {
        let id = c.split_once('"').unwrap().0;
        let value = c
            .split_once("</comp>")
            .unwrap()
            .0
            .split_once("<value>")
            .unwrap()
            .1
            .split_once("</value>")
            .unwrap()
            .0;
        assert!(pins.insert(id.to_owned(), value).is_none());
    }
    for net in xml.split("<net code=").skip(1) {
        let name = net
            .split_once(" name=\"")
            .unwrap()
            .1
            .split_once('"')
            .unwrap()
            .0;
        for node in net
            .split_once("</net>")
            .unwrap()
            .0
            .split(r#"<node ref=""#)
            .skip(1)
        {
            let (id, rest) = node.split_once("\" pin=\"").unwrap();
            let pin = rest.split_once('"').unwrap().0;
            assert!(pins.insert(format!("{id}.{pin}"), name).is_none());
        }
    }
    pins
}

// Values in farads and ohms. The same part can have multiple parallel terminals.
struct Bank {
    name: &'static str,
    caps: &'static [(&'static str, f64)],
    bleed: &'static [&'static str],
    ohms: f64,
    tau: f64,
}

fn verify(xml: &str) -> [Bank; 2] {
    let pins = inventory(xml);
    let check = |ids: &str, mpn: &str, nets: &str| {
        for id in ids.split_whitespace() {
            assert_eq!(pins[id], mpn, "{id}");
            for (i, net) in nets.split_whitespace().enumerate() {
                let key = format!("{id}.{}", i + 1);
                assert_eq!(pins[&key], net, "{key}");
            }
        }
    };
    check("C5 C6", "B32676G1905K000", "bus_p bus_p hv_ret hv_ret");
    check("C38 C39 C40 C41", "B32652A0104K000", "bus_p hv_ret");
    check("C21 C22 C23 C151 C152", "B32654A1104K000", "res_a sw_b");
    check("R3", "RC1206FR-07220KL", "bus_p busbleed_mid");
    check("R4", "RC1206FR-07220KL", "busbleed_mid hv_ret");
    check("R22", "RC1206FR-07470KL", "res_a crbleed_1");
    check("R23", "RC1206FR-07470KL", "crbleed_1 crbleed_2");
    check("R24", "RC1206FR-07470KL", "crbleed_2 crbleed_3");
    check("R25", "RC1206FR-07470KL", "crbleed_3 sw_b");
    // A missing TCO feed does not imply the rectifier is isolated.
    check("BR1", "GBJ2510-F", "rect_p l_filt n_filt rect_n");
    check("J3", "B2P3-VH(LF)(SN)", "l_filt tco_l");
    check("PS2", "IRM-20-24", "tco_l n_filt n_ls v24_raw");
    for (id, net) in [
        ("J7", "rect_p"),
        ("J8", "bus_p"),
        ("J9", "rect_n"),
        ("J10", "hv_ret"),
    ] {
        check(id, "74650074", net);
    }
    check(
        "U3",
        "TPS70950DBVR",
        "v15_ls ocp_kelvin_p v15_ls u_ldo-nc hot5",
    );
    check(
        "U4",
        "AMC1311BDWVR",
        "hot5 vsense_in ocp_kelvin_p ocp_kelvin_p selv_gnd vbus_n vbus_p v3v3",
    );

    [
        Bank {
            name: "Bus",
            caps: &[
                ("C5", 9e-6),
                ("C6", 9e-6),
                ("C38", 1e-7),
                ("C39", 1e-7),
                ("C40", 1e-7),
                ("C41", 1e-7),
            ],
            bleed: &["R3", "R4"],
            ohms: 220e3,
            tau: 8.096,
        },
        Bank {
            name: "Tank",
            caps: &[
                ("C21", 1e-7),
                ("C22", 1e-7),
                ("C23", 1e-7),
                ("C151", 1e-7),
                ("C152", 1e-7),
            ],
            bleed: &["R22", "R23", "R24", "R25"],
            ohms: 470e3,
            tau: 0.940,
        },
    ]
}

#[test]
fn rejects_component_and_connection_changes() {
    let xml = fs::read_to_string("section.xml").unwrap();
    verify(&xml);
    for (before, after) in [
        ("<value>B32676G1905K000", "<value>B32656G0275J000"),
        ("<value>RC1206FR-07220KL", "<value>RC1206FR-07470KL"),
        (r#"name="crbleed_2""#, r#"name="open_bleed""#),
        (r#"ref="C5" pin="4""#, r#"ref="C5" pin="5""#),
        (r#"ref="U4" pin="1""#, r#"ref="U4" pin="9""#),
        (r#"name="tco_l""#, r#"name="l_filt""#),
    ] {
        let modified = xml.replace(before, after);
        assert_ne!(modified, xml);
        assert!(
            std::panic::catch_unwind(|| verify(&modified)).is_err(),
            "{before}"
        );
    }
}

fn main() {
    let xml = fs::read_to_string("section.xml").unwrap();
    let banks = verify(&xml);
    println!("stage15b KiCad export matched 11 capacitors, 6 bleeders and 9 supply / sensing components.");
    let mut deck = String::from(
        "Normalized dedicated bleed paths only\n.options reltol=1e-8 abstol=1e-14 vntol=1e-10\n",
    );
    let mut expected = BTreeMap::new();
    let mut count = 0;
    for b in banks {
        let c = b.caps.iter().map(|(_, value)| value).sum::<f64>();
        let r = b.ohms * b.bleed.len() as f64;
        assert!((r * c - b.tau).abs() < 1e-12);
        println!(
            "{} {:.3} uF, {:.0} kOhm. Nominal tau {:.6} s, tolerance endpoints {:.6} to {:.6} s.",
            b.name,
            c * 1e6,
            r * 1e-3,
            b.tau,
            b.tau * 0.99 * 0.9,
            b.tau * 1.01 * 1.1
        );

        for (rf, cf) in [(1., 1.), (0.99, 0.9), (0.99, 1.1), (1.01, 0.9), (1.01, 1.1)] {
            for mode in ["isolated", "held"]
                .into_iter()
                .chain(b.bleed.iter().copied())
            {
                count += 1;
                let top = format!("n{count}");
                for (id, value) in b.caps {
                    writeln!(deck, "{id}_{count} {top} 0 {:e} ic=1", value * cf).unwrap();
                }
                let mut node = top.clone();
                for (i, &id) in b.bleed.iter().enumerate() {
                    let next = if i + 1 == b.bleed.len() {
                        "0".to_owned()
                    } else {
                        format!("{top}_{i}")
                    };
                    if id != mode {
                        writeln!(deck, "{id}_{count} {node} {next} {:e}", b.ohms * rf).unwrap();
                    }
                    node = next;
                }
                if mode == "held" {
                    writeln!(deck, "Vhold{count} {top} 0 1").unwrap();
                }
                for (i, x) in [0.25, 1., 3.].into_iter().enumerate() {
                    let label = format!("v{count}_{i}");
                    let want = if mode == "isolated" {
                        f64::exp(-x / (rf * cf))
                    } else {
                        1.
                    };
                    writeln!(deck, ".meas tran {label} find v({top}) at={:.9}", x * b.tau).unwrap();
                    assert!(expected.insert(label, (want, b.name, mode)).is_none());
                }
            }
        }
    }

    deck.push_str(".tran 0.002 24.29 0 0.002 uic\n.end\n");
    fs::write("bleed.cir", deck).unwrap();
    let output = Command::new("ngspice")
        .args(["-n", "-b", "bleed.cir"])
        .output()
        .unwrap();
    let log = String::from_utf8(output.stdout).unwrap();
    let err = String::from_utf8_lossy(&output.stderr);
    assert!(
        output.status.success() && !log.contains("failed!") && !err.contains("Error"),
        "{log}\n{err}"
    );
    let samples = expected.len();
    for line in log.lines() {
        if let Some((name, value)) = line.split_once('=') {
            if let Some((want, bank, mode)) = expected.remove(name.trim()) {
                let actual = value.trim().parse::<f64>().unwrap();
                assert!(
                    (actual - want).abs() < 2e-6,
                    "{bank} {mode} {name} measured {actual}, expected {want}"
                );
            }
        }
    }
    assert!(
        expected.is_empty(),
        "Missing measurements: {expected:?}\n{err}"
    );
    assert_eq!((count, samples), (50, 150));
    println!("ngspice matched {samples} normalized voltages in {count} circuits within 0.000002 at 0.25, 1 and 3 nominal time constants.");
    println!(
        "At one nominal time constant, V/V0 = {:.6}, E/E0 = {:.6} for the nominal isolated path.",
        (-1f64).exp(),
        (-2f64).exp()
    );
    println!("Each single open or continued ideal supply retained V/V0 = 1 in this reduced model. No shutdown or restart time established.");
}
