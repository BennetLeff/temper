// J4-L settled model. Only the listed cones are evaluated. Command receivers,
// clocks, the supervisor, the prior disable sources and the post banks are
// boundary stimuli. No propagation delays or driver waveforms are inferred.
use std::{collections::BTreeMap, fs};
type Map = BTreeMap<String, String>;
fn table(name: &str) -> Map {
    let mut x = Map::new();
    for row in fs::read_to_string(format!("{name}.tsv")).unwrap().lines() {
        let (k, v) = row.split_once('\t').unwrap();
        assert!(x.insert(k.into(), v.into()).is_none());
    }
    x
}
fn verify() -> Map {
    assert_eq!(table("controller-ref"), table("controller"));
    let mut expected = table("section-ref");
    assert_eq!(expected, table("section"));
    assert_eq!(expected.len(), 3061);
    for row in include_str!("moves.tsv").lines() {
        let v: Vec<_> = row.split('\t').collect();
        assert_eq!(expected.insert(v[0].into(), v[4].into()).unwrap(), v[1]);
    }
    for row in include_str!("parts.tsv").lines() {
        let v: Vec<_> = row.split('\t').collect();
        let mpn = expected[v[1]].clone();
        assert!(expected.insert(v[0].into(), mpn).is_none());
        for (i, net) in v[2].split_whitespace().enumerate() {
            assert!(expected
                .insert(format!("{}.{}", v[0], i + 1), net.into())
                .is_none());
        }
    }
    let actual = table("study");
    assert_eq!(actual.len(), 3311);
    for (pin, net) in &expected {
        assert_eq!(actual.get(pin), Some(net), "terminal {pin}");
    }
    assert_eq!(expected.len(), actual.len());
    for (n, group) in [
        ("leg_a-driver_dis", "U1.5 U216.4 U90.2 R73.2"),
        ("leg_b-driver_dis", "U2.5 U217.4 U91.2 R76.2"),
        ("g_ha", "U1.1 U201.4 U209.1"),
        ("g_la", "U1.2 U202.4 U209.3"),
        ("g_hb", "U2.1 U203.4 U210.1"),
        ("g_lb", "U2.2 U204.4 U210.3"),
        ("l_arm_a", "U221.4 U184.6 U223.3"),
        ("l_arm_b", "U222.4 U196.6 U223.6"),
    ] {
        let mut required = group.split_whitespace().collect::<Vec<_>>();
        required.sort_unstable();
        let found = actual
            .iter()
            .filter(|(_, v)| *v == n)
            .map(|(k, _)| k.as_str())
            .collect::<Vec<_>>();
        assert_eq!(found, required, "fanout {n}");
    }
    println!("K controller and power XML match both archived exports. L has 757 parts, 2554 terminals, 7 prior terminals moved.");
    actual
}
#[derive(Copy, Clone, Default, Debug, PartialEq)]
struct Ff {
    clk: bool,
    q: bool,
}
#[derive(Copy, Clone, Default, PartialEq)]
struct State {
    sample: Ff,
    due: Ff,
    proof: Ff,
    a: Ff,
    b: Ff,
}
#[derive(Clone, Copy, Default)]
struct In {
    arm: bool,
    clock: bool,
    cmd: u8,
    blind: u8,
    health: bool,
    qualify: bool,
    pass: bool,
    raw: u8,
    stuck: u8,
    prior: u8,
    force: Option<(usize, bool)>,
}
const IDLE: In = In {
    arm: false,
    clock: false,
    cmd: 0,
    blind: 0,
    health: true,
    qualify: false,
    pass: false,
    raw: 0,
    stuck: 0,
    prior: 0,
    force: None,
};
const ARM: In = In { arm: true, ..IDLE };
const WAIT: In = In { cmd: 3, ..ARM };
const RUN: In = In {
    qualify: true,
    pass: true,
    ..WAIT
};
struct Logic<'a> {
    t: &'a Map,
    w: BTreeMap<&'a str, bool>,
    fault: Option<(usize, bool)>,
}
impl<'a> Logic<'a> {
    fn pin(&self, u: usize, k: usize) -> &'a str {
        &self.t[&format!("U{u}.{k}")]
    }
    fn read(&self, u: usize, k: usize) -> bool {
        let p = self.pin(u, k);
        *self
            .w
            .get(p)
            .unwrap_or_else(|| panic!("U{u}.{k} {p} missing"))
    }
    fn put(&mut self, u: usize, k: usize, y: bool) {
        let forced = match self.fault {
            Some((r, s)) if r == u => s,
            _ => y,
        };
        assert!(self.w.insert(self.pin(u, k), forced).is_none());
    }
    fn gate(&mut self, u: usize) {
        let x = |k| self.read(u, k);
        let typ = self.t[&format!("U{u}")].split_once('\t').unwrap().0;
        let y = match typ {
            "SN74LVC1G08DBVR" => x(1) & x(2),
            "SN74LVC1G32DBVR" => x(1) | x(2),
            "SN74LVC1G132DBVR" => !(x(1) & x(2)),
            "SN74LVC1G17DBVR" => x(2),
            "SN74LVC1G11DBVR" => x(1) & x(3) & x(6),
            "SN74LVC1G27DBVR" => !(x(1) | x(3) | x(6)),
            _ => panic!("unknown U{u} {typ}"),
        };
        self.put(u, 4, y)
    }
    fn ff(&mut self, u: usize, m: &mut Ff) {
        assert!(self.t[&format!("U{u}")].starts_with("SN74LVC1G74DCTR\t"));
        assert!(self.read(u, 7));
        let clk = self.read(u, 1);
        m.q = self.read(u, 6) && (if clk && !m.clk { self.read(u, 2) } else { m.q });
        m.clk = clk;
        self.put(u, 5, m.q)
    }
}
#[derive(Debug, Clone, Copy)]
struct Seen {
    dis: u8,
    armed: u8,
    report: bool,
    ready: bool,
    high: u8,
}
impl Seen {
    fn blocked(self) {
        assert_eq!(self.dis, 3, "{self:?}");
        assert!(!self.report, "{self:?}")
    }
    fn live(self) {
        assert_eq!(self.dis, 0, "{self:?}");
        assert!(self.report && self.armed == 3, "{self:?}")
    }
}
fn step(t: &Map, m: &mut State, i: In) -> Seen {
    for _ in 0..6 {
        let old = *m;
        let mut z = Logic {
            t,
            w: BTreeMap::from([
                ("v3v3", true),
                ("selv_gnd", false),
                ("g_arm", i.arm),
                ("j4_clk", i.clock),
                ("i_dis_released", i.arm),
                ("h_mask_ready", i.arm),
                ("g_inhibit", !i.arm),
                ("i_second_b", i.health),
                ("j4_clean", true),
                ("k_qualified", i.qualify),
                ("k_pass", i.pass),
                ("permit_safe", i.pass),
                ("j4_cmd", (i.cmd | (i.blind >> 2)) & 1 != 0),
                ("j4_cmd2", (i.cmd | (i.blind >> 2)) & 2 != 0),
                ("k_req_a", (i.cmd | i.blind) & 1 != 0),
                ("k_req_b", (i.cmd | i.blind) & 2 != 0),
                ("leg_a-raw_dis", i.prior & 1 != 0),
                ("leg_b-raw_dis", i.prior & 2 != 0),
                ("l_ready_raw", i.cmd == 0 && !i.pass && i.raw == 0),
                ("k_other_quiet", i.raw & 14 == 0),
                ("pwm_ha", i.raw & 1 != 0),
            ]),
            fault: i.force,
        };
        for (k, name) in ["ha", "la", "hb", "lb"].iter().enumerate() {
            let n = z.pin(83 + k, 1);
            assert_eq!(n, format!("pwm_{name}"));
            if k != 0 {
                z.w.insert(n, i.raw & (1 << k) != 0);
            }
            z.gate(83 + k);
            z.gate(201 + k);
            if i.stuck & (1 << k) != 0 {
                z.w.insert(z.pin(201 + k, 4), true);
            }
        }
        for u in [209, 210, 211, 218, 212, 213, 224, 225, 226, 227] {
            z.gate(u);
        }
        z.ff(214, &mut m.sample);
        z.ff(228, &mut m.due);
        for (u, prev) in [(219, m.a), (220, m.b), (230, m.proof)] {
            assert!(t[&format!("U{u}")].starts_with("SN74LVC1G74DCTR\t"));
            z.put(u, 3, !prev.q);
        }
        for u in [
            231, 221, 222, 81, 82, 232, 233, 223, 215, 216, 217, 90, 91, 229, 98, 99, 205, 56, 184,
            196,
        ] {
            z.gate(u);
        }
        for (u, prev) in [(219, &mut m.a), (220, &mut m.b), (230, &mut m.proof)] {
            assert!(z.read(u, 7));
            let clk = z.read(u, 1);
            prev.q = z.read(u, 6)
                && if clk && !prev.clk {
                    z.read(u, 2)
                } else {
                    prev.q
                };
            prev.clk = clk;
        }
        if *m == old {
            let pair = |a, b| u8::from(a) | (u8::from(b) << 1);
            let mut high = 0;
            for k in 0..4 {
                if z.read(1 + k / 2, 1 + k % 2) && !z.read(1 + k / 2, 5) {
                    high |= 1 << k;
                }
            }
            return Seen {
                dis: pair(z.read(1, 5), z.read(2, 5)),
                armed: pair(z.w["i_armed"], z.w["k_armed_b"]),
                report: z.w["j4_drive"],
                ready: z.w["g_ready"],
                high,
            };
        }
    }
    panic!("failed to settle")
}
fn start(t: &Map) -> State {
    let mut m = State::default();
    let s = step(t, &mut m, IDLE);
    s.blocked();
    assert!(s.ready);
    let s = step(t, &mut m, ARM);
    s.blocked();
    assert_eq!(s.armed, 3);
    step(t, &mut m, WAIT).blocked();
    step(t, &mut m, RUN).live();
    step(t, &mut m, In { clock: true, ..RUN }).live();
    step(t, &mut m, RUN).live();
    m
}
fn main() {
    let t = verify();
    let live = start(&t);
    let mut count = 0;
    for stuck in 1..16 {
        for onset in 0..4 {
            let mut m = State::default();
            for (k, mut i) in [IDLE, ARM, WAIT, RUN].into_iter().enumerate() {
                if k >= onset {
                    i.stuck = stuck;
                }
                let s = step(&t, &mut m, i);
                s.blocked();
                if k == 0 && onset == 0 {
                    assert!(!s.ready)
                }
            }
            // Losing the high after the sample must not authorize by itself.
            step(&t, &mut m, RUN).blocked();
            count += 1;
        }
    }
    assert_eq!(count, 60);
    println!("60 sustained final-high starts refused on or before sampling. Subsequent low alone did not release DIS.");
    // Trace the settled signal levels after an established release. The C
    // fixture applies these levels at each boundary, with no transport delay.
    let mut exported = String::new();
    let mut stops = 0;
    for pwm in 0..16 {
        let mut m = live;
        let active = In { raw: pwm, ..RUN };
        let s = step(&t, &mut m, active);
        s.live();
        assert_eq!(s.high, pwm);
        for stuck in 0..16 {
            // Intentionally leave K's qualifiers and both upstream latches high.
            for (cause, stop) in [
                In { cmd: 1, ..active },
                In { cmd: 2, ..active },
                In {
                    health: false,
                    ..active
                },
                In { prior: 1, ..active },
                In { prior: 2, ..active },
                In {
                    qualify: false,
                    ..active
                },
                In {
                    pass: false,
                    ..active
                },
                In {
                    arm: false,
                    ..active
                },
            ]
            .into_iter()
            .enumerate()
            {
                let mut held = m;
                let s = step(&t, &mut held, In { stuck, ..stop });
                s.blocked();
                assert_eq!(s.high, 0);
                assert_eq!(s.armed, 0);
                if pwm == 0 && stuck == 0 {
                    exported.push_str(&format!(
                        "{} {} {} {}\n",
                        cause,
                        s.armed,
                        s.dis,
                        u8::from(s.report)
                    ));
                }
                if stop.arm {
                    step(&t, &mut held, RUN).blocked();
                }
                step(&t, &mut held, IDLE).blocked();
                step(&t, &mut held, ARM).blocked();
                step(&t, &mut held, WAIT).blocked();
                step(&t, &mut held, RUN).live();
                stops += 1;
            }
        }
    }
    println!("{stops} stops across 16 PWM patterns and 16 stuck masks. Both DIS high and both ARMED low. Fresh restart verified.");
    assert_eq!(exported.lines().count(), 8);
    fs::write("returns.tsv", exported.replace(' ', "\t")).unwrap();
    // Before any DIS falling edge, the event memories alone cannot
    // distinguish delayed release from a permanent refusal.
    for prior in [1, 2, 3] {
        let mut m = State::default();
        for i in [IDLE, ARM, WAIT] {
            step(&t, &mut m, i).blocked();
        }
        let held = In { prior, ..RUN };
        let mut delayed = m;
        for _ in 0..8 {
            let s = step(&t, &mut m, held);
            s.blocked();
            assert_eq!(s.armed, 3);
        }
        let s = step(
            &t,
            &mut m,
            In {
                clock: true,
                ..held
            },
        );
        s.blocked();
        assert_eq!(s.armed, 0);
        step(&t, &mut m, RUN).blocked();
        step(&t, &mut delayed, held).blocked();
        step(&t, &mut delayed, RUN).live();
        step(&t, &mut delayed, In { clock: true, ..RUN }).live();
    }
    println!("Three held prior disables prevented both legs releasing. Next clock latched refusal. No clock left ARMED high. Three releases before the edge passed.");
    for gate in [216, 217] {
        let mut m = State::default();
        for i in [IDLE, ARM, WAIT] {
            step(&t, &mut m, i).blocked();
        }
        let fault = In {
            force: Some((gate, true)),
            ..RUN
        };
        let s = step(&t, &mut m, fault);
        assert_eq!((s.armed, s.dis, s.report), (3, 1 << (gate - 216), false));
        let s = step(
            &t,
            &mut m,
            In {
                clock: true,
                ..fault
            },
        );
        s.blocked();
        assert_eq!(s.armed, 0);
    }
    println!(
        "A final DIS forced high leaves the other leg enabled until the proof edge in both cases."
    );
    let mut bypasses = vec![];
    for u in 209..=233 {
        for level in [false, true] {
            let mut m = live;
            let s = step(
                &t,
                &mut m,
                In {
                    cmd: 1,
                    stuck: 15,
                    force: Some((u, level)),
                    ..RUN
                },
            );
            if s.high != 0 {
                bypasses.push((u, level, s.high));
            }
        }
    }
    println!("With four outputs forced high and prior authorization held, additional faults exposing driver inputs: {bypasses:?}");
    assert_eq!(bypasses, [(216, false, 3), (217, false, 12)]);
    for cmd in [1, 2] {
        let lost = 3 ^ cmd;
        for blind in [lost, lost << 2] {
            let mut m = live;
            let s = step(
                &t,
                &mut m,
                In {
                    cmd,
                    blind,
                    stuck: 15,
                    ..RUN
                },
            );
            s.blocked();
            assert_eq!(s.armed, 0);
            step(&t, &mut m, RUN).blocked();
        }
        let mut m = live;
        let s = step(
            &t,
            &mut m,
            In {
                cmd,
                blind: lost | (lost << 2),
                stuck: 15,
                ..RUN
            },
        );
        s.live();
        assert_eq!(s.high, 15);
    }
    println!("Four single receiver concealments stopped. Forcing both observations high hid either command loss.");
    let mut m = live;
    step(&t, &mut m, In { arm: false, ..RUN }).blocked();
    step(&t, &mut m, RUN).blocked();
    println!("ARM low then high without a fresh sample edge stayed inhibited.");
    let mut late = 0;
    for stuck in 1..16 {
        let mut m = live;
        let s = step(&t, &mut m, In { stuck, ..RUN });
        s.live();
        assert_eq!(s.high, stuck);
        late += 1;
    }
    println!("{late} high masks first applied after sampling still reached enabled driver inputs. No pulse or energy bound.");
}
