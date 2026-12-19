// Synchronous host co-simulation. Neither side calculates the other side's
// outputs. Time between supervisor events is abstract, not a bus timing proof.
#[test]
fn coupled_host() {
    use std::io::{BufRead, BufReader, Write};
    use std::process::{Command, Stdio};
    let mut process = Command::new(std::env::var_os("J4I_LOOP").unwrap())
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .spawn()
        .unwrap();
    let mut replies = process.stdin.take().unwrap();
    let mut t = Trial::idle();
    let mut grant = false;
    #[cfg(j4j)]
    ctrl::check_export(std::path::Path::new(&std::env::var_os("J4J_CTRL").unwrap()));
    #[cfg(j4j)]
    let mut ctl = ctrl::Controller::default();
    #[cfg(j4j)]
    let mut stuck = None;
    let mut counts = [0u32; 4];
    for msg in BufReader::new(process.stdout.take().unwrap()).lines() {
        let line = msg.unwrap();
        let [event, b' ', gate, b' ', pads] = *line.as_bytes() else {
            panic!("{line}")
        };
        assert!(matches!(gate, b'0' | b'1') && matches!(pads, b'0' | b'1'));
        let permit = gate == b'1';
        grant &= permit;
        match event {
            b'R' => {
                t = Trial::idle();
                grant = false;
                #[cfg(j4j)]
                {
                    ctl = ctrl::Controller::default();
                    stuck = None;
                }
                counts[0] += 1;
            }
            #[cfg(j4j)]
            b'Z' => stuck = Some((57, true)),
            b'S' => (),
            b'G' => {
                assert!(permit);
                grant = true;
            }
            b'P' => {
                assert!(!permit && pads == b'0');
                t.keys(3);
            }
            b'T' => {
                t.tick();
            }
            b'X' => {
                t.forced = Some((132, true));
                t.expire(128);
                counts[1] += 1;
            }
            b'L' => {
                t.keys(0);
                counts[2] += 1;
            }
            b'W' => {
                t.extra.down = 5;
                counts[2] += 1;
            }
            b'a'..=b'f' | b'A'..=b'F' => {
                assert!(t.last.admitted != 0);
                let index = event.to_ascii_lowercase() - b'a';
                t.extra.trip = 1 << index;
                t.extra.blind = 1 << (index + if event.is_ascii_uppercase() { 6 } else { 0 });
                counts[3] += 1;
            }
            _ => panic!("unknown event {line}"),
        }
        let pwm = if pads == b'1' { 9 } else { 0 };
        #[cfg(not(j4j))]
        let (r, readback) = (
            t.command(Input {
                permit,
                grant,
                pwm,
                ..IDLE
            }),
            0,
        );
        #[cfg(j4j)]
        let (r, readback) = {
            // The host supplies the raw RUN request with U20 healthy.
            // Re-evaluate both sides if the command withdraws ARMED.
            t.settle();
            let run = permit;
            let mut wire = ctl.step(t.extra.status, run, true, stuck);
            let mut result = None;
            for _ in 0..4 {
                grant &= wire;
                let seen = t.command(Input {
                    permit: wire,
                    grant,
                    pwm,
                    ..IDLE
                });
                let next = ctl.step(t.extra.status, run, true, stuck);
                if next == wire {
                    result = Some(seen);
                    break;
                }
                wire = next;
            }
            (result.expect("unstable linked model"), u8::from(wire) << 3)
        };
        let mask = readback
            | u8::from(t.extra.status)
            | (u8::from(r.report) << 1)
            | (u8::from(r.admitted != 0) << 2);
        writeln!(replies, "{mask}").unwrap();
        replies.flush().unwrap();
    }
    assert!(process.wait().unwrap().success());
    #[cfg(not(j4j))]
    {
        assert_eq!(counts, [18, 1, 4, 12]);
        println!("18 coupled trials. 12 receiver trips, contact release and watchdog loss blocked locally before the next host tick. Expiry prevented start. Normal stop cleared status. Both late contact losses kept local drive blocked, including one with host PWM on.");
    }
    #[cfg(j4j)]
    {
        assert_eq!(counts, [20, 1, 6, 12]);
        for fault in [(59, true), (60, false)] {
            let mut trial = Trial::armed();
            assert!(trial.extra.status);
            let mut ctl = ctrl::Controller::default();
            ctl.step(false, false, true, None);
            ctl.step(true, false, true, None);
            assert!(ctl.step(true, true, true, None));
            trial.command(Input {
                permit: true,
                ..IDLE
            });
            assert_eq!(trial.command(LIVE).admitted, 9);
            // Hold the controller wire high even after power revokes it.
            assert!(!ctl.step(true, false, true, Some(fault)));
            blocked(trial.command(IDLE));
            assert!(!trial.extra.status);
            assert!(ctl.step(true, true, true, Some(fault)));
            blocked(trial.command(Input {
                permit: true,
                ..IDLE
            }));
            blocked(trial.command(LIVE));
        }
        println!("J4-J coupled trials. 20 starts attempted. Both fourth-transfer withdrawals prevented PWM release. Loss inside the pad callback released MCU pads once and latched off within the same tick. Local admission stayed off on all withdrawals, including U57 stuck high. Two stale restarts through faulty U59 or U60 blocked on power side.");
    }
}
#[cfg(j4j)]
mod ctrl {
    include!("../../j4j/veto.rs");
}
