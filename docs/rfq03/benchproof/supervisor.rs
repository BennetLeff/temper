// External sequencer reference model. No platform, pin drivers or real-time clock.
// Units are 100 us simulation ticks. These bounds are fault-injection stimuli.
use Phase::*;
const SETTLE: u32 = 10;
const PICKUP: u32 = 1000;
const RELEASE: u32 = 500;
const CREST_WAIT: u32 = 110;
const PERMIT_WAIT: u32 = 500;
const DIS_WAIT: u32 = 20;
const DRAIN: u32 = 600_000;
const DARK: u16 = 5000;
pub const PROOFS: [&str; 14] = [
    "logic supply",
    "field UV latch",
    "observer supply",
    "U71 diagnostic",
    "local veto",
    "START_OK",
    "line & phase",
    "external watchdog",
    "independent stop chain",
    "feed isolation",
    "waveform monitor",
    "reader health",
    "contact diagnostics",
    "independent current monitor",
];
pub const ALL: u16 = (1 << PROOFS.len()) - 1;

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum Phase {
    #[default]
    Boot,
    Reset,
    Ready,
    HoldA,
    FireA,
    WaitA,
    HoldB,
    FireB,
    WaitB,
    Crests,
    Window,
    WaitDis,
    Run,
    Release,
    Discharge,
    Stopped,
    Fault,
}
#[derive(Clone, Copy, Default, Debug, PartialEq, Eq)]
pub struct Out {
    // Bit indices 0..4 map to J11.1/.3/.4/.5/.6. No connection to J4.9.
    pub wires: u8,
    pub pwm_grant: bool,
}
pub const WINDOW: u8 = 1;
pub const HA: u8 = 2;
pub const FA: u8 = 4;
pub const HB: u8 = 8;
pub const FB: u8 = 16;

