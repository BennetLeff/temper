// Disposable screening only. Voltages in V, time in us, resistance in ohms,
// capacitance in nF and injected current in uA. U76 supply fixed at 3 V.
use std::{fs, process::Command};
const LOW: f64 = 0.89;
const EARLY: f64 = 1.48;
const LATE: f64 = 1.92;
#[derive(Clone, Copy)]
struct Path {
    high: f64,
    low: f64,
    source: f64,
    pull: f64,
    cap: f64,
    leak: f64,
    shunt: f64,
    delay: f64,
}
impl Path {
    fn steady(self, v: f64, on: bool) -> (f64, f64) {
        let g = 1. / self.source + 1. / self.pull + if on { 1. / self.shunt } else { 1e-12 };
        (
            (v / self.source + self.leak * 1e-6) / g,
            self.cap * 1e-3 / g,
        )
    }
    fn duration(self, start: f64, high: bool, on: bool, time: f64) -> f64 {
        let (target, tau) = self.steady(if high { self.high } else { self.low }, on);
        target + (start - target) * (-time / tau).exp()
    }
    fn pulse(self, v: f64, width: f64, gap: f64) -> (f64, f64) {
        // Shunt turns off instantly before charge. Late turn-on after falling.
        let peak = self.duration(v, true, false, width);
        let low = self.duration(peak, false, false, gap.min(self.delay));
        (
            peak,
            self.duration(low, false, true, (gap - self.delay).max(0.)),
        )
    }
    fn pair(self, width: f64, gap: f64) -> [f64; 3] {
        let v0 = self.steady(self.low, true).0;
        let (p1, min) = self.pulse(v0, width, gap);
        let (p2, _) = self.pulse(min, width, gap);
        [p1, min, p2]
    }
    fn asymptotic(self, width: f64, gap: f64) -> f64 {
        // The pulse repetition map on the initial voltage is affine.
        let (a, b) = self.pulse(0., width, gap);
        let (c, d) = self.pulse(1., width, gap);
        a + (c - a) * b / (1. - (d - b))
    }
    fn simulate(self, id: &str, width: f64, gap: f64, step: f64) -> [f64; 3] {
        let a = 1.;
        let b = a + width;
        let c = b + gap;
        let d = c + width;
        let low = self.low;
        let high = self.high;
        let ctrl = if gap > self.delay {
            format!("{}u 0 {}u 3 {c}u 3", b + self.delay, b + self.delay + 0.001)
        } else {
            format!("{c}u 0")
        };
        let deck=format!("* {id} H clock source to ARM input. Finite 1 ns edges.
Vsrc in 0 PWL(0 {low} {a}u {low} {}u {high} {b}u {high} {}u {low} {c}u {low} {}u {high} {d}u {high} {}u {low})
Rsource in arm {}
Rpull arm 0 {}
Carm arm 0 {}n
Ileak 0 arm {}u
Vctrl gate 0 PWL(0 3 {a}u 3 {}u 0 {ctrl} {}u 0)
Sdis arm 0 gate 0 clamp
.model clamp SW(Ron={} Roff=1e12 Vt=1.5 Vh=0)
.options reltol=1e-6 abstol=1e-12
.tran {step}u {}u
.meas tran peak1 MAX v(arm) FROM={a}u TO={}u
.meas tran valley FIND v(arm) AT={c}u
.meas tran peak2 MAX v(arm) FROM={c}u TO={}u
.end
",a+0.001,b+0.001,c+0.001,d+0.001,self.source,self.pull,self.cap,self.leak,a+0.001,c+0.001,self.shunt,d+0.01,b+0.002,d+0.002);
        let file = format!("{id}.cir");
        fs::write(&file, deck).unwrap();
        let output = Command::new("ngspice")
            .args(["-n", "-b", &file])
            .output()
            .unwrap();
        let log = String::from_utf8(output.stdout).unwrap();
        fs::write(format!("{id}.log"), &log).unwrap();
        assert!(
            output.status.success(),
            "{id} {}",
            String::from_utf8_lossy(&output.stderr)
        );
        let measured = ["peak1", "valley", "peak2"].map(|m| {
            log.lines()
                .find(|l| l.starts_with(m))
                .unwrap()
                .split_whitespace()
                .nth(2)
                .unwrap()
                .parse::<f64>()
                .unwrap()
        });
        for (actual, want) in measured.iter().zip(self.pair(width, gap)) {
            assert!((actual - want).abs() < 0.003, "{id} {actual} {want}");
        }
        measured
    }
}
const ORIGINAL: Path = Path {
    high: 3.,
    low: 0.,
    source: 1000.,
    pull: 10000.,
    cap: 100.,
    leak: 0.,
    shunt: 1e12,
    delay: 0.05,
};
fn analog() {
    let clamp = Path {
        shunt: 12.,
        ..ORIGINAL
    };
    let trial = Path {
        source: 1500.,
        ..clamp
    };
    let fast = Path {
        high: 3.6,
        low: 0.2,
        source: 1485.,
        pull: 10100.,
        cap: 80.,
        leak: 10.,
        shunt: 15.,
        delay: 0.1,
    };
    let slow = Path {
        high: 2.7,
        low: 0.,
        source: 1565.,
        pull: 9900.,
        cap: 120.,
        leak: -10.,
        shunt: 10.,
        delay: 0.1,
    };
    println!("SPICE and analytic comparison. Volts. U76 at 3 V. Width and gap in us.");
    println!("case              width    gap   first  valley  second  repeated_limit");
    for (id, p, width, gap) in [
        ("original", ORIGINAL, 62., 5.),
        ("shunt_only", clamp, 62., 5.),
        (
            "shunt_fast",
            Path {
                source: 990.,
                ..fast
            },
            62.,
            5.,
        ),
        ("trial", trial, 62., 5.),
        ("fast", fast, 62., 5.),
        ("slow_long", slow, 350., 5.),
        (
            "open_shunt",
            Path {
                shunt: 1e12,
                ..trial
            },
            62.,
            5.,
        ),
        ("short_gap", fast, 62., 0.5),
        ("missed_gap", fast, 62., 0.05),
        ("small_cap", Path { cap: 60., ..fast }, 62., 5.),
        ("shunt_stuck", Path { pull: 12., ..trial }, 350., 5.),
    ] {
        let [first, low, second] = p.simulate(id, width, gap, 0.02);
        let finer = p.simulate(&format!("{id}_fine"), width, gap, 0.005);
        for (a, b) in finer.into_iter().zip([first, low, second]) {
            assert!((a - b).abs() < 0.001);
        }
        let limit = p.asymptotic(width, gap);
        println!("{id:<16} {width:6.2} {gap:6.2} {first:7.4} {low:7.4} {second:7.4} {limit:9.4}");
        match id {
            "original" | "short_gap" | "missed_gap" => assert!(first < EARLY && second > EARLY),
            "open_shunt" => assert!(first < EARLY && limit > EARLY),
            "small_cap" | "shunt_fast" => assert!(first > EARLY),
            "shunt_stuck" => assert!(limit < EARLY),
            "slow_long" => assert!(first > LATE),
            _ => assert!(limit < EARLY && low < LOW),
        }
    }
    for series in [1000., 1500.] {
        let mut cases = 0;
        let mut single = 0;
        let mut repeated = 0;
        let mut peak = 0f64;
        let mut valley = 0f64;
        let mut worst = 3.6f64;
        let mut restart = 0f64;
        for high in [2.7, 3., 3.3, 3.6] {
            for low in [0., 0.2] {
                for r in [0.99, 1.01] {
                    for drive in [0., 50.] {
                        for pull in [9900., 10100.] {
                            for cap in [80., 90., 100., 110., 120.] {
                                for leak in [-10., 10.] {
                                    for shunt in [10., 15.] {
                                        for delay in [0.02, 0.1] {
                                            let p = Path {
                                                high,
                                                low,
                                                source: r * series + drive,
                                                pull,
                                                cap,
                                                leak,
                                                shunt,
                                                delay,
                                            };
                                            let [first, _, _] = p.pair(62., 5.);
                                            let v = p.asymptotic(62., 5.);
                                            let (_, after) = p.pulse(3.6, 0., 5.);
                                            valley = valley.max(after);
                                            restart = restart.max(p.pulse(after, 62., 5.).0);
                                            peak = peak.max(v);
                                            worst = worst.min(p.pair(350., 5.)[0]);
                                            single += usize::from(first >= EARLY);
                                            repeated += usize::from(v >= EARLY);
                                            cases += 1;
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
        println!("R={series} ohm. {cases} cases. 62 us may cross {single} single, {repeated} repeated with 5 us lows. Maximum steady peak {peak:.4} V. Maximum after 5 us from 3.6 V {valley:.4} V. Next 62 us peak at most {restart:.4} V. Minimum after 350 us {worst:.4} V.");
        if series == 1500. {
            assert!(peak < EARLY && valley < LOW && worst > LATE);
        } else {
            assert!(single > 0);
        }
    }
}

// Hypothetical qualifier, not a guaranteed clock in H. Time units are ns.
// Eight stages clocked together, D0=1, and all clears asynchronous.
// A rising edge coincident with assertion counts here for earliest acceptance.
// A rising edge coincident with the fall cannot count (reset wins).
fn pulse_pair(period: u32, phase: u32, width: u32, gap: u32, async_clear: bool) -> Option<u32> {
    let mut sample = phase;
    let mut q = 0u8;
    for n in 0..2 {
        let start = n * (width + gap);
        if async_clear {
            q = 0;
        }
        while sample < start {
            q = 0;
            sample += period;
        }
        while sample < start + width {
            q = (q << 1) | 1;
            if q & 128 != 0 {
                return Some(sample);
            }
            sample += period;
        }
    }
    None
}
fn digital() {
    let (mut pairs, mut missed, mut fast, mut lo, mut hi) = (0, 0, 0, u32::MAX, 0);
    for period in (9500..=10500).step_by(25) {
        for phase in 0..period {
            let arm = pulse_pair(period, phase, 100_000, 5000, true).unwrap();
            assert!(arm >= 7 * period && arm < 8 * period);
            lo = lo.min(arm);
            hi = hi.max(arm);
            for gap in [50, 500, 5000, 20_000] {
                pairs += 1;
                assert!(pulse_pair(period, phase, 62_000, gap, true).is_none());
                missed += usize::from(pulse_pair(period, phase, 62_000, gap, false).is_some());
            }
        }
    }
    for phase in 0..8000 {
        fast += usize::from(pulse_pair(8000, phase, 62_000, 5000, true).is_some());
    }
    assert!(missed > 0 && fast > 0);
    println!("Eight stages, ideal 9500..10500 ns periods. First high on a 100 us control between {lo} and {hi} ns.");
    println!("Two 62 us pulses. {pairs} traces, zero with async clear asserted on every low. Sample-only reset admitted {missed}. At 8000 ns with async clear {fast}/8000 admitted.");
}
fn main() {
    analog();
    digital();
}
