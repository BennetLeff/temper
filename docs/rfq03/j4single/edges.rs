// Settled, ordered events only. No asynchronous recovery/setup claim.
use std::collections::{BTreeMap, BTreeSet, VecDeque};

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, PartialOrd, Ord)]
struct State {
    cmd: bool,
    clk: bool,
    clean: bool,
    alive: bool,
    por: bool,
    first: bool,
    ready: bool,
    latched: bool,
}
impl State {
    fn step(self, word: u8) -> Self {
        let cmd = word & 1 != 0;
        let clean = word & 14 == 0;
        let por = word & 16 != 0;
        let clk = word & 32 != 0;
        let expired = word & 64 != 0;
        // B tied high. U53 can start on CLR release, even without a falling clock.
        let trigger = clean && !clk && (!self.clean || self.clk);
        let alive = clean && (trigger || (self.alive && !expired));
        let clr = alive && por;
        let rise = clk && !self.clk;
        let first = clr && (rise || self.first);
        let ready = clr && if rise { self.first } else { self.ready };
        // A request coincident with readiness is excluded from the guarantee.
        // This discrete convention evaluates the request first.
        let latched = ready && (self.latched || (self.ready && !self.cmd && cmd));
        Self {
            cmd,
            clk,
            clean,
            alive,
            por,
            first,
            ready,
            latched,
        }
    }
    fn grant(self) -> bool {
        self.cmd && self.latched
    }
}

fn check_netlist() {
    let net: BTreeMap<_, _> = include_str!("../j4owner/delta.tsv")
        .lines()
        .map(|s| s.split_once('\t').unwrap())
        .collect();
    for (id, pins) in [
        (
            60,
            "j4_clk v3v3 j4_first_nc selv_gnd j4_first j4_clrn v3v3 v3v3",
        ),
        (
            61,
            "j4_clk j4_first j4_ready_nc selv_gnd j4_ready j4_clrn v3v3 v3v3",
        ),
        (
            54,
            "j4_cmd v3v3 j4_nq_nc selv_gnd j4_latched j4_ready v3v3 v3v3",
        ),
        (58, "j4_alive j4_por selv_gnd j4_clrn v3v3"),
        (55, "j4_latched j4_cmd selv_gnd permit_safe v3v3"),
        (56, "permit_safe j4_cmd selv_gnd j4_drive v3v3"),
        (
            53,
            "j4_clk v3v3 j4_clean selv_gnd j4_alive j4_cx j4_rx v3v3",
        ),
        (51, "bias_bad_raw selv_gnd bias_bad j4_clean v3v3 bus_fault"),
    ] {
        for (i, want) in pins.split_whitespace().enumerate() {
            assert_eq!(net[format!("U{id}.{}", i + 1).as_str()], want);
        }
    }
}

fn check_graph() {
    // Independent history tracks rising edges since clear and the most
    // recent request. Count is saturated at two. Explore to a fixed point.
    let seed = (State::default(), 0u8, false);
    let mut queue = VecDeque::from([seed]);
    let mut seen = BTreeSet::from([seed]);
    let (mut checked, mut grants, mut cleared, mut held) = (0, 0, 0, 0);
    while let Some((s, count, armed)) = queue.pop_front() {
        for word in 0..128 {
            let t = s.step(word);
            let valid = t.alive && t.por;
            let next = if !valid {
                0
            } else {
                (count + u8::from(!s.clk && t.clk)).min(2)
            };
            let arm = valid && (armed || (count == 2 && !s.cmd && t.cmd));
            assert_eq!((t.first, t.ready, t.latched), (next > 0, next == 2, arm));
            if word & 14 != 0 || !valid {
                assert!(!t.grant() && !t.latched && !t.ready && !t.first);
                cleared += 1;
            }
            if s.cmd && !s.latched && t.cmd {
                assert!(!t.grant());
                held += 1
            }
            if t.grant() && !s.grant() {
                assert!(!s.cmd && count == 2 && valid);
                grants += 1;
            }
            checked += 1;
            if seen.insert((t, next, arm)) {
                queue.push_back((t, next, arm))
            }
        }
    }
    assert!(grants > 0 && held > 0 && cleared > 0);
    println!("Reachable states {}, transitions {checked}, new grant transitions {grants}, clear transitions {cleared}, held inhibited {held}",seen.len());
}
fn trace(words: &[u8]) -> String {
    let mut s = State::default();
    words
        .iter()
        .map(|&w| {
            s = s.step(w);
            if s.grant() {
                '1'
            } else {
                '0'
            }
        })
        .collect()
}
fn main() {
    check_netlist();
    check_graph();
    post_request();
    for (label, words, want) in [
        ("clock LOW at release", &[0, 16, 17, 81][..], "0000"),
        ("one rise", &[48, 16, 48, 49, 113], "00000"),
        (
            "two rises then request",
            &[48, 16, 48, 16, 48, 49],
            "000001",
        ),
        ("early held command", &[48, 17, 49, 17, 49, 17], "000000"),
        (
            "stopped after two rises, before timeout",
            &[48, 16, 48, 16, 48, 49, 113],
            "0000010",
        ),
        (
            "request coincides with rise two",
            &[48, 16, 48, 16, 49],
            "00000",
        ),
        (
            "rise two settles first",
            &[48, 16, 48, 16, 48, 49],
            "000001",
        ),
    ] {
        let observed = trace(words);
        assert_eq!(observed, want);
        println!("{label} {observed}");
    }
    for (name, fault) in [
        ("raw", 19),
        ("filtered", 21),
        ("bus", 25),
        ("power reset", 1),
        ("timeout", 81),
    ] {
        let words = [
            48, 16, 48, 16, 48, 17, fault, 49, 17, 49, 17, 49, 17, 16, 17,
        ];
        let observed = trace(&words);
        assert_eq!(observed, "000001000000001");
        println!("{name} held through recovery, then fresh request {observed}");
    }
    // TI SN74LVC1G74 sections 6.6 and 6.7. 3.3 V, -40 to 125 C.
    // Unit ps. Effective skew = CLK61 minus CLK60 minus interstage data delay.
    let mut counts = [0; 3];
    for skew in (-2000..=2000).step_by(10) {
        let hold_margin = 2200 - skew - 1200;
        let setup_period = 7900 + 1300 - skew;
        assert_eq!(hold_margin >= 0, skew <= 1000);
        assert_eq!(setup_period, 9200 - skew);
        counts[if hold_margin < 0 {
            0
        } else if hold_margin == 0 {
            1
        } else {
            2
        }] += 1;
    }
    assert_eq!(counts, [100, 1, 300]);
    println!("Effective skew grid -2000..2000 ps step 10 ps. Hold margin negative 100, zero 1, positive 300. No measured path delay.");
}

