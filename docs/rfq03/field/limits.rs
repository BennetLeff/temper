// Independent sensitivity screens. SI units unless names carry units.
use std::{fs, process::Command};

fn module() {
    let land = fs::read_to_string("../sheet/candidate-libs/Converter_ACDC.pretty/Converter_ACDC_MeanWell_IRM-20-xx_THT.kicad_mod").unwrap();
    // Case 219A bottom view reflected into the board's front-side coordinates.
    let pads: Vec<_> = land.split("(pad \"").skip(1).collect();
    assert_eq!(pads.len(), 4);
    for (idx, (x, y)) in [(0., 0.), (0., 20.8), (45., 20.8), (45., 12.8)]
        .into_iter()
        .enumerate()
    {
        let pad = pads[idx];
        assert!(pad.starts_with(&format!("{}\" thru_hole ", idx + 1)));
        let pad = pad.split("(layers").next().unwrap();
        assert!(
            pad.contains(&format!("(at {x} {y})"))
                && pad.contains("(size 3 3)")
                && pad.contains("(drill 1.5)")
        );
    }
    println!("Case 219A nominal pin centres match all 4 pads. Nominal radial slack {:.2} mm before tolerances.",(1.5-1.04)/2.);
    // 12–24 V horizontal curve, >=100 Vac. No interpolation past the chart.
    let budget = |air: f64| {
        let t = air + 3.5;
        match t {
            -35.0..=55.0 => Some(1.),
            55.0..=60.0 => Some(1. - 0.06 * (t - 55.)),
            60.0..=70.0 => Some(0.70 - 0.02 * (t - 60.)),
            70.0..=85.0 => Some(0.50 - 0.20 * (t - 70.) / 15.),
            _ => None,
        }
    };
    for air in [51.5, 61., 70., 76., 81.5, 93.] {
        if let Some(f) = budget(air) {
            let watts = f * 21.6;
            println!("Local air {air:4.1} C at 3000 m: PS1 {:.3} W, PS2 {:.3} W. With 10% reserve PS2 {:.3} W.",f*21.,watts,0.9*watts);
        } else {
            println!("{air} C outside curve. No budget.");
        }
    }
    let high = 21.6 * budget(76.).unwrap();
    assert!(high < 9.59 && 0.9 * high > 7.08 && 0.9 * high < 7.26);
    assert!(budget(82.).is_none());
    for load in [7.08, 9.59] {
        let air = (0..=8150)
            .rev()
            .find(|i| budget(*i as f64 / 100.).unwrap() * 21.6 * 0.9 >= load)
            .unwrap();
        println!(
            "Illustrative {load:.2} W permits local air through {:.2} C with 10% reserve.",
            air as f64 / 100.
        );
    }
    // Worst directions of the assumed divider current and ±1% errors. Full ripple
    // magnitude in each direction as a sensitivity, independent of set tolerance.
    let ctrl = |v: f64, rt: f64, rb: f64, i: f64| (v - i * rt) * rb / (rt + rb);
    let min = ctrl(24. * 0.98 - 0.18, 101000., 26730., 10e-6);
    let max = ctrl(24. * 1.02 + 0.18, 99000., 27270., 0.);
    assert!(min > 2.1 && max < 5.5 && ctrl(27., 99000., 27270., 0.) > 5.5);
    println!("U41/U42 CTRL screen {min:.3}..{max:.3} V. At 27 V, unloaded worst divider {:.3} V exceeds 5.5 V.",ctrl(27.,99000.,27270.,0.));
    for base in [3_f64, 5.5, 8.] {
        let air = 1.14 * base;
        println!("Example {base:.1} mm air base -> {air:.2} mm, U71 package margin {:+.2} mm, provisional PCB clearance {:.2} mm.",8.-air,8_f64.max(air));
    }
}

fn thresholds() {
    let mut lo = f64::INFINITY;
    let mut hi = 0_f64;
    for code in 0..16 {
        let pick = |i, a, b| if code & (1 << i) != 0 { a } else { b };
        let top = pick(0, 74250., 75750.);
        let bottom = pick(1, 9990., 10010.);
        let v =
            pick(2, 2.470 - 0.034, 2.520 + 0.034) * (1. + top / bottom) + pick(3, 0., 6.5e-6) * top;
        lo = lo.min(v);
        hi = hi.max(v);
    }
    assert!(lo > 19.2 && hi < 22.8);
    println!("16 TL431 reference-divider cases {:.3}..{:.3} V, nominal {:.3} V at 2 uA. No dynamic UVLO guarantee.",lo,hi,2.495*8.5+2e-6*75000.);
    let led = (lo - 2.6 - 1.6) / (3300. * 1.01);
    let ctr = 3.465 / (9900. * led);
    let gate = |rail: f64, low: f64, high: f64, vce: f64| (rail - vce) * low / (low + high);
    let weak = gate(lo, 4990. * 0.99, 10100., 0.4);
    let strong = gate(25.2, 4990. * 1.01, 9900., 0.);
    assert!(weak > 4.5 && strong < 10.);
    println!("U82 stress example {:.2} mA LED, {:.2}% transfer needed for full pull-up current. Gate divider {:.2}..{:.2} V if saturated.",led*1e3,ctr*100.,weak,strong);
    // 2 coils at 20 C, both mirrors, both optical drivers, proof branch and divider.
    let field = 2. * 25.2 / 240. + 3. * 25.2 / 3267. + 2. * 25.2 / 9900. + 25.2 / (74250. + 9990.);
    println!(
        "25.2 V resistive allocation {:.1} mA / {:.2} W, excluding cold and faults.",
        field * 1000.,
        field * 25.2
    );
    // CT midpoint includes both new resistor strings. Each polarity has its own offset.
    let mut band = (f64::INFINITY, 0_f64);
    let mut shift = 0_f64;
    for bits in 0..1024 {
        let r = |i, nom: f64, tol: f64| nom * (1. + if bits & (1 << i) != 0 { tol } else { -tol });
        let rail = r(0, 3.3, 0.05);
        let (a, b, c, d) = (
            r(1, 100e3, 0.01),
            r(2, 3300., 0.01),
            r(3, 3300., 0.01),
            r(4, 100e3, 0.01),
        );
        let (up, dn) = (1. / r(5, 1000., 0.001), 1. / r(6, 1000., 0.001));
        let mid = rail * (up + 1. / (a + b)) / (up + dn + 1. / (a + b) + 1. / (c + d));
        shift = shift.max((mid - rail * up / (up + dn)).abs());
        let delta = if bits & 128 == 0 {
            (rail - mid) * b / (a + b)
        } else {
            mid * c / (c + d)
        };
        let offset = if bits & 256 == 0 { -0.005 } else { 0.005 };
        let amps = 100. * (delta + offset) / r(9, 1.5, 0.01);
        band = (band.0.min(amps), band.1.max(amps));
    }
    assert!(band.0 > 2.8 && band.1 < 4.2 && shift < 0.001);
    println!("1024 CT corners, ideal 1:100 transfer {:.2}..{:.2} A peak. Added midpoint shift <= {:.3} mV.",band.0,band.1,shift*1000.);
}

