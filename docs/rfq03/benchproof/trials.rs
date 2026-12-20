// Independent test harness. The controller cannot read simulation state.
mod guard;
mod supervisor;
use std::collections::BTreeMap;
use std::fs;
use supervisor::{Phase::*, *};

fn bind() {
    let raw = fs::read_to_string("xml-pins.tsv").unwrap();
    let part = fs::read_to_string("new.tsv").unwrap();
    let pins: BTreeMap<_, _> = raw.lines().map(|r| r.split_once('\t').unwrap()).collect();
    let bom: BTreeMap<_, _> = part
        .lines()
        .map(|r| {
            let t: Vec<_> = r.split('\t').collect();
            (t[0], t[1])
        })
        .collect();
    let mut hits = 0;
    for row in include_str!("boundary.tsv").lines() {
        let mut t = row.split_whitespace();
        let item = t.next().unwrap();
        assert_eq!(bom[item], t.next().unwrap(), "{item}");
        for (i, net) in t.enumerate() {
            let pin = format!("{item}.{}", i + 1);
            if net != "-" {
                assert_eq!(pins[pin.as_str()], net, "{pin}");
                hits += 1;
            }
        }
    }
    assert_eq!(pins.len(), 1456);
    println!(
        "Boundary: {} references and {hits} pin assignments match KiCad XML and resolved parts.",
        include_str!("boundary.tsv").lines().count()
    );
}

// Model only the relevant settled logic. No physical contact movement inferred from Q.
#[derive(Clone, Copy, Default)]
struct Board {
    q: u8,
    previous: u8,
    armed: bool,
    last_permit: bool,
}
impl Board {
    fn sample(&mut self, w: u8, f: Frame, local: bool, start: bool) {
        let valid = local && start;
        let rising = w & !self.previous;
        if !valid || w & WINDOW == 0 {
            self.armed = false;
        } else if f.permit && !self.last_permit {
            self.armed = f.raw == 0 && f.final_pwm == 0;
        }
        for (hold, fire, bit) in [(HA, FA, 1), (HB, FB, 2)] {
            if !valid || w & hold == 0 {
                self.q &= !bit;
            } else if rising & fire != 0 {
                self.q |= bit;
            }
        }
        self.previous = w;
        self.last_permit = f.permit;
    }
}
fn bench(now: u32, wires: u8) -> Frame {
    Frame {
        now,
        acquired: now,
        proofs: ALL,
        dis: 3,
        quiet_current: true,
        tank_safe: true,
        readback: wires,
        ..Frame::default()
    }
}
fn blocked(mut s: Supervisor, f: Frame) {
    let o = s.tick(f);
    assert_eq!(o, Out::default(), "{s:?} {f:?}");
    assert_eq!(s.phase, Fault, "{s:?} {f:?}");
    for n in 1..=3 {
        assert_eq!(s.tick(bench(f.now + n, 0)), Out::default());
        assert_eq!(s.phase, Fault);
    }
}