// Future design comparison only. Require two new falling edges after
// J4-B would qualify a request. Do not count an edge concurrent with entry.
#[derive(Default, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
struct Future {
    b: State,
    one: bool,
    two: bool,
}
impl Future {
    fn step(self, word: u8) -> Self {
        let b = self.b.step(word);
        let active = b.grant() && self.b.grant();
        let falling = self.b.clk && !b.clk;
        let one = active && (falling || self.one);
        let two = active && (self.two || (falling && self.one));
        Self { b, one, two }
    }
}
fn post_request() {
    let start = (Future::default(), 0u8);
    let mut seen = BTreeSet::from([start]);
    let mut queue = VecDeque::from([start]);
    let mut transitions = 0;
    let mut releases = 0;
    while let Some((s, count)) = queue.pop_front() {
        for word in 0..128 {
            let t = s.step(word);
            let next = if t.b.grant() && s.b.grant() {
                (count + u8::from(s.b.clk && !t.b.clk)).min(2)
            } else {
                0
            };
            assert_eq!(t.two, next == 2);
            if t.two && !s.two {
                releases += 1;
                assert!(t.b.grant() && s.b.grant() && s.b.clk && !t.b.clk);
            }
            transitions += 1;
            if seen.insert((t, next)) {
                queue.push_back((t, next))
            }
        }
    }
    assert!(releases > 0);
    println!("Post-request model only. {} states, {transitions} transitions, {releases} qualifying transitions.",seen.len());
    for (name, tail, expected) in [
        ("stopped before request", &[49, 113][..], "00"),
        ("one more fall", &[49, 17, 49, 113], "0000"),
        ("two more falls then stop", &[49, 17, 49, 17, 81], "00010"),
        (
            "command falls and returns",
            &[49, 17, 48, 49, 17, 49, 17],
            "0000001",
        ),
        (
            "fault between falls",
            &[49, 17, 51, 49, 17, 49, 17],
            "0000000",
        ),
    ] {
        let mut s = Future::default();
        for word in [48, 16, 48, 16, 48] {
            s = s.step(word);
        }
        let observed: String = tail
            .iter()
            .map(|&w| {
                s = s.step(w);
                if s.two {
                    '1'
                } else {
                    '0'
                }
            })
            .collect();
        assert_eq!(observed, expected);
        println!("Post-request {name} {observed}");
    }
    // Sensitivity only. Constant integer periods in microseconds.
    // Start immediately after a falling edge in the worst phase, and
    // omit any path whose next fall would be at/after expiry.
    let budget_ns = 2_000_000 - 1_552_196;
    let mut in_budget = 0;
    let mut late = 0;
    let mut expired = 0;
    for period in 1..=300 {
        for phase in 1..=period {
            for timeout in [20, 50, 100, 200, 400] {
                if period >= timeout {
                    expired += 1;
                    continue;
                }
                if (phase + period) * 1000 <= budget_ns {
                    in_budget += 1
                } else {
                    late += 1
                }
            }
        }
    }
    assert_eq!(in_budget + late + expired, 225750);
    assert!(late > 0 && expired > 0 && in_budget > 0);
    println!("Post-request sensitivity assuming 1552.196 us receiver rise. Within remaining budget {in_budget}, late {late}, timeout or tie {expired}. No analog timing guarantee.");
}
