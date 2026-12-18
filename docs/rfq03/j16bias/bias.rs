// Units are SI unless the variable or output names explicitly say otherwise.
use std::fmt::Write;
use std::fs;

// Reapply the existing field corrections on a temporary split schematic.
// The PCB copy required by trial() is disposable and never used as evidence.
#[allow(dead_code)]
mod fields {
    include!("../fieldcheck/audit.rs");
    pub fn prepare() {
        trial("all", true);
    }
}

const UP: f64 = 3240.;
const DOWN: f64 = 6040.;
const LIMIT: f64 = 1960.;
const EXCESS: f64 = 33e-6; // 25 uA plus 1+1+1+5 uA at the receivers

#[allow(dead_code)]
mod linear {
    include!("../edgewire/simulate.rs");
    use super::{DOWN, LIMIT, UP};
    fn nominal(sections: u32, line: f64, bridge: f64) -> Circuit {
        Circuit {
            v: 3.3,
            up: UP * f64::from(sections),
            b: 1e4,
            d: 1e6,
            c: 1.002e-9,
            h: line * 1e-12,
            sink: LIMIT + 20.,
            bridge,
        }
    }
    pub fn edges(up: u32, line: f64, bridge: f64) -> (f64, f64) {
        let mut rise = 0_f64;
        let mut fall = 0_f64;
        for v in [3.0, 3.135, 3.3, 3.465, 3.6] {
            for m in 0..64 {
                let r = |i| if m & (1i32 << i) == 0 { 0.99 } else { 1.01 };
                let mut x = nominal(up, line, bridge);
                x.v = v;
                x.up *= r(0);
                x.b *= r(1);
                x.d *= r(2);
                x.c = if m & 8 == 0 { 952e-12 } else { 1052e-12 };
                x.sink = LIMIT * r(4) + if m & 32 == 0 { 0. } else { 50. };
                rise = rise.max(x.bound(false));
                // A separate 3 V check permits the U37 reference HIGH to sag to 2.4 V.
                if v == 3. && line <= 5000. {
                    let pin = x
                        .step(State { wire: 0., pin: 0. }, 180e-6, false, 2.4, 1.)
                        .pin;
                    assert!(pin >= 0.75 * v);
                }
                fall = fall.max(x.bound(true));
            }
        }
        (rise, fall)
    }
    pub fn pulse(up: u32, line: f64, bridge: f64, channel: usize, time: f64) -> f64 {
        let a = nominal(up, line, bridge);
        let mut state = a.step(State { wire: 0., pin: 0. }, 0.1, channel != 3, 0., 0.);
        // Match the encoder's boundaries and the half-amplitude points of its ramps.
        let mut start = 0.;
        for boundary in [
            100.0005_f64,
            150.0005,
            500.0005,
            700.0005,
            1660.0005,
            1860.0005,
            time,
        ] {
            let end = boundary.min(time);
            let healthy = start < 150.0005
                || (500.0005..700.0005).contains(&start)
                || (1660.0005..1860.0005).contains(&start);
            let on = match channel {
                0 | 1 => healthy,
                3 => false,
                _ => true,
            };
            state = a.step(
                state,
                (end - start) * 1e-6,
                on,
                if start >= 100.0005 { 3.3 } else { 0. },
                0.,
            );
            if end == time {
                break;
            }
            start = end;
        }
        state.pin
    }
    pub fn decay(
        rail: f64,
        line: f64,
        up: u32,
        down: u32,
        mask: i32,
        leak: f64,
        time: f64,
    ) -> [f64; 2] {
        let r = |i| if mask & (1i32 << i) == 0 { 0.99 } else { 1.01 };
        let mut a = nominal(up, line, f64::INFINITY);
        a.up *= r(1);
        a.v = rail + leak * a.up;
        a.sink = DOWN * r(0) / f64::from(down);
        a.b *= r(2);
        a.c = if mask & 8 == 0 { 952e-12 } else { 1052e-12 };
        a.d = 1.01e6;
        let end = a.step(
            State {
                wire: rail,
                pin: rail,
            },
            time,
            true,
            0.,
            0.,
        );
        [end.wire, end.pin]
    }
}

