// Event requirements for review only. Inputs are observations, never inferred from coil commands.
use std::{fs, process::Command};

const A: f64 = 1. + 4. * 470. / 15.8;
const B: f64 = 177.;
#[derive(Clone, Copy)]
struct Sample {
    first: f64,
    second: f64,
    flag: bool,
    diag: bool,
    hot: bool,
    low: bool,
    observer: bool,
    simultaneous: bool,
    fresh: bool,
    dis: bool,
    quiet: bool,
    // No NC loop conducting once both contactors are requested.
    nc: u8,
}
fn sample(v: f64) -> Sample {
    Sample {
        first: v / A,
        second: v / B,
        flag: v >= 26.55,
        diag: true,
        hot: true,
        low: true,
        observer: true,
        simultaneous: true,
        fresh: true,
        dis: true,
        quiet: true,
        nc: 0,
    }
}
impl Sample {
    fn valid(self) -> bool {
        self.diag
            && self.hot
            && self.low
            && self.observer
            && self.simultaneous
            && self.fresh
            && self.dis
            && self.quiet
            && (0.0..=2.).contains(&self.first)
            && (0.0..=2.).contains(&self.second)
    }
    fn dark(self, want: u8) -> bool {
        self.valid() && self.nc == want && !self.flag && self.first * A < 5. && self.second * B < 5.
    }
    fn crest(self) -> bool {
        let (a, b) = (self.first * A, self.second * B);
        self.valid()
            && self.nc == 0
            && self.flag
            && (120.0..=200.).contains(&a)
            && (120.0..=200.).contains(&b)
            && (a - b).abs() <= 10.
    }
}
// One observation per independently identified phase. Replayed samples,
// missed deadlines and a bad crest invalidate the whole attempt.
#[derive(Clone, Copy)]
struct Trial {
    reset_proof: bool,
    line_valid: bool,
    field: bool,
    off: Sample,
    first_only: Sample,
    crests: [Sample; 2],
    consecutive: bool,
    timeout: bool,
}
impl Trial {
    fn eligible(self) -> bool {
        self.reset_proof
            && self.line_valid
            && self.field
            && !self.timeout
            && self.consecutive
            && self.off.dark(3)
            && self.first_only.dark(2)
            && self.crests.into_iter().all(Sample::crest)
    }
}
fn main() {
    let good = Trial {
        reset_proof: true,
        line_valid: true,
        field: true,
        off: Sample {
            nc: 3,
            ..sample(0.)
        },
        first_only: Sample {
            nc: 2,
            ..sample(0.)
        },
        crests: [sample(170.); 2],
        consecutive: true,
        timeout: false,
    };
    assert!(good.eligible());
    // Start challenge: a U71 divider failure at an energized crest, U4 healthy.
    // One small series resistance approximates a short, one large value an open.
    let mut hidden = 0;
    for fault in 0..6 {
        let mut r = [220e3, 220e3, 220e3, 220e3, 10e3, 10e3];
        r[fault] = if fault < 4 { 1e12 } else { 1e-3 };
        let lo = r[4] * r[5] / (r[4] + r[5]);
        let v = 170. * lo / (lo + r[..4].iter().sum::<f64>());
        assert!(v < 0.15);
        for event in 0..2 {
            let mut test = good;
            test.crests[event].second = v;
            for flag in [false, true] {
                test.crests[event].flag = flag;
                assert!(!test.eligible());
                hidden += 1;
            }
        }
    }
    println!("U4 and U71 scales {A:.5} and {B:.0} V/V. At 170 V, nominal differentials {:.4} and {:.4} V.",170./A,170./B);
    println!(
        "Six pre-existing U71 divider faults blocked all {hidden} crest/flag trials with valid U4."
    );
    for i in 0..2 {
        let c = good.crests[i];
        for bad in [
            Sample { first: 0., ..c },
            Sample {
                second: f64::NAN,
                ..c
            },
            Sample { flag: false, ..c },
            Sample { diag: false, ..c },
            Sample { hot: false, ..c },
            Sample { low: false, ..c },
            Sample {
                observer: false,
                ..c
            },
            Sample { fresh: false, ..c },
            Sample {
                simultaneous: false,
                ..c
            },
            Sample { quiet: false, ..c },
            Sample { dis: false, ..c },
            Sample {
                first: 150. / A,
                ..c
            },
            Sample {
                first: c.second,
                ..c
            },
            sample(0.),
        ] {
            let mut test = good;
            test.crests[i] = bad;
            assert!(!test.eligible());
        }
    }
    for bad in [
        Trial {
            field: false,
            ..good
        },
        Trial {
            line_valid: false,
            ..good
        },
        Trial {
            consecutive: false,
            ..good
        },
        Trial {
            reset_proof: false,
            ..good
        },
        Trial {
            timeout: true,
            ..good
        },
        Trial {
            off: Sample {
                flag: true,
                ..good.off
            },
            ..good
        },
        Trial {
            first_only: Sample {
                nc: 2,
                ..sample(170.)
            },
            ..good
        },
    ] {
        assert!(!bad.eligible());
    }
    println!("28 bad crest trials and seven failed prerequisites denied. Shared fabricated observations can still pass.");
    let mut accepted = 0;
    for start in 0..4 {
        for first in 0..4 {
            for last in 0..4 {
                let mut t = good;
                t.off.nc = start;
                t.first_only.nc = first;
                for s in &mut t.crests {
                    s.nc = last;
                }
                accepted += usize::from(t.eligible());
            }
        }
    }
    assert_eq!(accepted, 1);
    println!("One of 64 NC sequences eligible (both, K2 only, neither). No inference of NO closure from NC alone.");
    // Test real poles separately from their telemetry. True = conducting.
    let feeds = |weld: u8, drive: u8| (weld | drive) == 3;
    for weld in 0..4 {
        assert_eq!(feeds(weld, 0), weld == 3);
        assert_eq!(good.off.dark(3 & !weld), weld == 0);
    }
    assert!(good.off.dark(3) && feeds(2, 1));
    println!("One intact series break interrupts a single weld in the ideal path. Both welded leave it live.");
    println!("Hidden K2 weld with false open proof energizes BR1 on the first K1 closure, before the post-close check.");
    // Board-level ideal async clear and positive edge. Include held FIRE after a trip.
    let step = |q: bool, old: bool, fire: bool, hold: bool, power: bool, local: bool| {
        hold && power && local && (q || (!old && fire))
    };
    for bits in 0..64 {
        let b = |n: u8| bits & (1 << n) != 0;
        let q = step(b(0), b(1), b(2), b(3), b(4), b(5));
        if bits & 56 != 56 {
            assert!(!q)
        } else if b(1) || !b(2) {
            assert_eq!(q, b(0))
        } else {
            assert!(q)
        }
    }
    assert!(!step(false, true, true, true, true, true));
    // Field voltage is absent from the real clear gates.
    assert!(step(true, true, true, true, true, true));
    println!("64 ideal latch states checked. Lost field voltage alone does not clear either latch. Restoration may reclose.");
    // Compare the specific low-power and standard Schneider timings.
    assert!(50. < 65.45 && 50. < 63. * 0.85);
    println!("50 ms precedes both catalog close intervals. A timer cannot prove contact position.");
    let supply = 15. * 1.025;
    let worst = supply / (249. * 0.9);
    println!("Two 15 V, 249 ohm coils: {:.1} mA nominal, {:.1} mA at +2.5% and -10% R, {:.2} W in that corner at reference temperature.",30000./249.,worst*2000.,2.*worst*supply);
    let i_min = (22.8 - 1.6) / 3333.;
    let i_max = 25.2 / 3267.;
    assert!(i_min > 0.005);
    println!("24 V mirror branch sensitivity {:.2} to {:.2} mA, resistor up to {:.3} W. Two BL coils 4.8 W and two BD coils 10.8 W nominal.",1000.*i_min,1000.*i_max,25.2*i_max);
    // Hysteresis screen. Ideal output swing, zero internal hysteresis.
    let trip = |out: f64| {
        B * (3.3 / 22. + 0.01 * (1.44 * 22. / 23. + 3.3 / 23. - out)) / (1. + 0.005 * 22. / 23.)
    };
    println!(
        "R184 1 Mohm feedback gives ideal rising {:.2} V and falling {:.2} V.",
        trip(0.),
        trip(3.3)
    );
    let mut log = String::new();
    for deck in ["leakage.cir", "threshold.cir"] {
        let output = Command::new("ngspice")
            .args(["-n", "-b", deck])
            .output()
            .unwrap();
        log.push_str(&String::from_utf8(output.stdout).unwrap());
        assert!(
            output.status.success() && !log.contains("failed!"),
            "{}",
            String::from_utf8_lossy(&output.stderr)
        );
    }
    let get = |k: &str| {
        log.lines()
            .find(|l| l.split_whitespace().next() == Some(k))
            .unwrap()
            .split_whitespace()
            .nth(2)
            .unwrap()
            .parse::<f64>()
            .unwrap()
    };
    assert!((get("up") - trip(0.)).abs() < 0.0001 && (get("down") - trip(3.3)).abs() < 0.0001);
    let valley =
        ((trip(0.) / 170.).asin() + (trip(3.3) / 170.).asin()) / (120. * std::f64::consts::PI);
    println!("ngspice agrees within 0.1 mV. Ideal 60 Hz rectified valley spans {:.3} ms below the switching levels.",valley*1e3);
    let (a, b, c) = (get("two"), get("one"), get("none"));
    assert!((a - 12.174).abs() < 0.01 && (b - 22.008).abs() < 0.01 && c < 1e-4);
    println!("Imposed 1 Mohm/contact sensing paths at 40 s: {:.2} V both open, {:.2} V one welded, <0.1 mV without sensing.",a,b);
    fs::write("simulation.log", log).unwrap();
}
