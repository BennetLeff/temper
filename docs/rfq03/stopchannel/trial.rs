// Diagnostic token only. No callback, firmware binding or output drive.
use std::fs;
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Code {
    Released,
    Pressed,
    Open,
    Short,
    Invalid,
}
use Code::*;
fn decode(a: f64, b: f64) -> Code {
    if (0.60..=0.73).contains(&a) && (0.27..=0.40).contains(&b) {
        Released
    } else if (0.77..=0.90).contains(&a) && (0.10..=0.23).contains(&b) {
        Pressed
    } else if a >= 0.95 && b <= 0.05 {
        Open
    } else if (0.44..=0.56).contains(&a) && (0.44..=0.56).contains(&b) {
        Short
    } else {
        Invalid
    }
}
fn electrical() {
    let log = fs::read_to_string("spice.log").unwrap();
    for (key, expected, code) in [
        ("r", [2.2, 1.1], Released),
        ("p", [2.75, 0.55], Pressed),
        ("o", [3.3, 0.], Open),
        ("s", [1.65, 1.65], Short),
        ("x", [2.2, 1.1], Released),
    ] {
        let measured = ["a", "b"].map(|terminal| {
            let prefix = format!("v({terminal}{key}) = ");
            let mut hits = log.lines().filter_map(|x| x.strip_prefix(&prefix));
            let v = hits.next().unwrap().parse::<f64>().unwrap();
            assert!(hits.next().is_none());
            v
        });
        for i in 0..2 {
            assert!((measured[i] - expected[i]).abs() < 3e-6, "SPICE {key} {i}");
        }
        assert_eq!(decode(measured[0] / 3.3, measured[1] / 3.3), code);
        println!(
            "ngspice {key}: {:.6} V {:.6} V {code:?}",
            measured[0], measured[1]
        );
    }
    for mode in [Released, Pressed, Open, Short] {
        let (mut min_a, mut max_a, mut min_b, mut max_b) = (1_f64, 0_f64, 1_f64, 0_f64);
        for mask in 0..256 {
            let end = |n: u32, low: f64, high: f64| if mask & (1 << n) == 0 { low } else { high };
            let (up, down, eol, code) = (
                end(0, 990., 1010.),
                end(1, 990., 1010.),
                end(2, 990., 1010.),
                end(3, 2970., 3030.),
            );
            let (wire, nc) = (end(4, 0., 20.), end(5, 0., 10.));
            let line = match mode {
                Released => wire + eol + nc * code / (nc + code),
                Pressed => wire + eol + code,
                Open => f64::INFINITY,
                Short => wire,
                Invalid => unreachable!(),
            };
            let total = up + down + line;
            let a = 1. - up / total + end(6, -0.02, 0.02);
            let b = down / total + end(7, -0.02, 0.02);
            assert_eq!(decode(a, b), mode);
            min_a = min_a.min(a);
            max_a = max_a.max(a);
            min_b = min_b.min(b);
            max_b = max_b.max(b);
            for stuck in [0.0, 1.0] {
                assert_ne!(decode(stuck, b), Released);
                assert_ne!(decode(a, stuck), Released);
            }
        }
        println!("{mode:?}: A/Vref {min_a:.6}..{max_a:.6}, B/Vref {min_b:.6}..{max_b:.6}");
    }
}
#[derive(Clone, Copy, Debug, PartialEq)]
enum Phase {
    Rest(u8),
    Push(u8),
    Lift(u8),
    Ready(u16),
    Session,
}
use Phase::*;
#[derive(Clone, Copy, Debug)]
struct Interlock {
    phase: Phase,
}
#[derive(Clone, Copy, Debug)]
struct Sample {
    line: Code,
    gp1_low: bool,
    link: bool,
    healthy: bool,
    off: bool,
    reset: bool,
    manual: bool,
    profile: bool,
}
const IDLE: Sample = Sample {
    line: Released,
    gp1_low: false,
    link: true,
    healthy: true,
    off: true,
    reset: false,
    manual: false,
    profile: false,
};
const DOWN: Sample = Sample {
    line: Pressed,
    gp1_low: true,
    ..IDLE
};
const REQUEST: Sample = Sample {
    reset: true,
    manual: true,
    ..IDLE
};
const IN_USE: Sample = Sample { off: false, ..IDLE };
impl Interlock {
    fn new() -> Self {
        Self { phase: Rest(0) }
    }
    fn token(&self) -> bool {
        self.phase == Session
    }
    // Asynchronous veto event. No access to the polling channel.
    fn event(&mut self, line: Code, healthy: bool) {
        if !healthy
            || matches!(line, Open | Short | Invalid)
            || (line != Released && matches!(self.phase, Session | Ready(_)))
        {
            self.phase = Rest(0);
        }
    }
    fn tick(&mut self, s: Sample) {
        self.event(s.line, s.healthy);
        let released = s.line == Released && !s.gp1_low;
        let pressed = s.line == Pressed && s.gp1_low;
        if !s.link || !s.healthy || matches!(s.line, Open | Short | Invalid) || s.profile {
            self.phase = Rest(0);
            return;
        }
        self.phase = match self.phase {
            Session if !s.off && released && !s.reset && !s.manual => Session,
            Session => Rest(0),
            _ if !s.off => Rest(0),
            Ready(age) if s.manual && s.reset && released && age < 999 => Session,
            _ if s.reset || s.manual => Rest(0),
            Ready(age) if released && age < 998 => Ready(age + 1),
            Ready(_) => Rest(0),
            Rest(14) if released => Push(0),
            Rest(n) if released => Rest(n + 1),
            Rest(_) => Rest(0),
            Push(14) if pressed => Lift(0),
            Push(n) if pressed => Push(n + 1),
            Push(_) => Push(0),
            Lift(14) if released => Ready(0),
            Lift(n) if released => Lift(n + 1),
            Lift(_) => Lift(0),
        };
    }
    fn repeat(&mut self, s: Sample, n: usize) {
        for _ in 0..n {
            self.tick(s)
        }
    }
}
fn cycle() -> Interlock {
    let mut f = Interlock::new();
    f.repeat(IDLE, 15);
    f.repeat(DOWN, 15);
    f.repeat(IDLE, 15);
    assert_eq!(f.phase, Ready(0));
    f
}
fn live() -> Interlock {
    let mut f = cycle();
    f.tick(REQUEST);
    f.tick(IN_USE);
    assert!(f.token());
    f
}
fn challenges() {
    let record = include_str!("../stopproof/results.tsv");
    let (_, last) = record
        .rsplit_once("case\truns\trequests\twithdrawals\tstill_requested\n")
        .unwrap();
    for row in [
        "late_stuck\t10\t10\t0\t10",
        "both_stuck\t10\t10\t0\t10",
        "false_release\t1\t1\t0\t1",
    ] {
        assert_eq!(last.lines().filter(|&s| s == row).count(), 1);
    }
    let mut tests = 0;
    for n in 0..15 {
        // One channel changes early during the proof. Never credit a mismatch.
        for false_press in [
            Sample {
                line: Released,
                ..DOWN
            },
            Sample {
                gp1_low: false,
                ..DOWN
            },
        ] {
            let mut f = Interlock::new();
            f.repeat(IDLE, 15);
            f.repeat(DOWN, n);
            f.repeat(false_press, 15);
            f.repeat(IDLE, 15);
            f.tick(REQUEST);
            assert!(!f.token());
            tests += 1;
        }
        let mut f = Interlock::new();
        f.repeat(IDLE, 15);
        f.repeat(DOWN, 15);
        // GP1 falsely indicates release. Independent pole is still pressed.
        f.repeat(
            Sample {
                line: Pressed,
                ..IDLE
            },
            15,
        );
        f.repeat(IDLE, n);
        f.tick(REQUEST);
        assert!(!f.token());
        tests += 1;
    }
    for bad in [
        Sample {
            line: Pressed,
            ..REQUEST
        },
        Sample {
            gp1_low: true,
            ..REQUEST
        },
        Sample {
            link: false,
            ..REQUEST
        },
        Sample {
            healthy: false,
            ..REQUEST
        },
        Sample {
            off: false,
            ..REQUEST
        },
        Sample {
            profile: true,
            ..REQUEST
        },
        Sample {
            reset: false,
            ..REQUEST
        },
        Sample {
            manual: false,
            ..REQUEST
        },
    ] {
        let mut f = cycle();
        f.tick(bad);
        assert!(!f.token());
        f.tick(REQUEST);
        assert!(!f.token());
        tests += 1;
    }
    for wait in [1, 999, 1000, 1100] {
        let mut f = cycle();
        f.repeat(IDLE, wait - 1);
        f.tick(REQUEST);
        assert_eq!(f.token(), wait < 1000);
        tests += 1;
    }
    for held in [
        REQUEST,
        DOWN,
        Sample {
            profile: true,
            ..IDLE
        },
        Sample {
            reset: true,
            ..IDLE
        },
    ] {
        let mut f = Interlock::new();
        f.repeat(held, 1200);
        f.repeat(IDLE, 15);
        f.tick(REQUEST);
        assert!(!f.token());
        tests += 1;
    }
    let mut bounce = Interlock::new();
    bounce.repeat(IDLE, 15);
    for _ in 0..50 {
        bounce.repeat(DOWN, 14);
        bounce.tick(IDLE);
    }
    bounce.repeat(IDLE, 15);
    bounce.tick(REQUEST);
    assert!(!bounce.token());
    tests += 1;
    println!("{tests} challenge controls including false release, expiry, profile, bounce and held inputs.");
    // Ten asynchronous onset bins within a 10-tick observation period.
    // No polling or SPI traffic needed to observe the independent veto.
    for line in [Pressed, Open, Short, Invalid] {
        for onset in 0..10 {
            let mut f = live();
            for tick in 0..10 {
                if tick == onset {
                    f.event(line, true);
                }
                assert_eq!(f.token(), tick < onset);
            }
            f.event(Released, true);
            assert!(!f.token());
            f.repeat(IN_USE, 20);
            assert!(!f.token());
            f.repeat(IDLE, 15);
            f.tick(REQUEST);
            assert!(!f.token());
            f.repeat(IDLE, 15);
            f.repeat(DOWN, 15);
            f.repeat(IDLE, 15);
            f.tick(REQUEST);
            assert!(f.token());
        }
        println!("{line:?} with frozen GP1/SPI: 10/10 vetoes. Release alone restores 0/10.");
    }
    let mut f = live();
    f.event(Released, false);
    f.event(Released, true);
    assert!(!f.token());
    for bad in [
        Sample {
            link: false,
            ..IN_USE
        },
        Sample {
            gp1_low: true,
            ..IN_USE
        },
    ] {
        let mut f = live();
        f.tick(bad);
        assert!(!f.token());
    }
    // Hidden dual fault. A welded second pole or an equivalent shunt and
    // stuck-released GP1 leave the same samples as normal use.
    let mut f = live();
    f.repeat(IN_USE, 40);
    assert!(f.token());
    println!("Loss of health, reported bus outage or GP1 alone vetoes. Both paths reporting release still miss demand.");
}
fn exhaustive() {
    // Enumerate every reachable state including all grant ages. Every
    // input is independent, even simultaneous resets and a changing loop.
    let mut phases = vec![];
    for i in 0..15 {
        phases.extend([Rest(i), Push(i), Lift(i)]);
    }
    for i in 0..999 {
        phases.push(Ready(i));
    }
    phases.push(Session);
    let mut total = 0;
    let mut admissions = 0;
    for phase in &phases {
        for line in [Released, Pressed, Open, Short, Invalid] {
            for mask in 0..128 {
                let bit = |n: u32| mask & (1 << n) != 0;
                let sample = Sample {
                    line,
                    gp1_low: bit(0),
                    link: bit(1),
                    healthy: bit(2),
                    off: bit(3),
                    reset: bit(4),
                    manual: bit(5),
                    profile: bit(6),
                };
                let mut f = Interlock { phase: *phase };
                f.tick(sample);
                let allowed = (*phase == Session && mask == 6
                    || matches!(phase, Ready(_)) && mask == 62)
                    && line == Released;
                assert_eq!(f.token(), allowed, "{phase:?} {sample:?}");
                if f.token() && *phase != Session {
                    admissions += 1;
                }
                total += 1;
            }
        }
    }
    assert_eq!(admissions, 999);
    println!("{} phase/age states, {total} one-step transitions, {admissions} positive fresh reset controls.",phases.len());
}
fn main() {
    electrical();
    pulses();
    challenges();
    exhaustive();
}

