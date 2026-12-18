// SI for volts and ohms. Microfarads times ohms gives microseconds.
use std::fs;
const UV: f64 = 3.3 * 0.96;
const OV: f64 = 3.3 * 1.04;
const ERR: f64 = 0.007;
const HYS: f64 = 0.008;
const LOAD: f64 = 1.5e-6;
const FLOOR: f64 = 3.150;
const CEIL: f64 = 3.465;

fn identity() {
    let parts = fs::read_to_string("values.tsv").unwrap();
    let pins = fs::read_to_string("pins.tsv").unwrap();
    let mut n = 0;
    for row in include_str!("../openanalog/components.tsv").lines().skip(1) {
        let col: Vec<_> = row.split('\t').collect();
        let [id, instance, mpn, value, nets] = col.as_slice() else {
            panic!("bad record")
        };
        if !matches!(*id, "U1" | "U3" | "R13" | "R14" | "R27" | "R28" | "C19") {
            continue;
        }
        let part = format!("{instance}\t{mpn}\t{value}");
        assert_eq!(parts.lines().filter(|s| *s == part).count(), 1, "{id} part");
        for (i, net) in nets.split(',').enumerate() {
            let pin = format!("{id}.{}\t{net}", i + 1);
            assert_eq!(pins.lines().filter(|s| *s == pin).count(), 1, "{id} pin");
        }
        n += 1;
    }
    assert_eq!(n, 7);
}

