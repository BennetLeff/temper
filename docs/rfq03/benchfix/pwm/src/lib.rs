//! Waveforms and commands of the Bench 1 PWM source. No hardware here, so it is tested on the host.
#![cfg_attr(not(test), no_std)]
use core::fmt::Write;

/// PIO clock, one count = 8 ns.
pub const CLOCK: u32 = 125_000_000;
/// Output bits, on GP2 to GP5.
pub const HA: u32 = 1;
pub const LA: u32 = 2;
pub const HB: u32 = 4;
pub const LB: u32 = 8;
/// PIO program. Each FIFO word is two segments of 4 pin bits and a 12-bit count; a segment lasts count + 3 clocks.
/// With no more words the state machine waits holding the last pin bits, which are zero in every powered pattern.
pub const PROGRAM: [u16; 6] = [
    0x6004, // 0 out pins, 4
    0x604C, // 1 out y, 12
    0x0082, // 2 jmp y--, 2
    0x6004, // 3 out pins, 4
    0x604C, // 4 out y, 12
    0x0085, // 5 jmp y--, 5   (wraps to 0)
];

pub const F_MAX: u32 = 100_000;
/// Lowest frequency until a resonance has been measured and entered (stage 3: never below 60 kHz with no pan).
pub const F_FLOOR: u32 = 60_000;
const F0_MIN: u32 = 15_000;
const F0_MAX: u32 = 80_000;
pub const DEAD_MIN: u32 = 500;
pub const DEAD_MAX: u32 = 2_000;

fn segment(pins: u32, clocks: u32) -> u32 {
    debug_assert!((3..=4098).contains(&clocks));
    pins | (clocks - 3) << 4
}
fn word(p1: u32, c1: u32, p2: u32, c2: u32) -> u32 {
    segment(p1, c1) | segment(p2, c2) << 16
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Drive {
    /// Full bridge: HA with LB, then LA with HB, dead time between.
    Bridge,
    /// Stage 2 dead-time test: one leg as exact complements with no dead time. The board must add its own.
    Complement(u32),
    /// Stage 2 gate test: one line high.
    Static(u32),
}

/// What the hardware layer must do after a command.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Action {
    None,
    Stop,
    /// Send this two-word cycle this many times.
    Start([u32; 2], u32),
    /// Replace the cycle while it runs.
    Update([u32; 2]),
}

pub struct Source {
    pub f: u32,
    pub dead: u32,
    pub f0: Option<u32>,
    pub stage2: bool,
    pub running: Option<Drive>,
    pub burst: bool,
}

impl Default for Source {
    fn default() -> Self {
        Self { f: F_FLOOR, dead: 600, f0: None, stage2: false, running: None, burst: false }
    }
}

/// Words sent for "run until stopped"; it ends by itself, low, after about ten hours.
pub const FOREVER: u32 = u32::MAX / 2;

impl Source {
    /// 1.15 times the measured resonance, rounded up.
    pub fn floor(&self) -> u32 {
        self.f0.map_or(F_FLOOR, |f0| (f0 * 115).div_ceil(100))
    }
    /// Clocks per half cycle. Rounded down, so the real frequency is never below the one asked for.
    pub fn half(&self) -> u32 {
        CLOCK / (2 * self.f)
    }
    pub fn dead_clocks(&self) -> u32 {
        (self.dead * (CLOCK / 1_000_000)).div_ceil(1000)
    }
    pub fn cycle(&self, d: Drive) -> [u32; 2] {
        let h = self.half();
        match d {
            Drive::Bridge => {
                let dead = self.dead_clocks();
                [word(HA | LB, h - dead, 0, dead), word(LA | HB, h - dead, 0, dead)]
            }
            Drive::Complement(hi) => {
                let w = word(hi, h, hi << 1, h);
                [w, w]
            }
            Drive::Static(p) => {
                let w = word(p, h, p, h);
                [w, w]
            }
        }
    }
    /// The burst has been sent.
    pub fn finished(&mut self) {
        self.running = None;
        self.burst = false;
    }

    fn begin(&mut self, d: Drive, n: Option<u32>) -> Action {
        self.running = Some(d);
        self.burst = n.is_some();
        Action::Start(self.cycle(d), n.unwrap_or(FOREVER))
    }

