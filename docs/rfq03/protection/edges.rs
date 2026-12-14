//! Historic fault-interface sensitivities. Time in ns, capacitance in pF,
//! voltage in V. Ideal switches and constant loads, never a shutdown guarantee.
use std::fs;

fn step(v0: f64, target: f64, tau: f64, t: f64) -> f64 {
    target + (v0 - target) * (-t / tau).exp()
}
fn crossing(v0: f64, target: f64, tau: f64, level: f64) -> Option<f64> {
    if v0 < level && level < target {
        Some(tau * ((target - v0) / (target - level)).ln())
    } else {
        None
    }
}

const LOW_RAIL: f64 = 3.135;
const R_MAX: f64 = 10_100.;
fn open_high(sink_ua: f64, load_ohm: f64) -> f64 {
    (LOW_RAIL - R_MAX * sink_ua * 1e-6) / (1. + R_MAX / load_ohm)
}
fn open_time(sink_ua: f64, cable_pf: f64, level: f64) -> Option<f64> {
    let tau = R_MAX * (cable_pf + 4. + 5.) * 1e-3;
    crossing(0., open_high(sink_ua, f64::INFINITY), tau, level)
}

fn check(log: &str, key: &str, expected: f64, tol: f64) {
    let mut values = log.lines().filter_map(|line| {
        let (name, rhs) = line.split_once('=')?;
        if name.trim() != key {
            return None;
        }
        Some(
            rhs.split_whitespace()
                .next()
                .unwrap()
                .parse::<f64>()
                .unwrap(),
        )
    });
    let value = values.next().unwrap_or_else(|| panic!("missing {key}"));
    assert!(
        values.next().is_none() && (value - expected).abs() <= tol,
        "SPICE {key}: {value} vs {expected}"
    );
}

fn main() {
    let log = fs::read_to_string("spice.log").unwrap();
    let max_tau = 1.01 * 105.;
    let min_tau = 0.99 * 95.;
    let ideal = crossing(0., LOW_RAIL, max_tau, 1.92).unwrap();
    let fast = crossing(0., 3.465, min_tau, 1.48).unwrap();
    // Reproduce both printed numbers before changing any assumption.
    assert_eq!(format!("{:.1}", ideal + 6.5), "107.0");
    assert_eq!(format!("{fast:.1}"), "52.4");
    println!("C55 replay: RC plus 6.5 ns = {:.2} ns. Single ideal pulse to lower threshold = {fast:.2} ns.",ideal+6.5);
    let reduced = crossing(0., LOW_RAIL - 0.4, max_tau, 1.92).unwrap();
    let loaded = crossing(0., LOW_RAIL - 0.4, 1.01 * (105. + 4.5), 1.92).unwrap();
    let raised = crossing(0.4, 3.465, min_tau, 1.48).unwrap();
    println!(
        "Sensitivity: reduced high {:.2} ns, also adding 4.5 pF {:.2} ns (both include 6.5 ns).",
        reduced + 6.5,
        loaded + 6.5
    );
    println!("Fast RC from 0.4 V to 1.48 V toward 3.465 V = {raised:.2} ns.");
    check(&log, "ideal_t", (10. + ideal) * 1e-9, 1e-11);
    check(&log, "reduced_t", (10. + loaded) * 1e-9, 1e-11);

    let tau = 104.5;
    let first = step(0., 3.3, tau, 40.);
    let second = step(step(first, 0., tau, 20.), 3.3, tau, 40.);
    let gap = tau * (first * (-40.0_f64 / tau).exp() / (1.48 - first)).ln();
    assert!(first < 1.48 && second > 1.48 && second < 1.92);
    for (delta, above) in [(-0.1, true), (0.1, false)] {
        assert_eq!(
            step(step(first, 0., tau, gap + delta), 3.3, tau, 40.) > 1.48,
            above
        );
    }
    println!("Two 40 ns pulses, 20 ns gap: {first:.5} V then {second:.5} V. Gap for second peak = 1.48 V: {gap:.2} ns.");
    check(&log, "first", first, 2e-5);
    check(&log, "second", second, 2e-5);

    let limit = (LOW_RAIL - 2.7) * 1e6 / R_MAX;
    println!("Open input: sink for exactly 2.7 V = {limit:.3} uA at 3.135 V and 10.1 kohm.");
    assert!(open_time(limit + 0.01, 0., 2.7).is_none());
    assert!(open_time(limit - 0.01, 0., 2.7).is_some());
    for sink in [10., 20., 40., 45.] {
        let v = open_high(sink, f64::INFINITY);
        let probed = open_high(sink, 1e6);
        let time = open_time(sink, 500., 2.7)
            .map_or("unreachable".into(), |v| format!("{:.3} us", v / 1000.));
        println!("{sink:.0} uA: {v:.4} V, {:.4} V with 1 Mohm. 500 pF to 2.7 V without instrument: {time}.",probed);
    }
    for cable in [0., 100., 500., 1000.] {
        let logic = open_time(20., cable, 2.).unwrap();
        let contract = open_time(20., cable, 2.7).unwrap();
        println!(
            "20 uA, {cable:4.0} pF + 9 pF: 2.0 V at {:.3} us, 2.7 V at {:.3} us.",
            logic / 1000.,
            contract / 1000.
        );
        if cable == 500. {
            check(&log, "logic_t", (10. + logic) * 1e-9, 1e-10);
            check(&log, "contract_t", (10. + contract) * 1e-9, 1e-10);
        }
    }
    println!("Six ngspice quantities agree. No end-to-end time bound.");
}
