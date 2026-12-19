// Compiled as a test module of j4g/guard.rs. Drive the guard from the
// actual H netlist, then feed its observed report back into both channels.
// Expiry and RC crossings are explicitly ordered events, never time estimates.
use super::*;
use std::{collections::BTreeMap, fs, sync::OnceLock};

#[derive(Clone, Copy, Debug, PartialEq)]
enum Op {
    And,
    And3,
    Nor,
    Or,
    Or3,
    Nand,
    Buf,
    Dff,
    Mono,
    Other,
}
const NETS: usize = if cfg!(j4i) { 430 } else { 357 };
struct Board {
    guard: schematic_logic::Circuit,
    pins: [[usize; 9]; 190],
    ops: [Op; 190],
    ids: BTreeMap<String, usize>,
}
#[cfg(j4i)]
include!("../j4i/events.rs");
fn board() -> &'static Board {
    static B: OnceLock<Board> = OnceLock::new();
    B.get_or_init(|| {
        let mut b = Board {
            guard: schematic_logic::Circuit::load(),
            pins: [[usize::MAX; 9]; 190],
            ops: [Op::Other; 190],
            ids: BTreeMap::new(),
        };
        for line in fs::read_to_string("xml-pins.tsv").unwrap().lines() {
            let (key, name) = line.split_once('\t').unwrap();
            let i = b.ids.len();
            let net = *b.ids.entry(name.into()).or_insert(i);
            if let Some(part) = key.strip_prefix('U') {
                let (u, p) = part.split_once('.').unwrap();
                let u = u.parse::<usize>().unwrap();
                if (100..=189).contains(&u) || (cfg!(j4i) && matches!(u, 13 | 25 | 51)) {
                    b.pins[u][p.parse::<usize>().unwrap()] = net
                }
            }
        }
        for line in fs::read_to_string("xml-parts.tsv").unwrap().lines() {
            let mut row = line.split('\t');
            let Some(index) = row.next().unwrap().strip_prefix('U') else {
                continue;
            };
            let u = index.parse::<usize>().unwrap();
            if (!(102..=189).contains(&u) && !(cfg!(j4i) && matches!(u, 13 | 25 | 51)))
                || [109, 110, 140, 164].contains(&u)
            {
                continue;
            }
            b.ops[u] = match row.next().unwrap() {
                "SN74LVC1G17DBVR" => Op::Buf,
                "SN74LVC1G08DBVR" => Op::And,
                "SN74LVC1G11DBVR" => Op::And3,
                "SN74LVC1G27DBVR" => Op::Nor,
                "SN74LVC1G332DBVR" => Op::Or3,
                "SN74LVC1G32DBVR" => Op::Or,
                "SN74LVC1G132DBVR" => Op::Nand,
                "SN74LVC1G74DCTR" => Op::Dff,
                "SN74LVC1G123DCTR" => Op::Mono,
                other => panic!("unexpected MPN on U{u}: {other}"),
            };
        }
        b
    })
}
#[derive(Clone, Copy, Debug, Default, PartialEq)]
struct Memory {
    q: u64,
    clock: u64,
}
impl Memory {
    fn get(&self, u: usize) -> bool {
        self.q & (1 << (u - 100)) != 0
    }
    fn expire(&mut self, u: usize) {
        assert!(matches!(u, 123 | 128 | 153 | 158));
        self.q &= !(1 << (u - 100));
    }
    fn evaluate(&mut self, w: &mut [Option<bool>; NETS], u: usize, forced: Option<(usize, bool)>) {
        let b = board();
        let pin = b.pins[u];
        let read = |p: usize| w[pin[p]].unwrap_or_else(|| panic!("undriven input U{u}.{p}"));
        let op = b.ops[u];
        let (p, out) = match op {
            Op::Buf => (4, read(2)),
            Op::And => (4, read(1) & read(2)),
            Op::Nand => (4, !(read(1) & read(2))),
            Op::Or => (4, read(1) | read(2)),
            Op::And3 => (4, read(1) & read(3) & read(6)),
            Op::Or3 => (4, read(1) | read(3) | read(6)),
            Op::Nor => (4, !(read(1) | read(3) | read(6))),
            Op::Dff | Op::Mono => {
                let mask = 1u64 << (u - 100);
                let (clear_n, trigger, data) = if op == Op::Dff {
                    assert!(read(7));
                    (read(6), read(1), read(2))
                } else {
                    // A falling, B rising or CLR rising into A=0 B=1.
                    (read(3), !read(1) & read(2) & read(3), true)
                };
                let rising = trigger && self.clock & mask == 0;
                let q = clear_n && if rising { data } else { self.get(u) };
                self.q = (self.q & !mask) | ((q as u64) << (u - 100));
                self.clock = (self.clock & !mask) | ((trigger as u64) << (u - 100));
                (5, q)
            }
            Op::Other => panic!("not a logic part U{u}"),
        };
        let out = if let Some((site, level)) = forced {
            if u == site {
                level
            } else {
                out
            }
        } else {
            out
        };
        w[pin[p]] = Some(out);
        if op == Op::Dff {
            w[pin[3]] = Some(!out);
        }
    }
}

