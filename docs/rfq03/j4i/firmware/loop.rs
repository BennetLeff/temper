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
                counts[0] += 1;
            }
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
        let r = t.command(Input {
            permit,
            grant,
            pwm: if pads == b'1' { 9 } else { 0 },
            ..IDLE
        });
        let mask =
            u8::from(t.extra.status) | (u8::from(r.report) << 1) | (u8::from(r.admitted != 0) << 2);
        writeln!(replies, "{mask}").unwrap();
        replies.flush().unwrap();
    }
    assert!(process.wait().unwrap().success());
    assert_eq!(counts, [18, 1, 4, 12]);
    println!("18 coupled trials. 12 receiver trips, contact release and watchdog loss blocked locally before the next host tick. Expiry prevented start. Normal stop cleared status. Both late contact losses kept local drive blocked, including one with host PWM on.");
}
