// XSPICE observations only. Simulate in a private temporary directory.
#[allow(dead_code)]
#[path = "../pairvote/circuit.rs"]
mod circuit;
use circuit::{Bypass, Model};
use std::{fs, process::Command};

const END: f64 = 6600.;
const CROSS: f64 = 1.5;
const EPS: f64 = 0.12;

fn stages(n: usize, mode: Bypass) -> String {
    let mut model = circuit::deck(1, Model::Sample, mode);
    for (lane, id) in [("a", "A"), ("b", "B")] {
        let marker =
            format!("aReady{id} first_{lane} tick_{lane} NULL hold_{lane} ready_{lane} NULL mem");
        assert_eq!(model.matches(&marker).count(), 1);
        let mut blocks = String::new();
        let mut input = format!("first_{lane}");
        for i in 2..n {
            blocks += &format!(
                "aExtra{id}{i} {input} tick_{lane} NULL hold_{lane} stage{lane}{i} NULL mem\n"
            );
            input = format!("stage{lane}{i}");
        }
        blocks += &marker.replace(&format!("first_{lane}"), &input);
        model = model.replace(&marker, &blocks);
    }
    model
}

#[derive(Default, Debug)]
struct Signal {
    last: f64,
    high: f64,
    edges: Vec<f64>,
}

fn run(model: &str, step: f64, arrival: Option<f64>) -> [Signal; 2] {
    let guard = match arrival {
        Some(t) => format!("PWL(0 3 {:.6}n 3 {:.6}n 0)", t - 0.05, t + 0.05),
        None => "3".into(),
    };
    let deck = format!(
        "Grant-relative interruption
Vcc cc 0 3
Vreq request 0 3
Vpermit permit 0 PWL(0 0 1000n 0 1000.1n 3)
Vls ls 0 0
Vha ha 0 0
Vhb hb 0 0
Viso iso 0 0
Vpos pos 0 0
Vneg neg 0 0
Vva valid_a 0 3
Vvb valid_b 0 {guard}
Vgoa go_a 0 PWL(0 0 3000n 0 3000.1n 3 4000n 3 4000.1n 0)
Vgob go_b 0 PWL(0 0 3000n 0 3000.1n 3 4000n 3 4000.1n 0)
{model}
.options reltol=1e-6
.control
set wr_singlescale
set numdgt=12
tran {step}n {END}n 0 {step}n
wrdata values v(allow1) v(allow2) v(valid_b)
quit
.endc
.end
"
    );
    fs::write("test.cir", deck).unwrap();
    let output = Command::new("ngspice")
        .args(["-n", "-b", "test.cir"])
        .output()
        .unwrap();
    let stdout = String::from_utf8(output.stdout).unwrap();
    assert!(
        output.status.success()
            && output.stderr.is_empty()
            && !stdout.to_lowercase().contains("error"),
        "{stdout} {}",
        String::from_utf8_lossy(&output.stderr)
    );
    let data = fs::read_to_string("values").unwrap();
    fs::remove_file("values").unwrap();
    let mut seen = [Signal::default(), Signal::default(), Signal::default()];
    let mut prev = [0., 0., 3.];
    let mut last = 0.;
    for (row, line) in data.lines().enumerate() {
        let mut fields = line.split_whitespace().map(|s| s.parse::<f64>().unwrap());
        let now = fields.next().unwrap() * 1e9;
        assert!(if row == 0 {
            now.abs() < 1e-8
        } else {
            now >= last && now - last <= step + 1e-5
        });
        for i in 0..3 {
            let value = fields.next().unwrap();
            assert!((-0.01..=3.01).contains(&value));
            if row == 0 {
                assert!((prev[i] - value).abs() < 0.01);
            }
            let sig = &mut seen[i];
            sig.last = value;
            sig.high = sig.high.max(value);
            if (prev[i] < CROSS) != (value < CROSS) {
                sig.edges
                    .push(last + (now - last) * (CROSS - prev[i]) / (value - prev[i]));
            }
            prev[i] = value;
        }
        assert!(fields.next().is_none());
        last = now;
    }
    assert!((last - END).abs() < 1e-5);
    let [leg1, leg2, guard] = seen;
    match arrival {
        Some(t) => {
            assert!(
                guard.edges.len() == 1 && (guard.edges[0] - t).abs() < 1e-4 && guard.last < 0.01
            )
        }
        None => assert!(guard.edges.is_empty() && guard.last > 2.99),
    }
    [leg1, leg2]
}

fn main() {
    let step = match std::env::args().nth(1).as_deref() {
        Some("coarse") => 1.,
        Some("fine") => 0.25,
        _ => panic!("choose a step"),
    };
    println!("edges\tbypass\tgrant1_ns\tgrant2_ns\tdelay_ns\twidth1_ns\twidth2_ns");
    for n in [2, 6] {
        for mode in [Bypass::None, Bypass::Dis, Bypass::Mask] {
            let model = stages(n, mode);
            let healthy = run(&model, step, None);
            let grants = healthy.map(|s| {
                assert!(
                    s.edges.len() == 1 && s.last > 2.99,
                    "healthy {n} {mode:?} {s:?}"
                );
                s.edges[0]
            });
            assert!((grants[0] - grants[1]).abs() < 1e-4);
            let grant = grants[0];
            // First eligible ticks are at 3045 and 3237 ns. Verify the chosen cascade.
            let tick = if mode == Bypass::Mask {
                3045 + (n - 1) * 250
            } else {
                3237 + (n - 1) * 263
            };
            assert!(
                (grant - tick as f64 - 8.55).abs() < EPS,
                "unexpected healthy edge {grant}"
            );
            for d in [0, 250, 490, 497, 500, 510, 750, 900, 1100, 1300] {
                let arrival = grant - 500. + f64::from(d);
                let observed = run(&model, step, Some(arrival));
                let widths = observed.map(|s| {
                    assert!(s.last < 0.01);
                    if d < 497 {
                        assert!(
                            s.edges.is_empty() && s.high < 0.01,
                            "{n} {mode:?} {d} unexpected admission {s:?}"
                        );
                        0.
                    } else {
                        assert!(
                            s.edges.len() == 2 && s.high > 2.99,
                            "{n} {mode:?} {d} missing pulse {s:?}"
                        );
                        assert!(
                            (s.edges[0] - grant).abs() < EPS
                                && (s.edges[1] - arrival - 7.5).abs() < EPS,
                            "{n} {mode:?} {d} grant {grant} arrival {arrival} {s:?}"
                        );
                        s.edges[1] - s.edges[0]
                    }
                });
                println!(
                    "{n}\t{mode:?}\t{:.1}\t{:.1}\t{d}\t{:.1}\t{:.1}",
                    grant, grants[1], widths[0], widths[1]
                );
            }
        }
    }
}