const HEALTH: [&str; 15] = [
    "h_target",
    "h_a_por",
    "h_b_por",
    "j4_ready",
    "j4_clrn",
    "j4_clean",
    "bias_ls_bad",
    "bias_ha_bad",
    "bias_hb_bad",
    "bus_fault_iso",
    "ct_oc_pos",
    "ct_oc_neg",
    "bias_bad_raw",
    "bias_bad",
    "bus_fault",
];

#[derive(Clone, Copy, Debug)]
struct Trial {
    mem: Memory,
    last: Seen,
    #[cfg(j4i)]
    extra: Extra,
    key: u8,
    arm: bool,
    drive: bool,
    input: Input,
    loss: Option<usize>,
    forced: Option<(usize, bool)>,
    ok: [bool; 2],
}
impl Trial {
    fn new() -> Self {
        let mut s = Self {
            mem: Memory::default(),
            last: outputs(State::default(), IDLE, &[]),
            #[cfg(j4i)]
            extra: Extra::default(),
            key: 0,
            arm: false,
            drive: false,
            input: IDLE,
            loss: None,
            forced: None,
            ok: [false; 2],
        };
        s.settle();
        s
    }
    fn settle(&mut self) -> Seen {
        let b = board();
        for _ in 0..10 {
            let before = (self.mem, self.last, self.drive, self.ok);
            let mut w = [None; NETS];
            let mut i = self.input;
            if self.loss == Some(4) {
                i.clear_n = false;
            }
            if self.loss == Some(5) {
                i.clean = false;
            }
            if self.loss == Some(13) {
                i.bias_bad = true;
            }
            for (k, &name) in HEALTH.iter().enumerate() {
                w[b.ids[name]] = Some((k < 6) ^ (self.loss == Some(k)));
            }
            #[cfg(j4i)]
            self.receivers(&mut w, &mut i);
            for (net, v) in [
                ("selv_gnd", false),
                ("h_vcc", true),
                ("h_key_a", self.key & 1 != 0),
                ("h_key_b", self.key & 2 == 0),
                ("j4_cmd", i.permit),
                ("j4_cmd2", i.permit),
                ("g_arm", self.arm),
                ("j4_drive", self.last.report),
                ("g_pass", self.last.s.b && i.permit),
                (
                    "g_ready",
                    i.clean && self.last.dis == 3 && !i.grant && !i.permit && i.pwm == 0,
                ),
            ] {
                w[b.ids[net]] = Some(v);
            }
            // H schedules the C223 crossing. I advances on oscillator edges.
            #[cfg(j4i)]
            for (k, name) in ["j4_alive", "j4_ok", "i_alive"].iter().enumerate() {
                w[b.ids[*name]] = Some((self.extra.down & (1 << k)) == 0);
            }
            for u in (102..=107)
                .chain([165, 166])
                .chain(111..=133)
                .chain(141..=163)
                .chain([108].into_iter().filter(|_| !cfg!(j4i)))
            {
                #[cfg(j4i)]
                if u == 143 {
                    for gate in [170, 171, 174] {
                        self.mem.evaluate(&mut w, gate, self.forced);
                    }
                }
                self.mem.evaluate(&mut w, u, self.forced);
            }
            #[cfg(not(j4i))]
            {
                self.drive = w[b.ids["h_clock_src"]].unwrap();
            }
            self.ok = ["g_ok_a_in", "g_ok_b_in"].map(|n| w[b.ids[n]].unwrap());
            i.ok_a = self.ok[0];
            i.ok_b = self.ok[1];
            i.strobe = self.arm;
            #[cfg(not(j4i))]
            {
                self.last = b.guard.simulate(self.last.s, i, &[]);
            }
            #[cfg(j4i)]
            if self.settle_i(&mut w, i) {
                continue;
            }
            if before == (self.mem, self.last, self.drive, self.ok) {
                return self.last;
            }
        }
        panic!("feedback did not settle {self:?}");
    }
    fn keys(&mut self, k: u8) -> Seen {
        self.key = k;
        self.settle()
    }
    fn cross(&mut self) -> Seen {
        #[cfg(not(j4i))]
        {
            self.arm = self.drive;
        }
        #[cfg(j4i)]
        for _ in 0..4 {
            self.tick();
        }
        self.settle()
    }
    fn expire(&mut self, u: usize) -> Seen {
        self.mem.expire(u);
        self.settle()
    }
    fn command(&mut self, i: Input) -> Seen {
        self.input = i;
        self.settle()
    }
    fn quiet(&mut self) {
        self.expire(123);
        self.expire(153);
    }
    fn idle() -> Self {
        let mut s = Self::new();
        s.quiet();
        s
    }
    fn armed() -> Self {
        let mut s = Self::idle();
        s.keys(3);
        assert!(s.drive);
        let r = s.cross();
        assert!(r.s.a && r.s.b);
        s
    }
    fn run() -> Self {
        let mut s = Self::armed();
        s.command(Input {
            permit: true,
            ..IDLE
        });
        let r = s.command(LIVE);
        assert!(r.report && r.admitted == 9);
        assert!(s.mem.get(131) && s.mem.get(161));
        s
    }
    fn replay(&mut self) {
        // Include a deliberately injected late low-high strobe at U76
        // even though the old external ARM port no longer exists.
        self.command(IDLE);
        for level in [false, true, false] {
            self.arm = level;
            blocked(self.settle());
        }
        blocked(self.command(Input {
            permit: true,
            ..IDLE
        }));
        blocked(self.command(HELD));
    }
}
fn blocked(r: Seen) {
    assert_eq!((r.admitted, r.report), (0, false));
}
#[test]
fn consume_normal_and_aborted_requests() {
    for mut s in [Trial::run(), Trial::armed()] {
        s.command(Input {
            permit: true,
            ..IDLE
        });
        blocked(s.command(IDLE));
        s.replay();
    }
    let mut s = Trial::run();
    s.expire(128);
    s.expire(158);
    assert!(s.last.report);
    blocked(s.command(IDLE));
    s.replay();
}
#[test]
fn both_open_and_quiet_then_new_press_required() {
    for key in [0, 1, 2] {
        let mut s = Trial::run();
        blocked(s.keys(key));
        s.command(IDLE);
        s.cross();
        s.keys(3);
        s.cross();
        s.replay();
        s.keys(0);
        s.command(IDLE);
        s.cross();
        s.quiet();
        s.keys(1);
        s.keys(3);
        s.cross();
        assert_eq!(s.command(LIVE).admitted, 9);
    }
}
#[test]
fn timeout_stale_clock_and_late_second_pole() {
    for k in [1, 2, 3] {
        for timer in [128, 158] {
            let mut s = Trial::idle();
            s.keys(k);
            s.expire(timer);
            s.keys(3);
            s.cross();
            s.replay();
        }
    }
    let mut s = Trial::armed();
    s.expire(128);
    s.expire(158);
    s.replay();
    let mut s = Trial::idle();
    s.arm = true;
    s.keys(3);
    s.replay();
}
#[test]
fn loss_then_recovery_cannot_reuse_held_press() {
    for k in 0..HEALTH.len() {
        for mut s in [Trial::run(), Trial::armed(), Trial::idle()] {
            s.loss = Some(k);
            blocked(s.settle());
            s.keys(3);
            s.loss = None;
            blocked(s.settle());
            s.cross();
            s.replay();
        }
    }
}
#[test]
fn held_at_boot_or_active_pwm_denied() {
    let mut s = Trial::new();
    s.keys(3);
    s.quiet();
    s.cross();
    s.replay();
    for word in 1..=15 {
        let mut s = Trial::idle();
        s.command(Input { pwm: word, ..IDLE });
        s.keys(3);
        s.cross();
        s.replay();
    }
}
#[test]
fn one_stuck_channel_does_not_allow_reuse() {
    for id in [
        119, 120, 121, 127, 128, 131, 133, 149, 150, 151, 157, 158, 161, 163,
    ] {
        let mut s = Trial::run();
        s.forced = Some((id, !matches!(id,119..=121|149..=151)));
        s.command(IDLE);
        s.replay();
    }
}
#[test]
fn loss_of_grant_before_window_expiry_is_latched() {
    let mut s = Trial::run();
    blocked(s.command(Input {
        grant: false,
        ..LIVE
    }));
    blocked(s.command(LIVE));
    s.replay();
}

