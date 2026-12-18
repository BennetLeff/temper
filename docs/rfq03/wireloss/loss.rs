// This is a separate loss-of-drive scenario. Reuse the two-node solution.
#[allow(dead_code)]
mod model {
    include!("../edgewire/simulate.rs");
    pub fn fall(
        rail: f64,
        sh: f64,
        pup: f64,
        load: f64,
        pin: f64,
        line: f64,
        leak: f64,
        t: f64,
    ) -> f64 {
        // Replace the parallel leakage current by its Thevenin equivalent.
        let a = Circuit {
            v: rail + leak * pup,
            up: pup,
            sink: sh,
            b: load,
            d: 1_010_000.,
            c: pin,
            h: line,
            bridge: 1e12,
        };
        a.step(
            State {
                wire: rail,
                pin: rail,
            },
            t,
            true,
            0.,
            0.,
        )
        .wire
    }
}
fn main() {
    let file = std::fs::read_to_string("trace.dat").unwrap();
    let mut errors = 0_f64;
    let mut n = 0;
    let mut crossed = [[0_f64; 2]; 6];
    let mut last = [3.6; 6];
    for row in file.lines().skip(1) {
        let v: Vec<f64> = row.split_whitespace().map(|x| x.parse().unwrap()).collect();
        assert!(v.len() == 7 && v.iter().all(|x| x.is_finite()));
        for (i, sh) in [4747., 2222.].iter().enumerate() {
            let want = model::fall(3.6, *sh, 14850., 10100., 1052e-12, 4e-9, 25e-6, v[0]);
            errors = errors.max((want - v[i + 1]).abs());
        }
        for i in 0..6 {
            for (j, threshold) in [2., 0.8].iter().enumerate() {
                if v[i + 1] <= *threshold && crossed[i][j] == 0. {
                    crossed[i][j] = v[0] * 1e6;
                }
            }
            last[i] = v[i + 1];
        }
        n += 1;
    }
    assert!(n >= 50000 && errors < 1e-5, "{n} samples, {errors} V");
    assert_eq!(crossed[0][1], 0.);
    assert!(last[0] > 0.8 && last[1] < 0.8 && last[2] < last[1]);
    assert!((last[5] - last[2] - 0.101).abs() < 0.0001);
    println!("node\t2V_us\t0.8V_us\tV_at_100us\tband_ns_per_V");
    for (i, name) in ["4700", "2200", "loaded", "U22", "U23", "U46"]
        .iter()
        .enumerate()
    {
        let [h, l] = crossed[i];
        let b = if l == 0. {
            String::from("miss")
        } else {
            assert!(l > h && h > 0.);
            let slew = (l - h) * 1000. / 1.2;
            assert!(slew > 10.);
            format!("{slew:.2}")
        };
        println!("{name}\t{h:.4}\t{l:.4}\t{:.6}\t{b}", last[i]);
    }
    eprintln!(
        "{n} trace rows, largest disagreement {:.4} uV",
        errors * 1e6
    );
    sweep();
    schmitt();
}
fn sweep() {
    println!("pF\tcases\tslowest_0.8V_us\twithin_50us");
    for line in [200., 1000., 4000., 10000., 20000.] {
        let mut worst = 0_f64;
        let mut n = 0;
        for v in [3., 3.135, 3.3, 3.465, 3.6] {
            for up in [1., 2.] {
                for dn in [1., 2.] {
                    for k in 0..32 {
                        let sign = |bit| if (k & (1i32 << bit)) == 0 { -1. } else { 1. };
                        let r = |bit| 1. + 0.01 * sign(bit);
                        let mut l = 0.;
                        let mut h = 1e-3;
                        for _ in 0..48 {
                            let t = (h + l) * 0.5;
                            let y = model::fall(
                                v,
                                2200. * r(0) / dn,
                                15000. * r(1) * up,
                                10000. * r(2),
                                (1002. + 50. * sign(3)) * 1e-12,
                                line * 1e-12,
                                25e-6 * sign(4),
                                t,
                            );
                            if y <= 0.8 {
                                h = t
                            } else {
                                l = t
                            }
                        }
                        assert!(h < 1e-3);
                        worst = worst.max(h * 1e6);
                        n += 1;
                    }
                }
            }
        }
        if line <= 4000. {
            assert!(worst < 50.)
        }
        if line == 20000. {
            assert!(worst > 50.)
        }
        println!("{line}\t{n}\t{worst:.6}\t{}", worst <= 50.);
    }
    let tied = (3.6 / 14850. + 25e-6) / (1. / 14850. + 1. / 2222.);
    let load = 3.6_f64 * (2. / 2178. + 1. / 9900. + 2. / 99000. + 1. / 2178.) + 25e-6;
    assert!(tied + 0.101 < 0.8 && load < 0.006);
    println!(
        "DC without R103 or either gate load {tied:.6} V, with R135 allowance {:.6} V",
        tied + 0.101
    );
    println!(
        "Driven resistive load plus leakage and sink {:.6} mA",
        load * 1e3
    );
}

// Use only rows at 3.0 V. Hysteresis thresholds at other supplies
// cannot be inferred from this point.
fn schmitt() {
    let contents = std::fs::read_to_string("three.dat").unwrap();
    let mut first = [None; 4];
    for line in contents.lines().skip(1) {
        let v: Vec<f64> = line
            .split_whitespace()
            .map(|x| x.parse().unwrap())
            .collect();
        assert_eq!(v.len(), 7);
        for (i, (node, threshold)) in [(4, 0.84), (5, 0.84), (6, 0.84), (3, 0.89)]
            .iter()
            .enumerate()
        {
            assert!(v[*node].is_finite());
            if first[i].is_none() && v[*node] < *threshold {
                first[i] = Some(v[0] * 1e6);
            } else if first[i].is_some() {
                assert!(v[*node] < *threshold);
            }
        }
    }
    println!("3V_case\tVT_plus_max\tVT_minus_min\tmin_HIGH\tmax_LOW\tbelow_VT_minus_us");
    for (i, (name, series, pull, rise, fall)) in [
        ("U22", 101., 99000., 1.87, 0.84),
        ("U23", 101., 99000., 1.87, 0.84),
        ("U46", 101000., f64::INFINITY, 1.87, 0.84),
        ("to_U9", 0., f64::INFINITY, 1.92, 0.89),
    ]
    .iter()
    .enumerate()
    {
        // Budget an adverse 1 uA per NAND and 5 uA for the buffer.
        let high = (2.4 - series * 1e-6) / (1. + series / pull);
        let low = 0.4 + series * 1e-6;
        let delay = first[i].unwrap();
        assert!(high > *rise && low < *fall && delay < 50. && delay > 1.);
        println!("{name}\t{rise}\t{fall}\t{high:.6}\t{low:.6}\t{delay:.4}");
    }
}