    pub fn command(&mut self, line: &str, out: &mut impl Write) -> Action {
        let mut it = line.split_ascii_whitespace();
        let (cmd, arg) = (it.next().unwrap_or(""), it.next());
        let num = arg.and_then(|a| a.parse::<u32>().ok());
        let extra = it.next().is_some();
        let mut say = |s: &str| {
            let _ = out.write_str(s);
        };
        // Anything that is not clearly understood stops the outputs.
        macro_rules! refuse {
            ($s:expr) => {{
                say($s);
                say("\r\n");
                return Action::None;
            }};
        }
        let idle = self.running.is_none();
        let action = match (cmd, arg, extra) {
            ("status", None, _) => Action::None,
            ("run", None, _) if idle => self.begin(Drive::Bridge, None),
            ("burst", Some(_), false) if idle => match num {
                Some(n @ 1..=100_000) => self.begin(Drive::Bridge, Some(n)),
                _ => refuse!("refused: burst 1 to 100000 cycles"),
            },
            ("run" | "burst", ..) if !idle => refuse!("refused: stop first"),
            ("f", Some(_), false) => match num {
                Some(f) if (self.floor()..=F_MAX).contains(&f) && !matches!(self.running, Some(Drive::Static(_))) && !self.burst => {
                    self.f = f;
                    match self.running {
                        Some(d) => Action::Update(self.cycle(d)),
                        None => Action::None,
                    }
                }
                _ => refuse!("refused: frequency outside floor to 100000 Hz, or a burst or static test is on"),
            },
            ("f0", Some("none"), false) if idle => {
                self.f0 = None;
                self.f = self.f.max(F_FLOOR);
                Action::None
            }
            ("f0", Some(_), false) if idle => match num {
                Some(f0 @ F0_MIN..=F0_MAX) => {
                    self.f0 = Some(f0);
                    self.f = self.f.max(self.floor());
                    Action::None
                }
                _ => refuse!("refused: f0 15000 to 80000 Hz, or none"),
            },
            ("dead", Some(_), false) if idle => match num {
                Some(d @ DEAD_MIN..=DEAD_MAX) => {
                    self.dead = d;
                    Action::None
                }
                _ => refuse!("refused: dead 500 to 2000 ns"),
            },
            ("stage2", Some("on"), false) if idle => {
                self.stage2 = true;
                Action::None
            }
            ("stage2", Some("off"), false) if idle => {
                self.stage2 = false;
                Action::None
            }
            ("f0" | "dead" | "stage2", Some(_), false) if !idle => refuse!("refused: stop first"),
            ("static" | "nodead", Some(_), false) if !self.stage2 => refuse!("refused: stage 2 only, enter: stage2 on"),
            ("static", Some(p @ ("HA" | "LA" | "HB" | "LB")), false) if idle => {
                let pin = match p {
                    "HA" => HA,
                    "LA" => LA,
                    "HB" => HB,
                    _ => LB,
                };
                self.begin(Drive::Static(pin), None)
            }
            ("nodead", Some(p @ ("A" | "B")), false) if idle => self.begin(Drive::Complement(if p == "A" { HA } else { HB }), None),
            ("static" | "nodead", ..) if !idle => refuse!("refused: stop first"),
            ("help", ..) => {
                say("stop | run | burst N | f HZ | f0 HZ|none | dead NS | status | stage2 on|off | static HA|LA|HB|LB | nodead A|B\r\nAny other line stops.\r\n");
                return Action::None;
            }
            _ => {
                self.finished();
                Action::Stop
            }
        };
        self.report(out);
        action
    }

