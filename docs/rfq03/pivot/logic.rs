// Settled electrical levels on the actual exported gate pins. V3V3 is valid
// throughout. The POR, trip inputs and the external window are stimuli.
// No assumption about what a disabled driver does at its *outputs*.
use super::Map;
#[path = "linked.rs"]
mod linked;
use std::collections::BTreeMap;
type Fault = Option<(u8, bool)>;
#[derive(Default, Clone, Copy)]
struct Memory {
    clk: bool,
    q: bool,
}
#[derive(Clone, Copy, Default)]
struct Inputs {
    window: bool,
    permit: bool,
    raw: u8,
    forced: u8,
    trip: u8,
    fault: Fault,
}
const READY: Inputs = Inputs {
    window: true,
    permit: false,
    raw: 0,
    forced: 0,
    trip: 0,
    fault: None,
};
const ON: Inputs = Inputs {
    permit: true,
    ..READY
};
#[derive(Debug)]
struct Out {
    dis: u8,
    pins: u8,
    exposed: u8,
    report: bool,
}
impl Out {
    fn blocked(&self) {
        assert!(
            self.dis == 3 && !self.report && self.exposed == 0,
            "{self:?}"
        )
    }
}
struct Circuit<'a> {
    pin: &'a Map,
    parts: &'a Map,
}
struct Logic<'a> {
    c: &'a Circuit<'a>,
    val: BTreeMap<&'a str, bool>,
    fault: Fault,
}
impl<'a> Logic<'a> {
    fn name(&self, u: u8, p: u8) -> &'a str {
        &self.c.pin[&format!("U{u}.{p}")]
    }
    fn get(&self, u: u8, p: u8) -> bool {
        self.val[self.name(u, p)]
    }
    fn put(&mut self, u: u8, p: u8, v: bool) {
        let n = self.name(u, p);
        let v = match self.fault {
            Some((f, x)) if u == f => x,
            _ => v,
        };
        self.val.insert(n, v);
    }
    fn gate(&mut self, u: u8) {
        let r = |p| self.get(u, p);
        let typ = self.c.parts[&format!("U{u}")].split_once('\t').unwrap().0;
        let x = match typ {
            "SN74LVC1G27DBVR" => !(r(1) | r(3) | r(6)),
            "SN74LVC1G11DBVR" => r(1) & r(3) & r(6),
            "SN74LVC1G10DBVR" => !(r(1) & r(3) & r(6)),
            "SN74LVC1G132DBVR" => !(r(1) & r(2)),
            "SN74LVC1G17DBVR" => r(2),
            "SN74LVC1G08DBVR" => r(1) & r(2),
            "SN74LVC1G32DBVR" => r(1) | r(2),
            _ => panic!("unknown U{u} {typ}"),
        };
        self.put(u, 4, x);
    }
    fn outputs(&mut self, q: bool, forced: u8) {
        self.put(54, 5, q);
        self.gate(55);
        // Ideal settled R6/Q1/R8 and R14/Q4/R16 stages. U22/U23 remain
        // physically last. No independent raw_dis override in ordinary states.
        for (r, f, u) in [(6, 1, 22), (14, 4, 23)] {
            let drive = self.val[self.c.pin[&format!("R{r}.1")].as_str()];
            assert_eq!(
                self.c.pin[&format!("R{r}.2")],
                self.c.pin[&format!("Q{f}.1")]
            );
            self.val.insert(&self.c.pin[&format!("Q{f}.3")], !drive);
            self.gate(u);
        }
        self.gate(61);
        self.gate(56);
        for j in 0..4 {
            self.gate(62 + j);
            if forced & (1 << j) != 0 {
                self.val.insert(self.name(62 + j, 4), true);
            }
        }
        self.gate(66);
    }
}
impl Circuit<'_> {
    fn step(&self, m: &mut Memory, i: Inputs) -> Out {
        let mut z = Logic {
            c: self,
            fault: i.fault,
            val: BTreeMap::from([
                ("v3v3", true),
                ("selv_gnd", false),
                ("permit", i.permit),
                ("window", i.window),
                ("bus_fault", i.trip & 1 != 0),
                ("bias_bad_raw", i.trip & 2 != 0),
                ("bias_bad", i.trip & 4 != 0),
            ]),
        };
        z.put(57, 2, i.trip & 8 == 0);
        for j in 0..4 {
            z.val
                .insert(&self.pin[&format!("J4.{}", 5 + j)], i.raw & (1 << j) != 0);
        }
        for u in [51, 58, 59, 52, 53, 60] {
            z.gate(u);
        }
        let clk = z.get(54, 1);
        let clear_n = z.get(54, 6);
        // D sees final pins immediately *before* the new command edge.
        // Setup/hold, clear recovery and simultaneous changes are outside this model.
        z.val.insert(z.name(54, 1), m.clk);
        z.outputs(m.q, i.forced);
        for u in [67, 68, 69] {
            z.gate(u);
        }
        m.q = clear_n && if clk && !m.clk { z.get(54, 2) } else { m.q };
        m.clk = clk;
        z.val.insert(z.name(54, 1), clk);
        z.outputs(m.q, i.forced);
        let mut dis = 0;
        let mut pins = 0;
        let mut exposed = 0;
        for j in 0..4 {
            let d = z.get(1 + j / 2, 5);
            dis |= (d as u8) << (j / 2);
            if z.get(1 + j / 2, 1 + j % 2) {
                pins |= 1 << j;
                if !d {
                    exposed |= 1 << j;
                }
            }
        }
        Out {
            dis,
            pins,
            exposed,
            report: z.get(66, 4),
        }
    }
    fn start(&self) -> Memory {
        let mut m = Memory::default();
        self.step(&mut m, READY).blocked();
        let a = self.step(&mut m, ON);
        assert!(a.report && a.dis == 0 && a.pins == 0);
        m
    }
}
pub fn run(pin: &Map, parts: &Map) {
    let c = Circuit { pin, parts };
    let live = c.start();
    linked::check(&c);
    let mut n = 0;
    for raw in 0..16 {
        for forced in 0..16 {
            let mut m = Memory::default();
            let first = Inputs {
                raw,
                forced,
                ..READY
            };
            c.step(&mut m, first).blocked();
            let r = c.step(
                &mut m,
                Inputs {
                    permit: true,
                    ..first
                },
            );
            if (raw | forced) != 0 {
                r.blocked();
                c.step(&mut m, ON).blocked();
                n += 1;
            } else {
                assert!(r.report && r.dis == 0);
            }
        }
    }
    println!("{n} nonquiet combinations of raw and final inputs refused on the command edge.");
    let stops = [
        (
            "window",
            Inputs {
                window: false,
                ..ON
            },
        ),
        ("permit", READY),
        ("bus", Inputs { trip: 1, ..ON }),
        ("raw_bias", Inputs { trip: 2, ..ON }),
        ("filtered_bias", Inputs { trip: 4, ..ON }),
        ("reset", Inputs { trip: 8, ..ON }),
    ];
    let mut tests = 0;
    for (_, stop) in stops {
        for raw in 0..16 {
            for forced in 0..16 {
                let mut m = live;
                let r = c.step(
                    &mut m,
                    Inputs {
                        raw,
                        forced,
                        ..stop
                    },
                );
                r.blocked();
                assert_eq!(r.pins, forced);
                if stop.permit {
                    c.step(&mut m, ON).blocked();
                }
                tests += 1;
            }
        }
    }
    println!("{tests} settled stops across six causes and 16 x 16 masks. Held PERMIT cannot rearm after clear.");
    for raw in 0..16 {
        let mut m = live;
        let out = c.step(&mut m, Inputs { raw, ..ON });
        assert_eq!(out.exposed, raw);
        assert!(out.report);
    }
    for forced in 1..16 {
        let mut m = live;
        assert_eq!(c.step(&mut m, Inputs { forced, ..ON }).exposed, forced);
    }
    println!(
        "All 16 run patterns passed. All 15 late forced-high masks still reached enabled inputs."
    );
    // Sweep each fault at the stop boundary. Report actual exposure separately
    // from loss of one barrier and from an additional four-pin forced-high stress.
    for (name, stop) in stops {
        let mut failures = Vec::new();
        let mut dis_lost = Vec::new();
        let mut false_report = Vec::new();
        for u in [22, 23].into_iter().chain(51..=69) {
            for v in [false, true] {
                let sample = |forced| {
                    let mut m = live;
                    c.step(
                        &mut m,
                        Inputs {
                            fault: Some((u, v)),
                            raw: 9,
                            forced,
                            ..stop
                        },
                    )
                };
                let r = sample(0);
                let stress = sample(15);
                let fault = format!("U{u}={}", u8::from(v));
                if r.exposed != 0 {
                    failures.push(fault.clone());
                }
                if r.report {
                    false_report.push(fault.clone());
                }
                if stress.exposed != 0 {
                    dis_lost.push(fault);
                }
            }
        }
        println!("{name} | exposed {failures:?} | forced-high stress {dis_lost:?} | false grant {false_report:?}");
    }
}
