const NONE: Events = Events {
    stop: false,
    pan_absent: false,
    reset: false,
    failed_stop: false,
    current_off: true,
    quiet_due: false,
    opening_due: false,
    discharge_due: false,
};
const RESET: Events = Events {
    reset: true,
    ..NONE
};
const PRESS: Sense = Sense { key: 3, ..OFF };
const BIAS: Sense = Sense {
    ps2: Closed,
    bias: [Normal; 3],
    ..PRESS
};
const POWER: Sense = Sense {
    br1: Closed,
    bus: Normal,
    ..BIAS
};
const GRANT: Sense = Sense {
    permit: true,
    ..POWER
};
const RUN: Sense = Sense { dis: 0, ..GRANT };

fn start(p: &mut Policy) {
    for (s, phase) in [
        (OFF, Released),
        (PRESS, ClosePs2),
        (
            Sense {
                ps2: Moving,
                ..PRESS
            },
            ClosePs2,
        ),
        (
            Sense {
                bias: [Rising; 3],
                ..BIAS
            },
            BiasRise,
        ),
        (BIAS, CloseBr1),
        (POWER, Ready),
        (GRANT, Grant(3)),
        (RUN, Run),
    ] {
        let d = p.observe(s, NONE);
        assert_eq!(p.phase, phase);
        assert_eq!(d.pwm, phase == Run);
    }
}

fn reset_and_start(p: &mut Policy) {
    assert_eq!(p.hold, Trip);
    assert_eq!(p.observe(OFF, NONE), STOP);
    assert_eq!(p.observe(OFF, RESET), STOP);
    assert_eq!(p.hold, Clear);
    assert_eq!(p.observe(OFF, RESET), STOP);
    assert_eq!(p.observe(PRESS, NONE), STOP);
    start(p);
}

fn prove_service(mut p: Policy) {
    assert_eq!(p.hold, Service);
    for i in 0..2 {
        if i == 1 {
            p = Policy::restore(Some(p.hold));
        }
        for (s, e) in [
            (OFF, NONE),
            (OFF, RESET),
            (OFF, NONE),
            (PRESS, NONE),
            (BIAS, NONE),
            (POWER, NONE),
            (GRANT, NONE),
            (RUN, NONE),
            (
                Sense {
                    observer_power: false,
                    ..OFF
                },
                RESET,
            ),
        ] {
            assert_eq!(p.observe(s, e), STOP);
            assert_eq!(p.hold, Service);
        }
    }
}