fn main() {
    bind();
    let mut seq = Supervisor::default();
    let mut latched = Board::default();
    let mut history = vec![];
    let mut snap = vec![];
    let mut pulses = vec![];
    let mut prev = Boot;
    let mut log=String::from("tick_100us\tphase_after_sample\tJ11_1\tJ11_3\tJ11_4\tJ11_5\tJ11_6\tgrant\tcoil_Q_AB\tNC_loop_absent_AB\tpermit\tDIS_AB\tbus_mV\n");
    // Fixed independent record. No phase-dependent contact or crest fabrication.
    for i in 0..=2400 {
        let mut f = bench(i, seq.demand().wires);
        f.latches = latched.q | (u8::from(latched.armed) << 2);
        f.reset = i == 12;
        f.start = if (20..2000).contains(&i) { 3 } else { 0 };
        f.mirrors = match i {
            740..=1489 => 1,
            1490..=2229 => 3,
            2230..=2279 => 2,
            _ => 0,
        };
        f.permit = (1660..2000).contains(&i);
        f.permit_edge_clean = i == 1660;
        f.dis = match i {
            1661 => 2,
            1662..=1999 => 0,
            _ => 3,
        };
        f.report = (1662..2000).contains(&i);
        if (1500..2350).contains(&i) {
            f.present = true;
            f.bus_mv = [170000, 169000];
        }
        if (1510..2000).contains(&i) && (i - 1510) % 83 == 0 {
            f.crest = Some((i - 1510) / 83);
        }
        if (1670..2000).contains(&i) {
            f.raw = if i % 2 == 0 { 9 } else { 6 };
            f.final_pwm = f.raw;
            f.ct = true;
            f.quiet_current = false;
            f.tank_safe = false;
        }
        if (2000..2380).contains(&i) {
            f.tank_safe = false;
        }
        history.push((seq, f));
        if !snap
            .iter()
            .any(|(s, _): &(Supervisor, Frame)| s.phase == seq.phase)
        {
            snap.push((seq, f));
        }
        let out = seq.tick(f);
        assert_ne!(seq.phase, Fault, "{seq:?} {i}");
        latched.sample(out.wires, f, true, true);
        assert_eq!(
            latched.q,
            match i {
                30..=759 => 1,
                760..=1999 => 3,
                _ => 0,
            },
            "coil {i}"
        );
        if out.wires & (FA | FB) != 0 {
            pulses.push((i, out.wires));
        }
        assert_eq!(out.pwm_grant, (1662..2000).contains(&i));
        if out.pwm_grant {
            assert!(latched.armed && latched.q == 3 && f.report && f.dis == 0 && f.permit);
        }
        if i == 0 || seq.phase != prev {
            let bit = |b| u8::from(out.wires & b != 0);
            let ab = |v: u8| format!("{}{}", v & 1, v >> 1);
            log += &format!(
                "{i}\t{:?}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\n",
                seq.phase,
                bit(WINDOW),
                bit(HA),
                bit(FA),
                bit(HB),
                bit(FB),
                u8::from(out.pwm_grant),
                ab(latched.q),
                ab(f.mirrors),
                u8::from(f.permit),
                ab(f.dis),
                f.bus_mv[0]
            );
            prev = seq.phase;
        }
    }
    assert_eq!(seq.phase, Stopped);
    assert_eq!(pulses, [(30, HA | FA), (760, HA | HB | FB)]);
    fs::write("sequence.tsv", log).unwrap();
    println!("Nominal: {} ticks, {} nonfault phases, one FIRE per pole, two consecutive crests, fresh permit, quiet DIS release, no automatic restart.",history.len(),snap.len());
    let mut guards = 0;
    let mut readbacks = 0;
    for &(s, f) in &history {
        for j in 0..PROOFS.len() {
            blocked(
                s,
                Frame {
                    proofs: ALL ^ (1 << j),
                    ..f
                },
            );
            guards += 1;
        }
        blocked(s, Frame { inhibit: true, ..f });
        blocked(
            s,
            Frame {
                acquired: f.now.wrapping_sub(1),
                ..f
            },
        );
        if f.now != 0 {
            blocked(
                s,
                Frame {
                    now: f.now + 1,
                    acquired: f.now + 1,
                    ..f
                },
            );
        }
        for changed in 1..8 {
            blocked(
                s,
                Frame {
                    latches: f.latches ^ changed,
                    ..f
                },
            );
        }
        for changed in 1..32 {
            blocked(
                s,
                Frame {
                    readback: f.readback ^ changed,
                    ..f
                },
            );
            readbacks += 1;
        }
        if s.demand().wires != 0 {
            for bad in [1, 2] {
                blocked(s, Frame { start: bad, ..f });
            }
            let mut async_stop = s;
            assert_eq!(async_stop.trip("independent stop"), Out::default());
            assert_eq!(async_stop.tick(f), Out::default());
        }
    }
    println!("Trip injection: {guards} missing proofs, {readbacks} wrong command readbacks, {} stale frames, {} skipped ticks and {} inhibits. Each withdrew all demands and stayed latched.",history.len(),history.len()-1,history.len());
    println!(
        "Independent settled coil and arm feedback: {} corrupted latch states rejected.",
        history.len() * 7
    );
    let pick = |n: usize| history[n];
    let mut masks = 0;
    for i in 20..=1662 {
        let (s, f) = pick(i);
        for k in 1..16 {
            blocked(s, Frame { raw: k, ..f });
            blocked(s, Frame { final_pwm: k, ..f });
            masks += 2;
        }
        blocked(s, Frame { ct: true, ..f });
    }
    println!(
        "Startup: {masks} nonzero raw or final masks and 1643 CT excursions rejected before grant."
    );
    let mut ok = 0;
    for word in 0u16..1024 {
        let mut s = Supervisor::default();
        for &(_, mut f) in history.iter().take(2281) {
            if let Some(j) = [20, 745, 1500, 1700, 2280].iter().position(|&t| t == f.now) {
                f.mirrors = ((word >> (j * 2)) & 3) as u8;
            }
            s.tick(f);
            if s.phase == Fault {
                break;
            }
        }
        if s.phase == Discharge {
            assert_eq!(word, 0b00_11_11_01_00);
            ok += 1;
        }
    }
    assert_eq!(ok, 1);
    println!("Mirror checkpoints: 1/1024 histories reached discharge. Any out-of-order edge or lost active mirror blocks the reference cycle.");
    for i in [1510, 1593, 1676] {
        let (s, f) = pick(i);
        for bad in [
            [0, 170000],
            [170000, 0],
            [170000, 159999],
            [200001, 200001],
            [119999, 119999],
        ] {
            blocked(s, Frame { bus_mv: bad, ..f });
        }
        blocked(
            s,
            Frame {
                present: false,
                ..f
            },
        );
    }
    for id in [0, 2, u32::MAX] {
        let (s, f) = pick(1593);
        blocked(
            s,
            Frame {
                crest: Some(id),
                ..f
            },
        );
    }
    for i in [21, 300, 742, 755, 1491, 1593, 1600] {
        let (s, f) = pick(i);
        blocked(s, Frame { permit: true, ..f });
    }
    let (s, f) = pick(1660);
    blocked(
        s,
        Frame {
            permit_edge_clean: false,
            ..f
        },
    );
    let mut fast = s;
    fast.tick(Frame {
        dis: 0,
        report: true,
        ..f
    });
    assert_eq!(fast.phase, WaitDis);
    let (s, f) = pick(1662);
    blocked(s, Frame { dis: 1, ..f });
    for i in [32, 500, 762, 997] {
        let (s, f) = pick(i);
        blocked(s, Frame { mirrors: 3, ..f });
    }
    for i in [20, 250, 745, 758, 1200] {
        let (s, f) = pick(i);
        blocked(
            s,
            Frame {
                bus_mv: [5000, 0],
                ..f
            },
        );
    }
    for i in [1670, 1900] {
        let (s, f) = pick(i);
        for d in 1..4 {
            blocked(s, Frame { dis: d, ..f });
        }
        for pwm in 0..16 {
            if pwm != f.raw {
                blocked(
                    s,
                    Frame {
                        final_pwm: pwm,
                        ..f
                    },
                );
            }
        }
        for pwm in [3, 7, 11, 12, 13, 14, 15] {
            blocked(
                s,
                Frame {
                    raw: pwm,
                    final_pwm: pwm,
                    ..f
                },
            );
        }
        blocked(s, Frame { permit: false, ..f });
        blocked(s, Frame { report: false, ..f });
        let mut trough = s;
        trough.tick(Frame {
            present: false,
            bus_mv: [1000; 2],
            ..f
        });
        assert_eq!(trough.phase, Run);
    }
    // Freeze individual physical signals with fresh timestamps.
    for (i, reason) in [
        (300, "pickup timeout"),
        (950, "pickup timeout"),
        (1501, "two crests missing"),
        (1520, "crest lost"),
        (1661, "release skew"),
        (2010, "contact release timeout"),
        (2290, "discharge timeout or retry"),
    ] {
        let (mut s, base) = pick(i);
        for n in 0..=610000 {
            let now = base.now + n;
            s.tick(Frame {
                now,
                acquired: now,
                ..base
            });
            if s.phase == Fault {
                break;
            }
        }
        assert_eq!(s.reason, reason, "{i} {s:?}");
    }
    let (s, f) = pick(2001);
    blocked(s, Frame { ct: true, ..f });
    blocked(s, Frame { dis: 2, ..f });
    let (s, f) = pick(2250);
    blocked(s, Frame { mirrors: 3, ..f });
    let (s, f) = pick(2400);
    blocked(s, Frame { start: 3, ..f });
    println!("Rejected early bus, false/missed crests, stale permit, release skew, illegal pairs, missed release, late CT, mirror reclosure, charged restart and seven frozen-signal deadlines.");
    // Unknown evidence must never become an implied true input.
    for start in 0..4 {
        for reset in [false, true] {
            let mut cold = Supervisor::default();
            for now in 0..=2500 {
                let x = Frame {
                    start,
                    reset,
                    ..bench(now, 0)
                };
                assert_eq!(cold.tick(x), Out::default());
            }
        }
    }
    let mut header = Supervisor::default();
    for &(_, mut sample) in &history {
        sample.proofs = 0;
        assert_eq!(header.tick(sample), Out::default());
    }
    assert_eq!(header.phase, Fault);
    println!("J11-only replay: no demand on any frame. Eight held-button cold starts never armed.");
    counterexamples();
    guard::check();
}
fn counterexamples() {
    let f = bench(0, 0);
    let mut struck = Board::default();
    struck.sample(HA | FA, f, true, true);
    assert_eq!(struck.q, 1);
    // Critical ordering: a false 'B open' can hide a welded power contact.
    let energized = |weld_b: bool| struck.q & 1 != 0 && (struck.q & 2 != 0 || weld_b);
    assert!(!energized(false) && energized(true));
    // A common loss of mirror LED current while the observer rail survives.
    let nc_high = |poles: u8, field: bool| if field { poles } else { 3 };
    assert_eq!(nc_high(3, true), nc_high(0, false));
    // If external authority sticks high, the board does not contain a heartbeat timer.
    let mut stuck = Board::default();
    let run = Frame { permit: true, ..f };
    stuck.sample(HA | FA, f, true, true);
    stuck.sample(HA | HB | FB, f, true, true);
    stuck.sample(HA | HB | WINDOW, run, true, true);
    for _ in 0..10000 {
        stuck.sample(HA | HB | WINDOW, run, true, true);
    }
    assert!(stuck.armed && stuck.q == 3);
    stuck.sample(HA | HB | WINDOW, run, true, false);
    stuck.sample(HA | HB | WINDOW, run, true, true);
    assert!(!stuck.armed && stuck.q == 0);
    println!("Negative controls: hidden K2 weld can energize on K1 closure. Lost field and both open NC loops can read alike. A frozen asserted command retained Q and arm for 10000 observations. A recognized START_OK loss clears them.");
}
