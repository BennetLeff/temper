// Independent of the U538 replay, retain its closed form for the two capacitor nodes.
#[allow(dead_code)]
mod tied {
    include!("../edgewire/simulate.rs");

    pub fn loaded(
        cap: f64,
        line: f64,
        extra: f64,
        rail: f64,
        nup: f64,
        ndn: f64,
        m: i32,
        time: f64,
    ) -> [f64; 2] {
        let r = |bit| if m & (1i32 << bit) == 0 { 0.99 } else { 1.01 };
        let up = 3240. * nup * r(1);
        let sink = 6040. * r(0) / ndn;
        let d = 1e6 * r(4);
        let ip = if m & 32 == 0 { -50e-9 } else { 50e-9 };
        let il = if m & 64 == 0 { -33e-6 } else { 33e-6 };
        // Translate both node potentials by Ipin * R123. The pin current
        // then vanishes and both line returns see the translated potential.
        let shift = ip * d;
        let a = Circuit {
            v: rail + up * il - shift * (1. + up / sink),
            up,
            sink,
            b: 1e4 * r(2),
            d,
            c: (cap * (if m & 8 == 0 { 0.95 } else { 1.05 }) + 2. + extra) * 1e-12,
            h: line * 1e-12,
            bridge: f64::INFINITY,
        };
        let q = a.step(
            State {
                wire: rail - shift,
                pin: rail - shift,
            },
            time,
            true,
            0.,
            0.,
        );
        [q.wire + shift, q.pin + shift]
    }
}

fn grid() {
    println!("C97_pF\twire_pF\textra_pin_pF\tcases\tslowest_GPIO_low_us\twithin_50us");
    for cap in [1000., 470., 430., 390., 330.] {
        for line in [200., 1000., 4000., 10000., 20000., 30000.] {
            if cap != 390. && line != 20000. {
                continue;
            }
            for extra in [0., 15.] {
                let mut worst = 0_f64;
                let mut n = 0;
                for rail in [3.0_f64, 3.135, 3.3, 3.465, 3.6] {
                    let limit = (0.25 * rail).min(0.8);
                    for up in [4., 5.] {
                        for down in [5., 6.] {
                            for m in 0..128 {
                                let mut lo = 0.;
                                let mut hi = 1e-3;
                                for _ in 0..46 {
                                    let t = (lo + hi) * 0.5;
                                    if tied::loaded(cap, line, extra, rail, up, down, m, t)[1]
                                        <= limit
                                    {
                                        hi = t
                                    } else {
                                        lo = t
                                    }
                                }
                                assert!(hi < 1e-3);
                                n += 1;
                                worst = worst.max(hi * 1e6);
                            }
                        }
                    }
                }
                let pass = worst <= 50.;
                println!("{cap}\t{line}\t{extra}\t{n}\t{worst:.6}\t{pass}");
                assert_eq!(pass, cap <= 430. && line <= 20000.);
            }
        }
    }
}

// Ideal low-impedance source forces the J16.1 node. This isolates the R124/C97 effect.
fn pulse(cap: f64, t: f64) -> f64 {
    let tau = (1e4 / 1.01) * (cap + 2.) * 1e-12;
    let high = 3.3 / 1.01;
    high * (1. - (-t.min(2e-6) / tau).exp()) * (-(t - 2e-6).max(0.) / tau).exp()
}

fn transient() {
    println!("C97_pF\ttau_us\tinto_band_us\tto_HIGH_us\t2us_peak_V\t2us_below_VIL");
    for cap in [1000., 470., 430., 390., 330.] {
        let tau = (1e4 / 1.01) * (cap + 2.) * 1e-6;
        let low = -tau * (1. - 0.25_f64 * 1.01).ln();
        let high = -tau * (1. - 0.75_f64 * 1.01).ln();
        let peak = pulse(cap, 2e-6);
        println!(
            "{cap}\t{tau:.6}\t{low:.6}\t{high:.6}\t{peak:.6}\t{}",
            peak <= 0.825
        );
        assert_eq!(peak <= 0.825, cap == 1000.);
    }
    let mut n = 0;
    let mut worst = 0_f64;
    let mut prior = 0.;
    for line in std::fs::read_to_string("filter.dat")
        .unwrap()
        .lines()
        .skip(1)
    {
        let row: Vec<f64> = line
            .split_whitespace()
            .map(|x| x.parse().unwrap())
            .collect();
        assert!(row.len() == 5 && row.iter().all(|x| x.is_finite()));
        let t = row[0];
        assert!(t > prior && t - prior <= 2.001e-9);
        prior = t;
        // -1% surviving pull-up, +1% shunts/R124/R123, high C97, positive currents.
        let [wire, pin] = tied::loaded(390., 20000., 15., 3.6, 4., 5., 125, t);
        let expected = [wire, pin, pulse(1000., t), pulse(390., t)];
        for (x, y) in expected.iter().zip(&row[1..]) {
            worst = worst.max((x - y).abs());
        }
        n += 1;
    }
    assert!(
        n >= 50000 && prior > 99.99e-6 && worst < 1e-4,
        "{n} points, residual {worst} V"
    );
    eprintln!("{n} samples per node, peak residual {:.3} uV", worst * 1e6);
}

fn contention() {
    let original = 3.6 * (6. / 6040. + 1. / 1960. + 1. / 10000. + 2. / 100000.) / 0.99 + 33e-6;
    let ordinary = original + 3.6 / (0.99 * 1010000.) + 50e-9;
    let forced = original + 3.6 / 9900.;
    println!("including_R124_input_mA\tGPIO_forced_LOW_mA");
    println!("{:.6}\t{:.6}", ordinary * 1e3, forced * 1e3);
    assert!(ordinary < 0.006 && forced > 0.006);
    println!("R124_ohm\tforced_pin_mA\ttied_with_R135_V\twithin_0.8V");
    for r in [10000., 4700., 3300.] {
        // New stress only, GPIO drives HIGH while U37 is high-Z. Pin no longer observes the line.
        let forced = 3.6 / (r * 0.99);
        let p = 4. * 3240. * 0.99;
        let tied =
            (3.6 / p + forced + 33e-6) / (1. / p + 1. / (r * 0.99) + 5. / (6040. * 1.01)) + 0.101;
        println!("{r}\t{:.6}\t{tied:.6}\t{}", forced * 1e3, tied <= 0.8);
        assert_eq!(tied <= 0.8, r == 10000.);
    }
}
fn main() {
    contention();
    grid();
    transient();
}