fn main() {
    let mut live = Policy::stopped(Clear);
    start(&mut live);
    let normal = Events { stop: true, ..NONE };
    let pan = Events {
        pan_absent: true,
        ..NONE
    };
    let fault = Sense {
        cut_ok: false,
        ..RUN
    };
    for (event, hold) in [(normal, NormalStop), (pan, PanLost)] {
        let mut p = live;
        assert_eq!(p.observe(RUN, event), STOP);
        assert_eq!(p.hold, hold);
        for s in [
            RUN,
            POWER,
            BIAS,
            PRESS,
            Sense {
                permit: true,
                ..OFF
            },
            PRESS,
        ] {
            assert_eq!(p.observe(s, NONE), STOP);
            assert_eq!(p.hold, hold);
        }
        start(&mut p);
        for trip in [
            fault,
            Sense {
                valid: false,
                ..RUN
            },
            Sense { br1: Open, ..RUN },
        ] {
            let mut p = live;
            assert_eq!(p.observe(trip, event), STOP);
            assert_eq!(p.hold, Trip);
        }
    }
    println!(
        "Normal stop and pan loss consume authorization. Six coincident faults took priority."
    );

    let mut unsafe_reset = vec![
        Sense { br1: Closed, ..OFF },
        Sense { ps2: Closed, ..OFF },
        Sense { bus: Rising, ..OFF },
        Sense {
            tank_safe: false,
            ..OFF
        },
        Sense {
            valid: false,
            ..OFF
        },
        Sense {
            observer_power: false,
            ..OFF
        },
        Sense {
            timeout: true,
            ..OFF
        },
        Sense {
            feed_absent: false,
            ..OFF
        },
        Sense {
            permit: true,
            ..OFF
        },
        Sense { dis: 1, ..OFF },
        Sense { raw: 8, ..OFF },
        Sense { pins: 4, ..OFF },
        PRESS,
    ];
    for i in 0..3 {
        let mut s = OFF;
        s.bias[i] = Normal;
        unsafe_reset.push(s);
    }
    for &bad in &unsafe_reset {
        let mut p = live;
        for (s, e) in [
            (fault, RESET),
            (OFF, RESET),
            (OFF, NONE),
            (bad, RESET),
            (OFF, RESET),
            (OFF, RESET),
            (PRESS, NONE),
        ] {
            assert_eq!(p.observe(s, e), STOP);
            assert_eq!(p.hold, Trip);
        }
        reset_and_start(&mut p);
    }
    println!(
        "{} unsafe reset inputs rejected. A held reset cannot clear a trip when proof returns.",
        unsafe_reset.len()
    );

    // A missing or failed stop observation at the relevant deadline is a
    // service fault. Ordinary movement and stored energy before it are not.
    let contacts = Events {
        opening_due: true,
        ..NONE
    };
    let quiet = Events {
        quiet_due: true,
        ..NONE
    };
    let decay = Events {
        discharge_due: true,
        ..NONE
    };
    let mut blocked = 0;
    for a in [Open, Moving, Closed] {
        for b in [Open, Moving, Closed] {
            let s = Sense {
                br1: a,
                ps2: b,
                ..OFF
            };
            let mut p = live;
            assert_eq!(p.observe(RUN, normal), STOP);
            assert_eq!(p.observe(s, contacts), STOP);
            if a == Open && b == Open {
                assert_eq!(p.phase, Released);
            } else {
                prove_service(p);
                blocked += 1;
            }
        }
    }
    println!("Nine observed contact pairs tested. {blocked} incomplete openings at the deadline require service.");
    for (s, e) in [
        (Sense { dis: 0, ..OFF }, quiet),
        (Sense { pins: 1, ..OFF }, quiet),
        (Sense { bus: Normal, ..OFF }, decay),
        (
            Sense {
                bias: [Rising; 3],
                ..OFF
            },
            decay,
        ),
        (
            Sense {
                tank_safe: false,
                ..OFF
            },
            decay,
        ),
        (
            Sense {
                valid: false,
                ..OFF
            },
            contacts,
        ),
        (
            Sense {
                observer_power: false,
                ..OFF
            },
            decay,
        ),
        (
            Sense {
                valid: false,
                ..OFF
            },
            quiet,
        ),
        (
            OFF,
            Events {
                failed_stop: true,
                ..NONE
            },
        ),
    ] {
        let mut p = live;
        assert_eq!(p.observe(RUN, pan), STOP);
        assert_eq!(p.observe(s, e), STOP);
        prove_service(p);
    }
    prove_service(Policy::restore(None));
    reset_and_start(&mut Policy::restore(Some(Clear)));
    println!("Nine other failed-stop cases stayed locked after reset and restoration. Missing retention locks out.");
    let uncertain = Events {
        current_off: false,
        ..NONE
    };
    let mut p = live;
    assert_eq!(p.observe(RUN, normal), STOP);
    assert_eq!(p.observe(OFF, uncertain), STOP);
    assert_eq!(p.observe(PRESS, NONE), STOP);
    assert_eq!(
        p.observe(
            OFF,
            Events {
                quiet_due: true,
                ..uncertain
            }
        ),
        STOP
    );
    prove_service(p);
    let mut p = live;
    assert_eq!(p.observe(RUN, pan), STOP);
    assert_eq!(
        p.observe(
            Sense {
                timeout: true,
                ..OFF
            },
            NONE
        ),
        STOP
    );
    assert_eq!(p.observe(OFF, NONE), STOP);
    assert_eq!(p.observe(PRESS, NONE), STOP);
    assert_eq!(p.hold, Trip);
    assert_eq!(p.observe(OFF, NONE), STOP);
    assert_eq!(
        p.observe(
            OFF,
            Events {
                reset: true,
                ..uncertain
            }
        ),
        STOP
    );
    assert_eq!(p.hold, Trip);
    println!("Independent current-off evidence required. A timeout cannot authorize restart.");
    // Compare a weld reported correctly with the same weld hidden by an open indication.
    let actual = Sense { br1: Closed, ..OFF };
    let blind = Sense {
        br1: Open,
        ..actual
    };
    let mut p = live;
    assert_eq!(p.observe(fault, NONE), STOP);
    let mut visible = p;
    assert_eq!(visible.observe(actual, contacts), STOP);
    prove_service(visible);
    assert_eq!(p.observe(blind, contacts), STOP);
    assert_eq!(p.observe(blind, RESET), STOP);
    assert_eq!(p.observe(blind, NONE), STOP);
    assert!(p.observe(Sense { key: 3, ..blind }, NONE).ps2);
    println!("Negative control: a weld hidden by apparently valid proof still allows a PS2 closure request after reset.");
    println!(
        "Offline policy only. No hardware, time, stored energy or diagnostic coverage proven."
    );
}