// Reachability of the H handshake. The upstream controller is abstracted
// by idle, requested, and granted. A forced upstream grant with no command
// is a separate stress test. Each transition is settled before the next.
#[test]
fn explore_authorization_history() {
    use std::collections::{HashSet, VecDeque};
    fn signature(t: &Trial, fresh: bool) -> (u64, u64, u32) {
        let mut bits = t.key as u32;
        for bit in [
            t.arm,
            t.drive,
            t.ok[0],
            t.ok[1],
            t.last.s.a,
            t.last.s.b,
            t.last.s.ca,
            t.last.s.cb,
            t.input.permit,
            t.input.grant,
            t.last.report,
            t.loss.is_some(),
            fresh,
        ] {
            bits = (bits << 1) | u32::from(bit);
        }
        #[cfg(j4i)]
        for n in t.extra.samples {
            bits = (bits << 3) | u32::from(n);
        }
        // In this alphabet DIS and PWM are functions of grant, A and B.
        (t.mem.q, t.mem.clock, bits)
    }
    let start = Trial::new();
    let mut seen = HashSet::from([signature(&start, false)]);
    let mut pending = VecDeque::from([(start, false)]);
    let mut edges = 0;
    let mut accepted = 0;
    let mut restarts = 0;
    while let Some((s, valid)) = pending.pop_front() {
        for event in 0..14 {
            let mut t = s;
            let mut fresh = valid;
            let r = match event {
                0..=3 => {
                    if s.key == 0 && event != 0 {
                        fresh = s.loss.is_none()
                            && !s.arm
                            && !s.input.permit
                            && !s.mem.get(123)
                            && !s.mem.get(153);
                    }
                    if event == 0 || (s.key == 3 && event != 3) {
                        fresh = false;
                    }
                    t.keys(event)
                }
                4 => {
                    if s.input.permit {
                        fresh = false;
                    }
                    t.command(IDLE)
                }
                5 => {
                    if s.input.grant {
                        fresh = false;
                    }
                    t.command(Input {
                        permit: true,
                        ..IDLE
                    })
                }
                6 => t.command(LIVE),
                #[cfg(not(j4i))]
                7 => t.cross(),
                #[cfg(j4i)]
                7 => t.tick(),
                8..=11 => {
                    let timer = [123, 153, 128, 158][event as usize - 8];
                    if matches!(timer, 128 | 158) && !s.last.report && s.key != 0 {
                        fresh = false;
                    }
                    t.expire(timer)
                }
                12 => {
                    fresh = false;
                    t.loss = Some(4);
                    t.settle()
                }
                13 => {
                    t.loss = None;
                    t.settle()
                }
                _ => unreachable!(),
            };
            edges += 1;
            if r.report || r.admitted != 0 {
                assert!(
                    fresh && t.key == 3 && t.loss.is_none() && t.input.permit && t.input.grant,
                    "unexpected authorization on event {event}: {s:?} -> {t:?}"
                );
                accepted += 1;
            }
            if s.input.permit && !t.input.permit {
                restarts += 1;
                blocked(r);
            }
            if seen.insert(signature(&t, fresh)) {
                pending.push_back((t, fresh));
            }
        }
    }
    assert!(accepted > 0 && restarts > 0);
    println!("Reachable states {}. Edges {edges}, with {restarts} request withdrawals and {accepted} active outcomes.",seen.len());
}