    pub fn report(&self, out: &mut impl Write) {
        let real = CLOCK / (2 * self.half());
        let _ = write!(out, "{} f={} real={} dead={} floor={} f0=", if self.running.is_some() { "ON" } else { "OFF" }, self.f, real, self.dead_clocks() * 8, self.floor());
        let _ = match self.f0 {
            Some(f) => write!(out, "{f}"),
            None => write!(out, "none"),
        };
        let _ = write!(out, " stage2={} mode={:?}\r\n", self.stage2 as u8, self.running);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Runs the real PIO program on the words and returns the pin state at every clock.
    fn pio(words: &[u32], clocks: usize) -> Vec<u32> {
        let (mut pc, mut osr, mut left, mut y, mut pins, mut next) = (0usize, 0u32, 0u32, 0u32, 0u32, 0usize);
        let mut trace = vec![];
        for _ in 0..clocks {
            let op = PROGRAM[pc] as u32;
            let mut go = true;
            match op >> 13 {
                3 => {
                    if left == 0 {
                        if next < words.len() {
                            osr = words[next];
                            next += 1;
                            left = 32;
                        } else {
                            go = false; // autopull stall: pins hold
                        }
                    }
                    if go {
                        let n = op & 31;
                        let v = osr & ((1 << n) - 1);
                        osr >>= n;
                        left -= n;
                        if (op >> 5) & 7 == 0 { pins = v } else { y = v }
                    }
                    if go { pc = (pc + 1) % PROGRAM.len() }
                }
                0 => {
                    assert_eq!((op >> 5) & 7, 4);
                    let jump = y != 0;
                    y = y.wrapping_sub(1);
                    pc = if jump { (op & 31) as usize } else { (pc + 1) % PROGRAM.len() };
                }
                _ => panic!("opcode"),
            }
            trace.push(pins);
        }
        trace
    }
    fn runs(t: &[u32]) -> Vec<(u32, usize)> {
        let mut r: Vec<(u32, usize)> = vec![];
        for &p in t {
            match r.last_mut() {
                Some(l) if l.0 == p => l.1 += 1,
                _ => r.push((p, 1)),
            }
        }
        r
    }
    fn go(s: &mut Source, line: &str) -> (Action, String) {
        let mut o = String::new();
        let a = s.command(line, &mut o);
        (a, o)
    }

    #[test]
    fn every_bridge_setting_is_safe() {
        let mut n = 0;
        for f in (17_250..=F_MAX).step_by(83) {
            for dead in [500, 501, 507, 600, 999, 2000] {
                let s = Source { f, dead, ..Default::default() };
                let c = s.cycle(Drive::Bridge);
                let t = pio(&[c[0], c[1], c[0], c[1]], 4 * s.half() as usize + 500);
                let r = runs(&t);
                assert!(r.iter().all(|x| [0, HA | LB, LA | HB].contains(&x.0)), "{f} {dead}");
                let on: Vec<_> = r.iter().filter(|x| x.0 != 0).collect();
                assert_eq!(on.len(), 4);
                assert!(on.iter().all(|x| x.1 == on[0].1), "halves must match");
                assert_eq!([on[0].0, on[1].0], [HA | LB, LA | HB]);
                let gaps: Vec<_> = r.iter().filter(|x| x.0 == 0).map(|x| x.1).collect();
                assert!(gaps.iter().all(|g| *g * 8 >= dead as usize));
                assert_eq!(on[0].1 + gaps[0], s.half() as usize);
                assert!(CLOCK / (2 * s.half()) >= f);
                assert_eq!(*t.last().unwrap(), 0, "ends low");
                n += 1;
            }
        }
        assert!(n > 5000);
    }
    #[test]
    fn stage2_waveforms() {
        let s = Source::default();
        let c = s.cycle(Drive::Complement(HB));
        let r = runs(&pio(&[c[0], c[1]], 4 * s.half() as usize));
        assert_eq!(r, [(HB, s.half() as usize), (LB, s.half() as usize), (HB, s.half() as usize), (LB, s.half() as usize)]);
        for p in [HA, LA, HB, LB] {
            let c = s.cycle(Drive::Static(p));
            assert!(pio(&[c[0], c[1]], 5000).iter().all(|x| *x == p));
        }
    }
    #[test]
    fn commands() {
        let mut s = Source::default();
        assert_eq!(go(&mut s, "f 59999").0, Action::None);
        assert_eq!(s.f, 60_000);
        assert!(matches!(go(&mut s, "burst 20").0, Action::Start(_, 20)));
        assert!(go(&mut s, "run").1.contains("refused"));
        assert!(go(&mut s, "f 61000").1.contains("refused"));
        s.finished();
        go(&mut s, "f0 35000");
        assert_eq!(s.floor(), 40_250);
        assert!(matches!(go(&mut s, "run").0, Action::Start(_, FOREVER)));
        assert!(go(&mut s, "f 40249").1.contains("refused"));
        assert!(matches!(go(&mut s, "f 40250").0, Action::Update(_)));
        for l in ["f0 none", "dead 700", "stage2 on", "static HA", "nodead A"] {
            assert!(go(&mut s, l).1.contains("refused"), "{l}");
            assert!(s.running.is_some());
        }
        assert_eq!(go(&mut s, "").0, Action::Stop);
        assert!(s.running.is_none());
        go(&mut s, "f0 none");
        assert_eq!(s.f, 60_000, "forgetting f0 raises the frequency again");
        for l in ["static HA", "nodead A"] {
            assert!(go(&mut s, l).1.contains("refused"));
        }
        go(&mut s, "stage2 on");
        assert!(matches!(go(&mut s, "static LB").0, Action::Start(..)));
        for l in ["stop", "xyz", "run now", "burst", "STOP", "f 70000 1", "static", "\u{0}"] {
            s.running = Some(Drive::Bridge);
            assert_eq!(go(&mut s, l).0, if matches!(l, "run now" | "burst" | "static") { Action::None } else { Action::Stop }, "{l:?}");
        }
    }
    #[test]
    fn random_commands_never_break_the_limits() {
        let w = ["run", "stop", "f", "f0", "burst", "dead", "stage2", "static", "nodead", "on", "off", "none", "HA", "LB", "A", "B", "0", "1", "20", "15000", "35000", "60000", "80000", "92000", "100000", "499", "500", "2000", "4294967295", "99999999999", "-1"];
        let mut z = 0x1234_5678_9ABC_DEF1u64;
        let mut rnd = |n: usize| {
            z ^= z << 13;
            z ^= z >> 7;
            z ^= z << 17;
            (z % n as u64) as usize
        };
        let mut s = Source::default();
        let mut starts = 0;
        for _ in 0..300_000 {
            let l = format!("{} {}", w[rnd(9)], if rnd(3) == 0 { "" } else { w[rnd(w.len())] });
            let a = go(&mut s, &l).0;
            assert!(s.f >= s.floor() && s.f <= F_MAX, "{l}");
            assert!((DEAD_MIN..=DEAD_MAX).contains(&s.dead));
            if let Action::Start(c, _) | Action::Update(c) = a {
                starts += 1;
                if s.running == Some(Drive::Bridge) {
                    assert!(c.iter().all(|w| (w >> 16) & 15 == 0 && ((w >> 20) + 3) * 8 >= 500));
                    assert_eq!([c[0] & 15, c[1] & 15], [HA | LB, LA | HB]);
                }
            }
            if rnd(5) == 0 && s.burst { s.finished() }
        }
        assert!(starts > 1000);
    }
}