#[derive(Clone, Copy, Debug, Default)]
pub struct Frame {
    pub now: u32,
    pub acquired: u32,
    pub proofs: u16,
    pub reset: bool,
    pub start: u8,     // dual hold-to-run channels
    pub inhibit: bool, // retained or asynchronous trip
    pub readback: u8,
    // Settled Q values at the end of the previous frame, before any new edge.
    // bit 0 = U75.5, bit 1 = U76.5, bit 2 = U54.5. Independent acquisition required.
    pub latches: u8,
    pub mirrors: u8,   // J11.9/.10 high means the NC loop is not conducting
    pub ct: bool,      // J11.8
    pub present: bool, // J11.11
    pub dis: u8,
    pub permit: bool,
    pub permit_edge_clean: bool, // independent capture of quiet inputs and DIS high immediately before the edge
    pub raw: u8,
    pub final_pwm: u8,
    pub report: bool, // separate J4.1, advisory only
    pub tank_safe: bool,
    pub quiet_current: bool,
    pub bus_mv: [u32; 2], // simultaneous independent reconstructed U4 and U71 readings
    pub crest: Option<u32>, // external full-wave crest counter
}
impl Frame {
    fn dark(self) -> bool {
        !self.present && self.bus_mv.iter().all(|&v| v < u32::from(DARK))
    }
    fn crest_ok(self) -> bool {
        self.present
            && self.bus_mv.iter().all(|v| (120000..=200000).contains(v))
            && self.bus_mv[0].abs_diff(self.bus_mv[1]) <= 10000
    }
    fn quiet(self) -> bool {
        self.dis == 3
            && !self.ct
            && self.quiet_current
            && self.raw == 0
            && self.final_pwm == 0
            && !self.permit
            && !self.report
    }
    fn safe(self) -> bool {
        self.quiet() && self.mirrors == 0 && self.dark() && self.tank_safe
    }
}
#[derive(Clone, Copy, Debug, Default)]
pub struct Supervisor {
    pub phase: Phase,
    pub reason: &'static str,
    last: Option<u32>,
    since: u32,
    stable: u32,
    crest: Option<(u32, u32)>,
    saw_dis_low: u8,
    opened: u8,
    reset_high: bool,
}
impl Supervisor {
    pub fn demand(&self) -> Out {
        let wires = match self.phase {
            HoldA | WaitA => HA,
            FireA => HA | FA,
            HoldB | WaitB | Crests => HA | HB,
            FireB => HA | HB | FB,
            Window | WaitDis | Run => HA | HB | WINDOW,
            _ => 0,
        };
        Out {
            wires,
            pwm_grant: self.phase == Run,
        }
    }
    fn set(&mut self, p: Phase) {
        self.phase = p;
        self.since = self.last.unwrap();
        self.stable = 0;
    }
    pub fn trip(&mut self, why: &'static str) -> Out {
        if self.phase != Fault {
            self.reason = why;
        }
        self.phase = Fault;
        self.demand()
    }
    pub fn tick(&mut self, f: Frame) -> Out {
        macro_rules! need {
            ($ok:expr,$why:expr) => {
                if !($ok) {
                    return self.trip($why);
                }
            };
        }
        if self.phase == Fault {
            return self.demand();
        }
        need!(
            f.acquired == f.now && self.last.is_none_or(|v| v.checked_add(1) == Some(f.now)),
            "stale or missing frame"
        );
        if self.last.is_none() {
            self.since = f.now;
        }
        self.last = Some(f.now);
        let age = f.now - self.since;
        need!(!f.inhibit && f.proofs == ALL, "independent veto");
        need!(f.readback == self.demand().wires, "command mismatch");
        let expected = match self.phase {
            FireA | WaitA | HoldB => 1,
            FireB | WaitB | Crests | Window => 3,
            WaitDis | Run => 7,
            _ => 0,
        };
        need!(f.latches == expected, "latched command mismatch");
        need!(
            f.start <= 3 && f.mirrors <= 3 && f.dis <= 3 && f.raw <= 15 && f.final_pwm <= 15,
            "invalid observation"
        );
        need!(f.bus_mv.iter().all(|&v| v <= 210000), "bus overrange");
        if !matches!(self.phase, Boot | Reset) {
            need!(!f.reset, "unexpected reset");
        }
        if matches!(
            self.phase,
            HoldA | FireA | WaitA | HoldB | FireB | WaitB | Crests | Window | WaitDis | Run
        ) && f.start != 3
        {
            // Drop all demands on this observation. Do not wait for feedback.
            if self.phase == Run
                && f.start == 0
                && f.mirrors == 3
                && f.raw == f.final_pwm
                && f.raw & 3 != 3
                && f.raw & 12 != 12
                && !(f.ct && f.dis == 3)
            {
                self.opened = 0;
                self.set(Release);
                return self.demand();
            }
            return self.trip("release or pole disagreement");
        }
        if matches!(
            self.phase,
            HoldA | FireA | WaitA | HoldB | FireB | WaitB | Crests
        ) {
            need!(f.quiet() && f.tank_safe, "drive before window")
        }
        if matches!(self.phase, Crests | Window | WaitDis | Run) {
            need!(f.mirrors == 3, "lost mirror");
            if let Some((_, at)) = self.crest {
                need!(f.now - at <= CREST_WAIT, "crest lost");
            }
            if let Some(id) = f.crest {
                if let Some((prev, at)) = self.crest {
                    need!(
                        prev.checked_add(1) == Some(id) && (75..=105).contains(&(f.now - at)),
                        "crest sequence"
                    );
                }
                need!(f.crest_ok(), "crest conflict");
                let second = self.crest.is_some();
                self.crest = Some((id, f.now));
                if self.phase == Crests && second {
                    self.set(Window);
                    return self.demand();
                }
            }
        }
        match self.phase {
            Boot => {
                // A retained or held request cannot arm after a restart.
                if f.safe() && !f.reset && f.start == 0 {
                    self.stable += 1;
                } else {
                    self.stable = 0;
                }
                if self.stable > SETTLE {
                    self.set(Reset);
                }
            }
            Reset => {
                need!(f.safe() && f.start == 0, "reset interlock");
                if self.reset_high && !f.reset {
                    self.set(Ready);
                }
                self.reset_high = f.reset;
            }
            Ready => {
                need!(f.safe(), "off proof lost");
                match f.start {
                    0 => (),
                    3 => self.set(HoldA),
                    _ => return self.trip("press skew"),
                }
            }
            HoldA | FireA | HoldB | FireB => {
                let a = matches!(self.phase, HoldA | FireA);
                need!(
                    f.dark() && f.mirrors == if a { 0 } else { 1 },
                    "premature closure"
                );
                match self.phase {
                    HoldA if age >= SETTLE => self.set(FireA),
                    HoldB if age >= SETTLE => self.set(FireB),
                    FireA => self.set(WaitA),
                    FireB => self.set(WaitB),
                    _ => (),
                }
            }
            WaitA | WaitB => {
                let a = self.phase == WaitA;
                let target = if a { 1 } else { 3 };
                need!(age <= PICKUP, "pickup timeout");
                need!(
                    f.mirrors == target || (self.stable == 0 && f.mirrors == if a { 0 } else { 1 }),
                    "unexpected mirror"
                );
                if a || f.mirrors != 3 {
                    need!(f.dark(), "early bus");
                }
                if f.mirrors == target {
                    // A too-early NC break may be a cable fault. Timing is a test assumption.
                    need!(age >= 500, "early mirror");
                    self.stable += 1;
                    if self.stable > SETTLE {
                        self.set(if a { HoldB } else { Crests });
                    }
                }
            }
            Crests => need!(age <= 2 * CREST_WAIT, "two crests missing"),
            Window => {
                need!(
                    age <= PERMIT_WAIT
                        && !f.ct
                        && f.quiet_current
                        && f.tank_safe
                        && f.raw == 0
                        && f.final_pwm == 0,
                    "unsafe arm"
                );
                if f.permit {
                    need!(
                        age >= SETTLE && f.permit_edge_clean,
                        "early or unobserved permit"
                    );
                    need!(!f.report || f.dis == 0, "grant before disable release");
                    self.saw_dis_low = 3 ^ f.dis;
                    self.set(WaitDis);
                } else {
                    need!(f.dis == 3 && !f.report, "unexpected release");
                }
            }
            WaitDis => {
                need!(
                    age <= DIS_WAIT
                        && f.permit
                        && f.raw == 0
                        && f.final_pwm == 0
                        && !f.ct
                        && f.quiet_current
                        && f.tank_safe,
                    "release skew"
                );
                need!(f.dis & self.saw_dis_low == 0, "DIS reasserted");
                self.saw_dis_low = 3 ^ f.dis;
                need!(!f.report || f.dis == 0, "false grant");
                if f.dis == 0 && f.report {
                    self.set(Run);
                }
            }
            Run => {
                need!(
                    f.permit
                        && f.report
                        && f.dis == 0
                        && f.raw == f.final_pwm
                        && f.raw & 3 != 3
                        && f.raw & 12 != 12,
                    "drive mismatch"
                );
            }
            Release => {
                need!(age <= RELEASE, "contact release timeout");
                need!(f.start == 0 && f.quiet(), "failed stop");
                need!(f.mirrors & self.opened == 0, "contact reclosed");
                self.opened = 3 ^ f.mirrors;
                if f.mirrors == 0 {
                    self.set(Discharge);
                }
            }
            Discharge => {
                need!(
                    age <= DRAIN && f.mirrors == 0 && f.start == 0 && f.quiet(),
                    "discharge timeout or retry"
                );
                if f.safe() {
                    self.stable += 1;
                } else {
                    self.stable = 0;
                }
                if self.stable > SETTLE {
                    self.set(Stopped);
                }
            }
            Stopped => need!(f.safe() && f.start == 0, "restart blocked"),
            Fault => unreachable!(),
        }
        self.demand()
    }
}