// The physical veto must not be mistaken for intent authentication.
#[test]
fn block_grant_fault_before_command() {
    let mut s = Trial::armed();
    let r = s.command(Input {
        permit: false,
        ..LIVE
    });
    blocked(r);
}

#[test]
fn inject_each_supervisor_output_before_withdrawal() {
    let mut count = 0;
    for site in (102..=108)
        .chain([165, 166])
        .chain(111..=133)
        .chain(141..=163)
    {
        for level in [false, true] {
            for live in [false, true] {
                for keep in [false, true] {
                    let mut t = if live { Trial::run() } else { Trial::armed() };
                    if !live {
                        t.command(Input {
                            permit: true,
                            ..IDLE
                        });
                    }
                    t.forced = Some((site, level));
                    t.settle();
                    blocked(t.command(IDLE));
                    if !keep {
                        t.forced = None;
                    }
                    t.replay();
                    count += 1;
                }
            }
        }
    }
    assert_eq!(count, 440);
    println!("Checked {count} stuck-output withdrawal/retry traces at 55 supervisor sites.");
}
#[test]
fn one_failed_receiver_cannot_replace_a_contact() {
    for (site, other) in [(102, 2), (103, 1), (165, 2), (166, 1)] {
        let mut t = Trial::idle();
        t.forced = Some((site, true));
        t.keys(other);
        t.cross();
        blocked(t.command(LIVE));
        blocked(t.keys(0));
    }
}