fn sweep() {
    println!("pull_sections\tline_pF\tbridge_ohm\tcases\trise_us\tfall_us");
    for up in [5, 4] {
        for line in [100., 500., 1000., 2000., 3000., 5000.] {
            for bridge in [1e12, 47000., 39000.] {
                let (rise, fall) = linear::edges(up, line, bridge);
                println!("{up}\t{line}\t{bridge}\t320\t{rise:.6}\t{fall:.6}");
                assert!(rise <= 180. && fall <= 50.);
            }
        }
    }
    // Two bypassed sections and an excessive unbridged line are negative controls.
    assert!(linear::edges(3, 5000., 39000.).1 > 50.);
    assert!(linear::edges(5, 6000., 1e12).0 > 180.);
    println!("sections\tshunts\ttied_V\twith_R135_V");
    for up in [5, 4] {
        for down in [6, 5] {
            let pu = UP * 0.99 * f64::from(up);
            let pd = DOWN * 1.01 / f64::from(down);
            let dc = (3.6 / pu + EXCESS) / (1. / pu + 1. / pd);
            let check = dc + 0.101;
            println!("{up}\t{down}\t{dc:.6}\t{check:.6}");
            assert!(check < 0.8);
        }
    }
    let load = 3.6 * (6. / DOWN + 1. / 1e4 + 2. / 1e5) / 0.99 + EXCESS;
    let collision = load + 3.6 / (0.99 * LIMIT);
    println!("driven_mA\twith_collision_mA\t15V_sink_mA\t15V_resistor_mW");
    println!(
        "{:.6}\t{:.6}\t{:.6}\t{:.6}",
        load * 1e3,
        collision * 1e3,
        15e3 / (0.99 * LIMIT),
        225e3 / (0.99 * LIMIT)
    );
    assert!(collision < 0.006);
    println!("paired_pF\tcases\tmax_25uA_us\tmax_33uA_us");
    for line in [200., 1000., 4000., 10000., 20000., 30000.] {
        let mut worst = [0_f64; 2];
        let mut n = 0;
        for rail in [3., 3.135, 3.3, 3.465, 3.6] {
            for up in [5, 4] {
                for down in [6, 5] {
                    for mask in 0..32 {
                        for (i, leak) in [25e-6, EXCESS].iter().enumerate() {
                            let current = if mask & 16 == 0 { -leak } else { *leak };
                            let mut lo = 0.;
                            let mut hi = 1e-3;
                            for _ in 0..48 {
                                let t = (lo + hi) / 2.;
                                if linear::decay(rail, line, up, down, mask, current, t)[0] <= 0.8 {
                                    hi = t
                                } else {
                                    lo = t
                                }
                            }
                            assert!(hi < 1e-3);
                            worst[i] = worst[i].max(hi * 1e6);
                            n += 1;
                        }
                    }
                }
            }
        }
        println!("{line}\t{n}\t{:.6}\t{:.6}", worst[0], worst[1]);
        assert!(worst[1] >= worst[0]);
        assert_eq!(worst[1] <= 50., line <= 20000.);
    }
}

fn row(line: &str, n: usize) -> Vec<f64> {
    let cols: Vec<f64> = line
        .split_whitespace()
        .map(|x| x.parse().unwrap())
        .collect();
    assert_eq!(cols.len(), n);
    assert!(cols.iter().all(|v| v.is_finite()));
    cols
}
fn pulse(up: u32) {
    let pf = std::env::args()
        .nth(2)
        .unwrap_or("5000".into())
        .parse::<u32>()
        .unwrap();
    let ohm = std::env::args()
        .nth(3)
        .unwrap_or("47000".into())
        .parse::<u32>()
        .unwrap();
    assert!(matches!(pf, 2000 | 5000) && matches!(ohm, 39000 | 47000));
    let fault = f64::from(ohm);
    let mut err = 0_f64;
    let mut n = 0;
    let mut signals = String::from("us\tintact\tbridge\tlost\topen\tshorted\n");
    for line in fs::read_to_string("traces.dat").unwrap().lines().skip(1) {
        let v = row(line, 6);
        let time = v[0] * 1e6;
        if (time - 100. - 10. * f64::from(n)).abs() > 0.101 {
            continue;
        }
        write!(&mut signals, "{}", n * 10).unwrap();
        for (i, bridge) in [1e12, fault, fault, fault, 0.1].into_iter().enumerate() {
            err = err.max((linear::pulse(up, f64::from(pf), bridge, i, time) - v[i + 1]).abs());
            write!(&mut signals, "\t{:.6}", v[i + 1]).unwrap();
        }
        signals.push('\n');
        n += 1;
        if n == 201 {
            break;
        }
    }
    assert_eq!(n, 201);
    assert!(err < 0.001, "{err} V residual");
    fs::write("signals.tsv", signals).unwrap();
    eprintln!(
        "{up} sections, {pf} pF, {ohm} ohm, 1005 pulse comparisons, maximum residual {:.3} uV",
        err * 1e6
    );
}