fn spice(deck: &str) -> impl Fn(&str) -> f64 {
    assert!(!deck.contains('@'));
    fs::write("trial.cir", deck).unwrap();
    let result = Command::new("ngspice")
        .args(["-n", "-b", "trial.cir"])
        .output()
        .unwrap();
    let log = String::from_utf8(result.stdout).unwrap();
    let err = String::from_utf8(result.stderr).unwrap();
    assert!(
        result.status.success()
            && !log.contains("failed!")
            && !err.to_lowercase().contains("error")
            && !err.contains("aborted"),
        "{log} {err}"
    );
    move |key| {
        let line = log
            .lines()
            .find(|l| l.split_whitespace().next() == Some(key))
            .unwrap();
        let v: f64 = line.split_whitespace().nth(2).unwrap().parse().unwrap();
        assert!(v.is_finite());
        v
    }
}

fn coils() {
    let mut max_v = 0_f64;
    for inductance in [0.25, 1., 4., 9.6] {
        for v in [22.8_f64, 25.2] {
            let mut delays = vec![];
            for clamp in [0.4, 40., 58.1] {
                let deck = include_str!("coil.cir")
                    .replace("@L@", &inductance.to_string())
                    .replace("@VS@", &v.to_string())
                    .replace("@CLAMP@", &clamp.to_string());
                let m = spice(&deck);
                let i = v / 240.25;
                let dt = m("tenth") - 0.001;
                let expected =
                    inductance / 240.05 * ((240.05 * i + clamp) / (24.005 * i + clamp)).ln();
                assert!((dt - expected).abs() < 2e-6 && (m("initial_i") - i).abs() < 1e-6);
                assert!((m("peak") - v - clamp).abs() < 0.02);
                max_v = max_v.max(m("peak"));
                delays.push(dt * 1000.);
            }
            assert!(delays[0] > delays[1] && delays[1] > delays[2]);
            println!("Forced 0.4 / 40 / 58.1 V at {inductance:.2} H, {v:.1} V: {:.3} / {:.3} / {:.3} ms to 10% coil current.",delays[0],delays[1],delays[2]);
        }
    }
    assert!(max_v > 83. && max_v < 84.);
    println!("24 ideal RL runs. Largest modeled drain {max_v:.2} V. No release or transient rating inferred.");
}

fn ct() {
    let mut runs = 0;
    for freq in ["20k", "60k", "80k"] {
        for phase in ["0", "1.57079633", "3.14159265", "4.71238898"] {
            for (amp, tau, load, fault, early, late, shared) in [
                ("2", "100", "1e9", "1e9", false, false, false),
                ("5", "100", "1e9", "1e9", true, true, true),
                ("20", "40u", "1e9", "1e9", true, false, true),
                ("5", "100", "1", "1e9", true, true, false),
                ("5", "100", "1e9", "1", false, false, true),
            ] {
                let deck = include_str!("current.cir")
                    .replace("@FREQ@", freq)
                    .replace("@AMP@", amp)
                    .replace("@TAU@", tau)
                    .replace("@LOAD@", load)
                    .replace("@FAULT@", fault)
                    .replace("@PHASE@", phase);
                let m = spice(&deck);
                assert_eq!(m("pos_peak").max(m("neg_peak")) > 0., early);
                assert_eq!(m("old_peak") > 0., shared);
                for name in ["late_p", "late_n"] {
                    assert_eq!(m(name) > 0., late);
                }
                runs += 1;
            }
        }
    }
    assert_eq!(runs, 60);
    println!("60 CT runs. All 12 monitor-to-midpoint 1 ohm faults hide 5 A peak at the shared pickup. The new R193 branch detects both polarities in all 12.");
    println!("A direct 1 ohm fault on CT_POST hides 5 A in all 12 cases. Sustained 2 A peak also goes undetected.");
    println!("All 12 decaying 20 A / 40 us cases assert within the first cycle and are quiet after 150 us. No blanking fitted.");
}

fn main() {
    module();
    thresholds();
    coils();
    ct();
}