// For matched terminal capacitances, Va+Vb=Vref. The odd mode sees
// 1 kOhm in parallel with half the line resistance (2 kOhm when pressed).
fn pulses() {
    let log = fs::read_to_string("pulse.log").unwrap();
    for (key, width_us, nf, miss) in [
        ("short_5", 4., 5., false),
        ("short_10", 4., 10., true),
        ("long_5", 12., 5., false),
        ("long_10", 12., 10., false),
    ] {
        let tau_us = nf * 2.0_f64 / 3.0;
        let a = 5. / 6. - (-width_us / tau_us).exp() / 6.;
        let b = 1. - a;
        for (side, peak) in [("a", a), ("b", b)] {
            let tag = format!("{key}{side}");
            let mut lines = log
                .lines()
                .filter(|l| l.split_whitespace().next() == Some(tag.as_str()));
            let v = lines
                .next()
                .unwrap()
                .split_whitespace()
                .nth(2)
                .unwrap()
                .parse::<f64>()
                .unwrap();
            assert!(
                lines.next().is_none() && (v - peak * 3.3).abs() < 5e-6,
                "pulse {tag} mismatch"
            );
        }
        assert_ne!(decode(a, b), Released);
        let worst = decode(a - 0.02, b + 0.02);
        // Monotonic departure toward the extrema, no nearer to a trip earlier.
        assert_eq!(worst == Released, miss);
        println!("{width_us} us / {nf} nF, peak {a:.6} / {b:.6} of rail. Worst opposing offsets: {worst:?}.");
    }
}