fn decay(rail: f64) {
    let mut worst = 0_f64;
    let mut n = 0;
    let mut prior = 0.;
    let mut last = vec![];
    let mut crossing = [None; 6];
    let mut upper = [None; 6];
    let mut band = [None; 6];
    let thresholds = if rail == 3. {
        [0.8, 0.8, 0.89, 0.84, 0.84, 0.84]
    } else {
        [0.8; 6]
    };
    for line in fs::read_to_string("decay.dat").unwrap().lines().skip(1) {
        let v = row(line, 7);
        let t = v[0];
        assert!(t > prior && t - prior <= 2.001e-9);
        prior = t;
        let [wire, pin] = linear::decay(rail, 20000., 4, 5, 13, EXCESS, t);
        worst = worst.max((v[1] - wire).abs()).max((v[2] - pin).abs());
        for i in 0..6 {
            if v[i + 1] <= thresholds[i] {
                crossing[i].get_or_insert(t * 1e6);
            } else {
                assert!(crossing[i].is_none());
            }
            if v[i + 1] <= 2. {
                upper[i].get_or_insert(t * 1e6);
            }
            if v[i + 1] <= 0.8 {
                band[i].get_or_insert(t * 1e6);
            }
        }
        n += 1;
        last = v;
    }
    assert!(
        n >= 50000 && prior >= 99.999e-6 && worst < 1e-5,
        "{n} points, residual {worst} V"
    );
    eprintln!(
        "{rail} V, {n} decay time points, maximum residual {:.4} uV",
        worst * 1e6
    );
    println!("rail_V\tnode\tthreshold_V\tcrossing_us\tvalue_100us_V\tband_ns_per_V");
    for (i, name) in ["tied", "GPIO", "to_U9", "U22", "U23", "U46"]
        .into_iter()
        .enumerate()
    {
        let dt = (band[i].unwrap() - upper[i].unwrap()) * 1e3 / 1.2;
        let t = crossing[i].unwrap();
        if i != 1 {
            assert!(t < 50.);
        }
        if i == 3 || i == 4 {
            assert!(dt > 10.);
        }
        println!(
            "{rail}\t{name}\t{:.2}\t{t:.4}\t{:.6}\t{dt:.2}",
            thresholds[i],
            last[i + 1]
        );
    }
    assert!((last[6] - last[3] - 0.101).abs() < 0.001);
    if rail == 3. {
        println!("receiver\tmin_driven_HIGH\tVT_plus_max\tmax_driven_LOW\tVT_minus_min");
        for (name, r, p, plus, minus) in [
            ("U22", 101., 99000., 1.87, 0.84),
            ("U23", 101., 99000., 1.87, 0.84),
            ("U46", 101000., f64::INFINITY, 1.87, 0.84),
            ("to_U9", 0., f64::INFINITY, 1.92, 0.89),
        ] {
            let high = (2.4 - r * 1e-6) / (1. + r / p);
            let low = 0.4 + r * 1e-6;
            assert!(high > plus && low < minus);
            println!("{name}\t{high:.6}\t{plus}\t{low:.6}\t{minus}");
        }
    }
}

fn main() {
    match std::env::args().nth(1).as_deref() {
        Some("prepare") => fields::prepare(),
        Some("sweep") => sweep(),
        Some("full") => pulse(5),
        Some("short") => pulse(4),
        Some("decay") => decay(3.6),
        Some("three") => decay(3.),
        _ => panic!("expected prepare, sweep, full, short, decay or three"),
    }
}
