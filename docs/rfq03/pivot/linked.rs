// Connect the event contract to the exported circuit, with the observed DIS
// and driver-input nets fed back on the following event. Contact and energy
// proofs remain explicit stimuli. No transient or elapsed-time inference.
use super::{Circuit, Inputs, Memory, ON};
include!("interlock/model.rs");

pub(super) fn check(c: &Circuit<'_>) {
    let press = Sense { key: 3, ..OFF };
    let rising = Sense {
        ps2: Moving,
        ..press
    };
    let bias = Sense {
        ps2: Closed,
        bias: [Normal; 3],
        ..press
    };
    let power = Sense {
        br1: Closed,
        bus: Normal,
        ..bias
    };
    let grant = Sense {
        permit: true,
        ..power
    };
    let mut state = Locked;
    let mut m = Memory::default();
    let mut seen = c.step(&mut m, Inputs::default());
    for (mut s, goal) in [
        (OFF, Released),
        (press, ClosePs2),
        (rising, ClosePs2),
        (
            Sense {
                bias: [Rising; 3],
                ..bias
            },
            BiasRise,
        ),
        (bias, CloseBr1),
        (
            Sense {
                bus: Rising,
                ..power
            },
            BusRise,
        ),
        (power, Ready),
        (grant, Grant(3)),
        (grant, Run),
    ] {
        s.dis = seen.dis;
        s.pins = seen.pins;
        let d = state.observe(s);
        assert_eq!(state, goal);
        seen = c.step(
            &mut m,
            Inputs {
                permit: s.permit,
                window: d.window,
                ..Inputs::default()
            },
        );
        assert_eq!(seen.dis, if d.dis { 3 } else { 0 });
        assert_eq!(seen.pins, 0);
    }
    assert!(seen.report);
    // A seen PERMIT high during a closed window must not be a fresh edge.
    let mut stale = Memory::default();
    c.step(
        &mut stale,
        Inputs {
            window: false,
            ..ON
        },
    )
    .blocked();
    c.step(&mut stale, ON).blocked();
    // Withdraw at B with the command still present, even if a single local
    // gate output is forced at that boundary. A false report is a separate fault.
    let (mut total, mut false_grants) = (0, 0);
    for raw in 0..16 {
        let mut run = m;
        let on = c.step(&mut run, Inputs { raw, ..ON });
        assert_eq!(on.exposed, raw);
        let s = Sense {
            raw,
            pins: on.pins,
            dis: on.dis,
            ..grant
        };
        let mut phase = state;
        assert!(phase.observe(s).pwm);
        let drop = phase.observe(Sense { cut_ok: false, ..s });
        assert_eq!(drop, STOP);
        for u in [22, 23].into_iter().chain(51..=69) {
            for stuck in [false, true] {
                let mut now = run;
                let r = c.step(
                    &mut now,
                    Inputs {
                        raw,
                        window: drop.window,
                        fault: Some((u, stuck)),
                        ..ON
                    },
                );
                assert_eq!(r.exposed, 0, "U{u}={stuck}, raw={raw}");
                false_grants += usize::from(r.report);
                total += 1;
            }
        }
    }
    assert_eq!((total, false_grants), (672, 32));
    println!("Linked J11 start and stale rejection passed. Window withdrawn in {total} gate-force cases, zero exposed, {false_grants} false reports.");
    // Negative control. A stuck healthy window wire defeats that withdrawal
    // despite the state machine reaching Locked and commanding both cuts open.
    let mut b = state;
    assert_eq!(
        b.observe(Sense {
            cut_ok: false,
            dis: 0,
            ..grant
        }),
        STOP
    );
    let r = c.step(&mut m, Inputs { raw: 9, ..ON });
    assert_eq!(r.exposed, 9);
    println!("Window stuck high with PERMIT held still exposes pattern 9 after a stop demand.");
}