// Reproduce controller_calcs.py allocation, optionally substitute the wider VFB row.
#[derive(Clone, Copy)]
struct Band {
    lo: f64,
    hi: f64,
}
fn band(vfb: f64) -> Band {
    let tol = 0.001 + 60. * 25e-6;
    let ratio = |t: f64| 1. + 22.1 * (1. + t) / (7.06 * (1. - t));
    let lo = (0.8 - vfb) * ratio(-tol);
    let hi = (0.8 + vfb) * ratio(tol);
    let di = hi * (1. - hi / 15.375) / (8e-6 * 450e3);
    let ripple = di / (8. * 450e3 * 26.4e-6);
    println!(
        "{vfb:.3}\t{lo:.6}\t{hi:.6}\t{ripple:.6}\t{:.6}\t{:.6}",
        lo - ripple / 2.,
        hi + ripple / 2.
    );
    Band {
        lo: lo - ripple / 2.,
        hi: hi + ripple / 2.,
    }
}
fn codes(b: Band) {
    println!("window_percent\tmin_UV_V\tmax_OV_V\tUV_recovery_spare_mV\tUV_trip_spare_mV\tOV_trip_spare_mV");
    for code in 3..=7 {
        let w = f64::from(code) / 100.;
        let uv = 3.3 * (1. - w);
        let ov = 3.3 * (1. + w);
        let min_uv = uv * (1. - ERR);
        let max_ov = ov * (1. + ERR) + 1010. * LOAD;
        let start = b.lo - uv * (1. + ERR) * (1. + HYS) - 1010. * LOAD;
        let low = b.lo - uv * (1. + ERR) - 1010. * LOAD;
        let high = ov * (1. - ERR) - b.hi;
        println!(
            "{code}\t{min_uv:.6}\t{max_ov:.6}\t{:.3}\t{:.3}\t{:.3}",
            start * 1e3,
            low * 1e3,
            high * 1e3
        );
        assert!(
            !(min_uv > FLOOR && max_ov < CEIL && start > 0.010 && low >= 0.030 && high >= 0.030)
        );
    }
    // Necessary conditions even with perfect external resistors and zero pin current.
    let needed_uv = 3.190 * (1. + ERR) / (1. - ERR);
    let needed_ov = 3.410 * (1. - ERR) / (1. + ERR);
    println!("full_FMEA_min_worst_UV_V\tallowed_UV_V\tfull_FMEA_max_worst_OV_V\tallowed_OV_V");
    println!(
        "{needed_uv:.6}\t{:.6}\t{needed_ov:.6}\t{:.6}",
        b.lo - 0.030,
        b.hi + 0.030
    );
    assert!(needed_uv > b.lo - 0.030 && needed_ov < b.hi + 0.030);
}
#[derive(Clone, Copy)]
struct Divider {
    top: f64,
    bottom: f64,
}
impl Divider {
    fn gain(self) -> f64 {
        1. + self.top / self.bottom
    }
    fn resistance(self) -> f64 {
        self.top / self.gain()
    }
    fn loaded_trip(self, threshold: f64, current: f64) -> f64 {
        threshold * self.gain() + current * self.top
    }
    fn sense(self, rail: f64, current: f64) -> f64 {
        (rail - current * self.top) / self.gain()
    }
    fn corner(self, top: f64, bottom: f64) -> Self {
        Self {
            top: self.top * (1. + 0.02 * top),
            bottom: self.bottom * (1. + 0.02 * bottom),
        }
    }
}
const FAST: Divider = Divider {
    top: 100.,
    bottom: 56200.,
};
const FILTER: Divider = Divider {
    top: 120.,
    bottom: 62000.,
};
fn evaluate(d: Divider, b: Band, normal: bool) {
    let lower = d.corner(-1., 1.);
    let upper = d.corner(1., -1.);
    let low = |t| lower.loaded_trip(t, -LOAD);
    let high = |t| upper.loaded_trip(t, LOAD);
    let u = low(UV * (1. - ERR));
    let v = high(UV * (1. + ERR));
    let x = low(OV * (1. - ERR));
    let y = high(OV * (1. + ERR));
    let release = b.lo - high(UV * (1. + ERR) * (1. + HYS));
    let recover = low(OV * (1. - ERR) * (1. - HYS)) - b.hi;
    println!(
        "{}\t{}\t{u:.6}\t{v:.6}\t{x:.6}\t{y:.6}\t{:.3}\t{:.3}\t{:.3}\t{:.3}",
        d.top,
        d.bottom,
        (b.lo - v) * 1e3,
        (x - b.hi) * 1e3,
        release * 1e3,
        recover * 1e3
    );
    let good = u > FLOOR
        && y < CEIL
        && b.lo - v >= 0.030
        && x - b.hi >= 0.030
        && release > 0.010
        && recover > 0.;
    assert_eq!(good, normal);
    if !normal {
        return;
    }
    // Use the slowest pole and smallest overdrive independently for conservative timing.
    let rmax = d.corner(1., 1.).resistance();
    let rmin = d.corner(-1., -1.).resistance();
    let up_factor = ((CEIL - b.lo) / (CEIL - y)).ln();
    let down_factor = ((b.hi - FLOOR) / (u - FLOOR)).ln();
    let t_fall = down_factor * rmax * 1.1;
    let t_rise = up_factor * rmax * 1.1;
    let max_cap = 1000. / (rmax * up_factor.max(down_factor));
    // Added disturbance test: 100 mV rail dip for 50 us from the low normal corner.
    let dip_factor = -(1. - (b.lo - v) / 0.1).ln();
    let min_cap = 50. / (rmin * dip_factor);
    let spare = |c: f64| b.lo - 0.100 * (1. - (-50. / (rmin * c)).exp()) - v;
    let overdrive = (u - FLOOR) / lower.gain() / UV * 100.;
    eprintln!(
        "R27={} ohm, worst settled UV overdrive {:.5} percent",
        d.top, overdrive
    );
    println!("cross_UV_us\tcross_OV_us\tmin_C_dip_uF\tmax_C_cross_uF\tdip_spare_0.9uF_mV\tdip_spare_0.5uF_mV");
    println!(
        "{t_fall:.6}\t{t_rise:.6}\t{min_cap:.6}\t{max_cap:.6}\t{:.3}\t{:.3}",
        spare(0.9) * 1e3,
        spare(0.5) * 1e3
    );
    assert!(max_cap > 1.1 && t_fall < 1000. && t_rise < 1000. && overdrive < 0.1);
    assert_eq!(min_cap < 0.9 && spare(0.9) > 0., d.top == 120.);
    assert!(spare(0.5) < 0.);
}
fn spice(b: Band) {
    let log = fs::read_to_string("spice.log").unwrap();
    let measure = |name: &str| {
        let mut values = log.lines().filter_map(|s| {
            let (label, v) = s.split_once('=')?;
            (label.trim() == name).then(|| v.trim().parse::<f64>().unwrap())
        });
        let x = values.next().unwrap();
        assert!(x.is_finite() && values.next().is_none());
        x
    };
    let time = |id: &str, t: f64| {
        let got = measure(id) * 1e6 - 10.;
        assert!(
            (got - t).abs() < 0.005,
            "SPICE disagreement {id} {got} vs {t}"
        );
        got
    };
    let voltage = |id: &str, v: f64| {
        let got = measure(id);
        assert!(
            (got - v).abs() < 2e-6,
            "SPICE disagreement {id} {got} vs {v}"
        );
        got
    };
    let old = voltage("old_v", FLOOR + (b.hi - FLOOR) * (-1_f64).exp());
    assert!(old > UV && FLOOR > UV * (1. - ERR));
    println!("R27_ohm\tSPICE_UV_us\tSPICE_OV_us\tSPICE_50us_dip_V");
    for (d, uv, ov, dip) in [
        (FAST, "uv_s", "ov_s", "pulse_v"),
        (FILTER, "uv2_s", "ov2_s", "other_v"),
    ] {
        let a = d.corner(1., 1.);
        let z = d.corner(1., -1.);
        let fall = time(
            uv,
            a.resistance()
                * 1.1
                * ((b.hi - FLOOR) / (a.loaded_trip(UV * (1. - ERR), -LOAD) - FLOOR)).ln(),
        );
        let rise = time(
            ov,
            z.resistance()
                * 1.1
                * ((CEIL - b.lo) / (CEIL - z.loaded_trip(OV * (1. + ERR), LOAD))).ln(),
        );
        let p = d.corner(-1., -1.);
        let tau = p.resistance() * 0.9;
        let change = 0.1 * (1. - (-50. / tau).exp());
        let bottom = voltage(dip, p.sense(b.lo - change, LOAD));
        let distance = b.lo - p.loaded_trip(UV * (1. + ERR), LOAD);
        if d.top == 100. {
            let start = time("low_s", -tau * (1. - distance / 0.1).ln());
            let end = time("high_s", 50. + tau * (change / distance).ln());
            assert!(start < 50. && end > 50. && bottom < UV * (1. + ERR));
            eprintln!("100 ohm dip below modeled trip for {:.4} us", end - start);
        } else {
            assert!(bottom > UV * (1. + ERR));
        }
        println!("{}\t{fall:.4}\t{rise:.4}\t{bottom:.6}", d.top);
    }
}
fn main() {
    identity();
    println!("VFB_span_V\tmin_DC_V\tmax_DC_V\tripple_pp_V\tmin_rail_V\tmax_rail_V");
    let b = band(0.012);
    let wide = band(0.016);
    codes(b);
    for (name, rail, ok) in [("owner", b, true), ("wide_VFB", wide, false)] {
        for d in [FAST, FILTER] {
            println!("{name}_R27_ohm\tshunt_ohm\tUV_min_V\tUV_max_V\tOV_min_V\tOV_max_V\tUV_spare_mV\tOV_spare_mV\tUV_recovery_mV\tOV_recovery_mV");
            evaluate(d, rail, ok);
        }
    }
    spice(b);
}
