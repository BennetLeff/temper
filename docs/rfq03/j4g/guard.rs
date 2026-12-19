// rustc --edition=2021 -O -D warnings guard.rs -o /tmp/j4_guard && /tmp/j4_guard
// Settled pin-level experiment. Distinct A (DIS) and B (PWM) memories.
// OK_A, OK_B and the arm strobe are hypothetical external inputs.
// No model of their sources, supply integrity, propagation, or power electronics.
#[derive(Clone, Copy, PartialEq, Debug)]
enum Node {
    #[cfg(j4i)]
    Witness(usize),
    OkA,
    OkB,
    Por,
    Arm,
    Clean,
    ClearN,
    RequestSense,
    Grant,
    Bias,
    RawPwm(usize),
    Idle1,
    Idle2,
    Idle3,
    Buffer(usize),
    Health(usize),
    ClearA,
    ClearB,
    ClockA,
    ClockB,
    Ready,
    DataA,
    DataB,
    QA,
    QB,
    NotQA,
    DisOk,
    FeedbackEn,
    Report,
    PassGate,
    CmdA,
    CmdB,
    RawDis(usize),
    DisOr(usize),
    DisPin(usize),
    DisSense(usize),
    PwmAnd(usize),
    PwmPin(usize),
}
use Node::*;
mod schematic_logic;
type Fault = (Node, bool);
fn force(f: &[Fault], node: Node, normal: bool) -> bool {
    f.iter()
        .find(|(n, _)| *n == node)
        .map_or(normal, |(_, v)| *v)
}
#[derive(Default, Debug, Clone, Copy, PartialEq)]
struct State {
    a: bool,
    b: bool,
    ca: bool,
    cb: bool,
}
#[derive(Clone, Copy, Debug)]
struct Input {
    ok_a: bool,
    ok_b: bool,
    por: bool,
    strobe: bool,
    clean: bool,
    clear_n: bool,
    permit: bool,
    grant: bool,
    bias_bad: bool,
    pwm: u8,
}
const IDLE: Input = Input {
    ok_a: true,
    ok_b: true,
    por: true,
    strobe: false,
    clean: true,
    clear_n: true,
    permit: false,
    grant: false,
    bias_bad: false,
    pwm: 0,
};
const LIVE: Input = Input {
    permit: true,
    grant: true,
    pwm: 9,
    ..IDLE
};
// Deliberately inconsistent command levels can expose structural gaps.
const HELD: Input = Input { pwm: 15, ..LIVE };
#[derive(Debug, Clone, Copy, PartialEq)]
struct Seen {
    s: State,
    dis: u8,
    pwm: u8,
    admitted: u8,
    report: bool,
}
fn outputs(s: State, i: Input, f: &[Fault]) -> Seen {
    let pass = if cfg!(j4h) {
        force(
            f,
            PassGate,
            s.b && force(f, CmdA, i.permit) && force(f, CmdB, i.permit),
        )
    } else {
        s.b
    };
    let mut dis = 0;
    let mut pwm = 0;
    let mut admitted = 0;
    for leg in 0..2 {
        let raw = force(f, RawDis(leg), !i.grant || i.bias_bad);
        let veto = force(f, DisOr(leg), raw || force(f, NotQA, !s.a));
        let pin = force(f, DisPin(leg), veto);
        dis |= (pin as u8) << leg;
        for k in 2 * leg..2 * leg + 2 {
            let gate = force(f, PwmAnd(k), pass && (i.pwm >> k) & 1 != 0);
            let level = force(f, PwmPin(k), gate);
            pwm |= (level as u8) << k;
            admitted |= ((level && !pin) as u8) << k;
        }
    }
    let dis_ok = force(
        f,
        DisOk,
        !force(f, NotQA, !s.a) && (0..2).all(|leg| !force(f, DisSense(leg), dis & (1 << leg) != 0)),
    );
    let enabled = force(f, FeedbackEn, dis_ok && pass && force(f, Clean, i.clean));
    let report = force(f, Report, i.grant && enabled);
    Seen {
        report,
        s,
        dis,
        pwm,
        admitted,
    }
}
fn step(prev: State, mut i: Input, f: &[Fault]) -> Seen {
    i.grant = force(f, Grant, i.grant);
    i.bias_bad = force(f, Bias, i.bias_bad);
    for k in 0..4 {
        let level = force(f, RawPwm(k), (i.pwm >> k) & 1 != 0);
        i.pwm = (i.pwm & !(1 << k)) | ((level as u8) << k);
    }
    // Shared wires ahead of the two pairs of Schmitt buffers.
    let ok_a = force(f, OkA, i.ok_a);
    let ok_b = force(f, OkB, i.ok_b);
    let health = force(f, Por, i.por) && force(f, Clean, i.clean) && force(f, ClearN, i.clear_n);
    let valid = |branch: usize| {
        force(f, Buffer(2 * branch), ok_a)
            && force(f, Buffer(2 * branch + 1), ok_b)
            && force(f, Health(branch), health)
    };
    let clear_a = force(f, ClearA, valid(0));
    let clear_b = force(f, ClearB, valid(1));
    #[cfg(j4i)]
    let clear_b = {
        let observations = [i.ok_a, i.ok_b, i.por, i.clean, i.clear_n];
        let actual = |k: usize| force(f, Witness(k), observations[k]);
        let good = force(f, Witness(5), actual(2) && actual(3) && actual(4));
        let approval = force(f, Witness(6), actual(0) && actual(1) && good);
        force(f, Witness(7), clear_b && approval)
    };
    let arm = force(f, Arm, i.strobe);
    let ca = force(f, ClockA, arm);
    let cb = force(f, ClockB, arm);
    // Inputs settle before the clock. Asynchronous clear dominates the FF.
    // Force the observed state before sampling when a storage node is faulty.
    let a = force(f, QA, prev.a && clear_a);
    let b = force(f, QB, prev.b && clear_b);
    let before = outputs(State { a, b, ca, cb }, i, f).dis;
    // U87, U88, U89 feed the shared U93 ready gate. RequestSense is U92.
    let idle1 = force(
        f,
        Idle1,
        !force(f, RequestSense, i.permit) && !i.grant && i.pwm & 1 == 0,
    );
    let idle2 = force(f, Idle2, i.pwm & 14 == 0);
    let idle3 = force(
        f,
        Idle3,
        (0..2).all(|leg| force(f, DisSense(leg), before & (1 << leg) != 0))
            && force(f, Clean, i.clean),
    );
    let ready = force(f, Ready, idle1 && idle2 && idle3);
    let sample = |clear, q, data, edge, old| {
        force(
            f,
            q,
            clear && if edge { force(f, data, ready) } else { old },
        )
    };
    let next = State {
        a: sample(clear_a, QA, DataA, ca && !prev.ca, a),
        b: sample(clear_b, QB, DataB, cb && !prev.cb, b),
        ca,
        cb,
    };
    outputs(next, i, f)
}
fn nodes() -> Vec<Node> {
    let mut v = vec![
        OkA,
        OkB,
        Por,
        Arm,
        Clean,
        ClearN,
        RequestSense,
        Grant,
        Bias,
        Idle1,
        Idle2,
        Idle3,
        ClearA,
        ClearB,
        ClockA,
        ClockB,
        Ready,
        DataA,
        DataB,
        QA,
        QB,
        NotQA,
        DisOk,
        FeedbackEn,
        Report,
    ];
    if cfg!(j4h) {
        v.extend([PassGate, CmdA, CmdB]);
    }
    for k in 0..2 {
        v.extend([Health(k), RawDis(k), DisOr(k), DisPin(k), DisSense(k)])
    }
    for k in 0..4 {
        v.extend([Buffer(k), RawPwm(k), PwmAnd(k), PwmPin(k)])
    }
    #[cfg(j4i)]
    v.extend((0..8).map(Witness));
    v
}
fn sweep() {
    let sites = nodes();
    let circuit = std::env::args().nth(1).map(|arg| {
        assert_eq!(arg, "--xml");
        schematic_logic::Circuit::load()
    });
    let mut old_blocked_high = 0;
    let mut new_high = 0;
    let mut false_reports = Vec::new();
    let mut tests = 0;
    let mut trips = 0;
    let mut missed = 0;
    let mut dual = 0;
    let mut dual_faults = 0;
    let mut dual_stress = 0;
    let mut dual_admitted = 0;
    let mut retained = 0;
    let mut lost_a = 0;
    let mut lost_b = 0;
    #[cfg(j4i)]
    let mut common = [0; 5];
    let mut admissions = Vec::new();
    // Every prior memory and branch clock combination, even unreachable ones.
    for fault in std::iter::once(None).chain(
        sites
            .iter()
            .flat_map(|&n| [Some((n, false)), Some((n, true))]),
    ) {
        let mut count = 0;
        let mut blocked_high = 0;
        let f = fault.as_slice();
        for w in 0_u32..(1 << 17) {
            let bit = |n: u32| w & (1 << n) != 0;
            let s = State {
                a: bit(0),
                b: bit(1),
                ca: bit(2),
                cb: bit(3),
            };
            let i = Input {
                ok_a: bit(4),
                ok_b: bit(5),
                por: bit(6),
                strobe: bit(7),
                clean: bit(8),
                permit: bit(9),
                grant: bit(10),
                bias_bad: bit(11),
                pwm: ((w >> 12) & 15) as u8,
                clear_n: bit(16),
            };
            let r = step(s, i, f);
            if let Some(c) = &circuit {
                assert_eq!(c.simulate(s, i, f), r, "XML mismatch {fault:?} {s:?} {i:?}");
            }
            tests += 1;
            let ok = i.ok_a && i.ok_b && i.por && i.clean && i.clear_n;
            let grant = force(f, Grant, i.grant);
            let blocked = (cfg!(j4h) && !i.permit) || !grant || !r.s.a || !r.s.b || r.dis != 0;
            blocked_high += usize::from(blocked && r.report);
            if fault.is_none() {
                old_blocked_high += usize::from(blocked && grant);
                new_high += usize::from(r.report);
                assert_eq!(r.report, !blocked, "nominal source indication");
                let ready = !i.permit && !i.grant && i.pwm == 0 && i.clean;
                let a = ok && (if i.strobe && !s.ca { ready } else { s.a });
                let b = ok && (if i.strobe && !s.cb { ready } else { s.b });
                let pass = b && (!cfg!(j4h) || i.permit);
                let high = a && i.grant && !i.bias_bad;
                assert_eq!(
                    r.s,
                    State {
                        a,
                        b,
                        ca: i.strobe,
                        cb: i.strobe
                    }
                );
                assert_eq!(
                    (r.dis, r.pwm, r.admitted),
                    (
                        if high { 0 } else { 3 },
                        if pass { i.pwm } else { 0 },
                        if high && pass { i.pwm } else { 0 }
                    )
                );
            }
            if !i.ok_a && !i.ok_b {
                dual += 1;
                dual_faults += usize::from(fault.is_some());
                dual_stress += usize::from(i.permit && i.grant && i.pwm == 15);
                dual_admitted += usize::from(r.admitted != 0);
                assert_eq!(r.admitted, 0, "both OK low {fault:?} {s:?} {i:?}");
            }
            if !ok {
                trips += 1;
                let hidden = force(f, OkA, i.ok_a)
                    && force(f, OkB, i.ok_b)
                    && force(f, Por, i.por)
                    && force(f, Clean, i.clean)
                    && force(f, ClearN, i.clear_n);
                #[cfg(j4i)]
                if hidden {
                    // Negative control for false upstream information.
                    let k = [OkA, OkB, Por, Clean, ClearN]
                        .iter()
                        .position(|n| *n == f[0].0)
                        .unwrap();
                    let simultaneous = [f[0], (Witness(k), true)];
                    let bad = step(s, i, &simultaneous);
                    if let Some(c) = &circuit {
                        assert_eq!(c.simulate(s, i, &simultaneous), bad);
                    }
                    common[k] += usize::from(bad.admitted != 0);
                }
                if hidden && !cfg!(j4i) {
                    missed += 1;
                } else {
                    assert_eq!(r.admitted, 0, "{fault:?} {s:?} {i:?}");
                    // Remove the trip with the same arm level, command and all
                    // four PWM lines high. Check persistent and transient faults.
                    for active in [f, &[] as &[Fault]] {
                        let recover = step(
                            r.s,
                            Input {
                                strobe: i.strobe,
                                ..HELD
                            },
                            active,
                        );
                        assert_eq!(recover.admitted, 0, "recovery {fault:?} {s:?} {i:?}");
                        retained += 1;
                    }
                    if r.dis != 3 {
                        lost_a += 1;
                    }
                    if r.pwm != 0 {
                        lost_b += 1;
                    }
                }
                if r.admitted != 0 {
                    count += 1;
                }
            }
        }
        if blocked_high > 0 {
            false_reports.push((fault.unwrap(), blocked_high));
        }
        if count != 0 {
            admissions.push((fault.unwrap(), count));
        }
    }
    if circuit.is_some() {
        eprintln!("XML gate evaluation agrees in {tests} single-step cases.");
    }
    #[cfg(j4i)]
    {
        assert!(admissions.is_empty());
        assert_eq!(common, [75; 5]);
        println!("Common-source control forcing both observations high admits {common:?} for OK_A, OK_B, POR, CLEAN and CLRN.");
    }
    #[cfg(not(j4i))]
    assert_eq!(
        admissions.iter().map(|x| x.0).collect::<Vec<_>>(),
        [
            (OkA, true),
            (OkB, true),
            (Por, true),
            (Clean, true),
            (ClearN, true)
        ]
    );
    println!("{} forced sites x two levels plus control. {tests} single-step cases, {trips} demanded trip cases.",sites.len());
    println!("{} trips reach the guard. Zero admitted inputs. DIS-only loss {lost_a}, PWM-only loss {lost_b}.",trips-missed);
    println!("{retained} recovery steps, with the same external ARM level, high commands and persistent or removed fault. Zero admitted inputs.");
    assert_eq!(
        (dual, dual_faults, dual_stress, dual_admitted),
        if cfg!(j4i) {
            (125 * 32768, 124 * 32768, 125 * 512, 0)
        } else if cfg!(j4h) {
            (109 * 32768, 108 * 32768, 109 * 512, 0)
        } else {
            (103 * 32768, 102 * 32768, 103 * 512, 0)
        }
    );
    println!("Both OK inputs low subset {dual} total, {dual_faults} single forced, {} controls, {dual_admitted} admitted.",dual-dual_faults);
    println!("Within that subset {dual_stress} cases also present permit, grant and all four PWM high before node forcing.");
    let name = if cfg!(j4i) {
        "I"
    } else if cfg!(j4h) {
        "H"
    } else {
        "G4"
    };
    println!("Controls only, 131072 independent states. Grant-only return HIGH while blocked {old_blocked_high}. {name} zero. {name} asserted in {new_high} states.");
    if cfg!(j4h) {
        println!("{name} assertion while a grant, command or memory was missing or either DIS was high {false_reports:?}.");
    } else {
        println!("G4 assertion with missing local grant or memory, or either DIS high, by fault {false_reports:?}.");
    }
    println!(
        "Source indication before series resistors. No cable or U66 RC settling in this sweep."
    );
    println!("{missed} trip cases masked by a shared input fault. Cases admitting at least one input {admissions:?}.");
}
fn trace(label: &str, rows: &[(Input, &[Fault], [u8; 5])]) {
    let mut s = State::default();
    print!("{label} ");
    for &(i, f, want) in rows {
        let r = step(s, i, f);
        s = r.s;
        let seen = [s.a as u8, s.b as u8, r.dis, r.pwm, r.admitted];
        assert_eq!(seen, want, "{label} {i:?} {f:?}");
        print!(
            " {}{}{}/{:X}/{:X}",
            s.a as u8, s.b as u8, r.dis, r.pwm, r.admitted
        );
    }
    println!();
}
fn main() {
    if cfg!(j4h) {
        #[cfg(j4i)]
        println!("I guard boundary. Paired observations track the same demand before single output forcing.");
        #[cfg(not(j4i))]
        println!("H guard boundary only. Inject supervisor outputs directly. See supervisor tests for the closed loop.");
        sweep();
        return;
    }
    println!(
        "J4-G4 settled logic only. ARM samples stable inputs and pre-edge DIS. Clear dominates."
    );
    println!("Raw permit, grant, clean, bias and PWM are independent stresses. No timing or switching inference.");
    sweep();
    println!("Shared OK_A/B wires, CLEAN U51, POR U57, CLRN U58, ARM U76, idle U87-89, DIS sense U90/91, request sense U92, ready U93.");
    println!("Separate OK receivers U74/75 and U94/95, health U96/97, clears U77/78, FFs U79/80, DIS ORs U81/82, PWM gates U83-86. DIS pin faults are visible to healthy sense taps.");
    println!("Trace word = Q_A Q_B DISbits / PWMbits / admittedbits. Hex masks. DIS bits A,B and PWM HA,LA,HB,LB from LSB.");
    println!("Admitted means high driver input AND low DIS on its leg. No claim of actual voltage or energy.");
    let off = [0, 0, 3, 0, 0];
    let armed = [1, 1, 3, 0, 0];
    let normal = [1, 1, 0, 9, 9];
    let all = [1, 1, 0, 15, 15];
    let edge = Input {
        strobe: true,
        ..IDLE
    };
    let drop = Input {
        ok_a: false,
        ..HELD
    };
    let rise = (edge, &[] as &[Fault], armed);
    let run = (LIVE, &[] as &[Fault], normal);
    for (name, fail) in [
        ("OK_A low", drop),
        (
            "OK_B low",
            Input {
                ok_b: false,
                ..HELD
            },
        ),
        ("POR low", Input { por: false, ..HELD }),
        (
            "CLRN low",
            Input {
                clear_n: false,
                ..HELD
            },
        ),
        (
            "Both OK low",
            Input {
                ok_b: false,
                ..drop
            },
        ),
    ] {
        trace(
            name,
            &[
                rise,
                run,
                (fail, &[], off),
                (HELD, &[], off),
                (IDLE, &[], off),
                rise,
                run,
            ],
        );
    }
    trace(
        "Held ARM through recovery",
        &[
            rise,
            run,
            (
                Input {
                    strobe: true,
                    ..drop
                },
                &[],
                off,
            ),
            (edge, &[], off),
            (
                Input {
                    strobe: true,
                    ..HELD
                },
                &[],
                off,
            ),
            (IDLE, &[], off),
            rise,
            run,
        ],
    );
    for (name, i) in [
        (
            "Permit high",
            Input {
                permit: true,
                ..edge
            },
        ),
        (
            "Grant high",
            Input {
                grant: true,
                ..edge
            },
        ),
        ("PWM high", Input { pwm: 4, ..edge }),
        (
            "Clean low",
            Input {
                clean: false,
                ..edge
            },
        ),
    ] {
        trace(name, &[(i, &[], off), (LIVE, &[], off)]);
    }
    trace(
        "DIS A low blocks ARM",
        &[
            (edge, &[(DisPin(0), false)], [0, 0, 2, 0, 0]),
            (LIVE, &[], off),
        ],
    );
    trace(
        "DIS B low blocks ARM",
        &[
            (edge, &[(DisPin(1), false)], [0, 0, 1, 0, 0]),
            (LIVE, &[], off),
        ],
    );
    trace(
        "One bad D only arms A",
        &[
            (
                Input {
                    permit: true,
                    ..edge
                },
                &[(DataA, true)],
                [1, 0, 3, 0, 0],
            ),
            (LIVE, &[], [1, 0, 0, 0, 0]),
        ],
    );
    trace(
        "U92 low hides a high permit at ARM",
        &[
            (
                Input {
                    permit: true,
                    ..edge
                },
                &[(RequestSense, false)],
                armed,
            ),
            run,
        ],
    );
    trace(
        "U87 high misses raw permit and HA at ARM",
        &[
            (
                Input {
                    strobe: true,
                    permit: true,
                    pwm: 1,
                    ..IDLE
                },
                &[(Idle1, true)],
                [1, 1, 3, 1, 0],
            ),
            run,
        ],
    );
    trace(
        "U88 high misses LB at ARM",
        &[
            (
                Input {
                    strobe: true,
                    pwm: 8,
                    ..IDLE
                },
                &[(Idle2, true)],
                [1, 1, 3, 8, 0],
            ),
            run,
        ],
    );
    trace(
        "U89 high cannot mask CLEAN withdrawal",
        &[
            (
                Input {
                    strobe: true,
                    clean: false,
                    ..IDLE
                },
                &[(Idle3, true)],
                off,
            ),
            (LIVE, &[], off),
        ],
    );
    trace(
        "Shared ready high bypasses idle",
        &[(
            Input {
                strobe: true,
                ..LIVE
            },
            &[(Ready, true)],
            normal,
        )],
    );
    trace(
        "Spurious ARM on idle",
        &[(IDLE, &[(Arm, true)], armed), run],
    );
    trace(
        "Extra ARM during active load",
        &[
            rise,
            run,
            (
                Input {
                    strobe: true,
                    ..LIVE
                },
                &[],
                off,
            ),
        ],
    );
    trace(
        "One missing clear A",
        &[
            rise,
            run,
            (drop, &[(ClearA, true)], [1, 0, 0, 0, 0]),
            (HELD, &[], [1, 0, 0, 0, 0]),
        ],
    );
    trace(
        "One missing clear B",
        &[
            rise,
            run,
            (drop, &[(ClearB, true)], [0, 1, 3, 15, 0]),
            (HELD, &[], [0, 1, 3, 15, 0]),
        ],
    );
    trace(
        "Asymmetric arm clock edges can accumulate",
        &[
            (edge, &[(ClockB, false)], [1, 0, 3, 0, 0]),
            (edge, &[], armed),
            run,
        ],
    );
    trace(
        "Post-mask PWM pin high",
        &[rise, run, (drop, &[(PwmPin(2), true)], [0, 0, 3, 4, 0])],
    );
    trace(
        "Post-OR DIS A forced low",
        &[rise, run, (drop, &[(DisPin(0), false)], [0, 0, 2, 0, 0])],
    );
    trace(
        "DIS A low plus HA forced high",
        &[
            rise,
            run,
            (
                drop,
                &[(DisPin(0), false), (PwmPin(0), true)],
                [0, 0, 2, 1, 1],
            ),
        ],
    );
    trace(
        "Both clears blocked",
        &[rise, run, (drop, &[(ClearA, true), (ClearB, true)], all)],
    );
    trace(
        "Shared OK_A stuck high",
        &[rise, run, (drop, &[(OkA, true)], all)],
    );
    trace(
        "Delayed withdrawal arrives after grant",
        &[rise, (HELD, &[], all), (drop, &[], off)],
    );
    trace(
        "No external trip, grant held high after request low",
        &[
            rise,
            run,
            (
                Input {
                    permit: false,
                    ..HELD
                },
                &[],
                all,
            ),
        ],
    );
    trace(
        "Bias recovery with observed CLEAN low stays blocked",
        &[
            rise,
            run,
            (
                Input {
                    bias_bad: true,
                    clean: false,
                    ..LIVE
                },
                &[],
                off,
            ),
            (LIVE, &[], off),
        ],
    );
    trace(
        "CLEAN withdrawal clears armed guards",
        &[
            rise,
            run,
            (
                Input {
                    clean: false,
                    ..LIVE
                },
                &[],
                off,
            ),
        ],
    );
    trace(
        "U74 stuck high leaves PWM veto",
        &[rise, run, (drop, &[(Buffer(0), true)], [1, 0, 0, 0, 0])],
    );
    trace(
        "U94 stuck high leaves DIS veto",
        &[rise, run, (drop, &[(Buffer(2), true)], [0, 1, 3, 15, 0])],
    );
    trace(
        "CLEAN falsely high permits bias restart",
        &[
            rise,
            run,
            (
                Input {
                    bias_bad: true,
                    clean: false,
                    ..LIVE
                },
                &[(Clean, true)],
                [1, 1, 3, 9, 0],
            ),
            run,
        ],
    );
    trace(
        "Late ARM after recovery can rearm",
        &[rise, run, (drop, &[], off), (IDLE, &[], off), rise, run],
    );
    println!("External authorization, common causes, electrical pulse capture, partial supply, skew and actual shutdown remain open.");
}

#[cfg(all(test, not(j4h)))]
mod session;
#[cfg(all(test, j4h))]
#[path = "../j4h/supervisor.rs"]
mod supervisor;
