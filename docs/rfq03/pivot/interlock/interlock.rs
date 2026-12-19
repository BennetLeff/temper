include!("model.rs");

fn reject(mut phase: Phase, fault: Sense) {
    assert_eq!(phase.observe(fault), STOP, "trip from {phase:?}");
    assert_eq!(phase, Locked);
    // A restored controller or a still-held key cannot resume the interrupted cycle.
    for s in [
        Sense { key: 3, ..OFF },
        Sense {
            key: 3,
            permit: true,
            ..OFF
        },
    ] {
        assert_eq!(phase.observe(s), STOP);
    }
}

fn main() {
    let press = Sense { key: 3, ..OFF };
    let bias = Sense {
        ps2: Closed,
        bias: [Normal; 3],
        ..press
    };
    let powered = Sense {
        br1: Closed,
        bus: Normal,
        ..bias
    };
    let grant = Sense {
        permit: true,
        ..powered
    };
    let running = Sense { dis: 0, ..grant };
    let steps = [
        (OFF, Released),
        (press, ClosePs2),
        (
            Sense {
                ps2: Moving,
                ..press
            },
            ClosePs2,
        ),
        (
            Sense {
                ps2: Closed,
                bias: [Rising; 3],
                ..press
            },
            BiasRise,
        ),
        (bias, CloseBr1),
        (
            Sense {
                br1: Moving,
                ..bias
            },
            CloseBr1,
        ),
        (
            Sense {
                br1: Closed,
                bus: Rising,
                ..bias
            },
            BusRise,
        ),
        (powered, Ready),
        (grant, Grant(3)),
        (running, Run),
        (
            Sense {
                raw: 9,
                pins: 9,
                tank_safe: false,
                ..running
            },
            Run,
        ),
    ];
    let mut phase = Locked;
    let mut stops = 0;
    for (s, target) in steps {
        for f in [
            Sense {
                observer_power: false,
                ..s
            },
            Sense { valid: false, ..s },
            Sense {
                fast_ok: false,
                ..s
            },
            Sense { cut_ok: false, ..s },
            Sense {
                watchdog_ok: false,
                ..s
            },
            Sense { timeout: true, ..s },
            Sense {
                feed_absent: false,
                ..s
            },
            Sense {
                waveform_ok: false,
                ..s
            },
        ] {
            reject(phase, f);
            stops += 1;
        }
        if !matches!(phase, Ready | Grant(_) | Run) {
            reject(phase, Sense { permit: true, ..s });
        }
        let d = phase.observe(s);
        assert_eq!(phase, target);
        assert_eq!(d.ps2, target != Released);
        assert_eq!(
            d.br1,
            matches!(target, CloseBr1 | BusRise | Ready | Grant(_) | Run)
        );
        assert_eq!(d.window, matches!(target, Ready | Grant(_) | Run));
        assert_eq!(d.dis, !matches!(target, Grant(_) | Run));
        assert_eq!(d.pwm, target == Run);
    }
    println!(
        "Ordered start passed. {stops} trip injections across {} event positions.",
        steps.len()
    );
    for pole in [1, 2] {
        let mut p = Released;
        assert_eq!(p.observe(Sense { key: pole, ..OFF }), STOP);
        assert_eq!(p, First(pole));
        reject(
            p,
            Sense {
                key: 3 ^ pole,
                ..OFF
            },
        );
        reject(p, OFF);
        assert!(p.observe(press).ps2);
    }
    reject(Locked, press);
    reject(
        Released,
        Sense {
            permit: true,
            ..press
        },
    );
    reject(BiasRise, press);
    reject(BusRise, bias);
    reject(
        ClosePs2,
        Sense {
            ps2: Moving,
            bias: [Rising; 3],
            ..press
        },
    );
    reject(
        CloseBr1,
        Sense {
            bus: Rising,
            ..bias
        },
    );
    for p in [Ready, Grant(3), Run] {
        let s = match p {
            Ready => powered,
            Grant(_) => grant,
            _ => running,
        };
        for key in 0..3 {
            reject(p, Sense { key, ..s });
        }
        for position in [Moving, Open] {
            reject(p, Sense { ps2: position, ..s });
            reject(p, Sense { br1: position, ..s });
        }
        reject(p, Sense { bus: Rising, ..s });
        for i in 0..3 {
            let mut f = s;
            f.bias[i] = Safe;
            reject(p, f);
        }
        if p != Ready {
            reject(p, Sense { permit: false, ..s });
        }
    }
    for mask in 1..16 {
        for (p, s) in [(Ready, grant), (Grant(3), running)] {
            reject(p, Sense { raw: mask, ..s });
            reject(p, Sense { pins: mask, ..s });
        }
    }
    for dis in 1..4 {
        let mut p = Grant(3);
        let f = Sense { dis, ..running };
        assert!(!p.observe(f).pwm);
        reject(p, Sense { timeout: true, ..f });
        if dis != 3 {
            reject(p, grant);
        }
        reject(Run, f);
    }
    println!("Both contact orders, stale commands, proof losses and 60 raw or final high startup cases refused or sequenced as required.");

    let mut hazards = vec![
        Sense { ps2: Closed, ..OFF },
        Sense { br1: Closed, ..OFF },
        Sense { bus: Rising, ..OFF },
        Sense {
            tank_safe: false,
            ..OFF
        },
        Sense {
            feed_absent: false,
            ..OFF
        },
    ];
    for i in 0..3 {
        let mut f = OFF;
        f.bias[i] = Rising;
        hazards.push(f);
    }
    for hazard in hazards {
        let mut p = Run;
        assert_eq!(
            p.observe(Sense {
                cut_ok: false,
                ..running
            }),
            STOP
        );
        assert_eq!(p.observe(hazard), STOP);
        assert_eq!(p, Locked);
        assert_eq!(p.observe(press), STOP);
        assert_eq!(p.observe(OFF), STOP);
        assert!(p.observe(press).ps2);
    }
    println!("Two welded contacts, residual bus, tank and three bias rails, and external feed prevent rearm while visible.");
    // Hold the physical fault constant and change only what the observers report.
    let fault = Sense {
        fast_ok: false,
        cut_ok: false,
        ..running
    };
    let mut escapes = 0;
    for blind in 0..4 {
        let seen = Sense {
            fast_ok: blind & 1 != 0,
            cut_ok: blind & 2 != 0,
            ..fault
        };
        let mut p = Run;
        let d = p.observe(seen);
        if blind == 3 {
            assert!(d.pwm && d.br1 && d.ps2);
            escapes += 1;
        } else {
            assert_eq!(d, STOP);
        }
    }
    let weld = Sense { br1: Closed, ..OFF };
    let mut q = Locked;
    for key in [0, 3] {
        let hidden = Sense {
            br1: Open,
            key,
            ..weld
        };
        assert_eq!(q.observe(hidden).ps2, key == 3);
    }
    // If no independent waveform monitor reports a late stuck high, Run persists.
    let late = Sense {
        pins: 1,
        waveform_ok: false,
        ..running
    };
    reject(Run, late);
    let mut p = Run;
    assert!(
        p.observe(Sense {
            waveform_ok: true,
            ..late
        })
        .pwm
    );
    println!("{escapes} of 4 trip masking patterns escapes. Hidden weld allows PS2 demand. Hidden late high leaves PWM enabled.");
    println!("Contract only. No physical interruption or time bound proven.");
}
