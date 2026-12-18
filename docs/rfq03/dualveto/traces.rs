// Short adversarial histories. Times in ns, level windows are half-open.
// Every run checks both permission paths separately as well as their product.
use std::{collections::BTreeMap, fs, process::Command};
mod timeout;

type Input = (&'static str, u32, u32);
const END: u32 = 80000;
const RUN: Input = ("permit", 1000, END);
const A: Input = ("go_a", 3000, 4000);
const B: Input = ("go_b", 3000, 4000);
const SIGNALS: [&str; 11] = [
    "permit", "ls", "ha", "hb", "iso", "pos", "neg", "valid_a", "valid_b", "go_a", "go_b",
];

#[derive(Default)]
struct Trial {
    events: Vec<Input>,
    checks: Vec<(String, String, u32, u32, bool)>,
    peak: bool,
}
impl Trial {
    fn new(events: &[Input]) -> Self {
        Self {
            events: events.to_vec(),
            ..Self::default()
        }
    }
    fn expect(&mut self, signal: &str, from: u32, to: u32, high: bool) {
        assert!(
            from + 5 < to && to <= END,
            "window must exceed maximum step"
        );
        let id = format!("v{}_{}", self.checks.len(), signal);
        self.checks.push((id, signal.into(), from, to, high));
    }
    fn revision(&mut self, from: u32, to: u32, pass: bool) {
        for node in [
            "veto1", "veto2", "pwm", "allow1", "allow2", "armed_a", "armed_b",
        ] {
            self.expect(node, from, to, pass != node.starts_with("veto"));
        }
    }
    fn reference(&mut self, from: u32, to: u32, disabled: bool) {
        for node in ["orig1", "orig2"] {
            self.expect(node, from, to, disabled);
        }
    }
    fn run(self, name: &str) {
        let mut deck = String::from("Synthetic veto trial\nVcc cc 0 3\nVreq request 0 3\n");
        let mut signals = BTreeMap::<_, Vec<_>>::new();
        for &(id, start, end) in &self.events {
            assert!(SIGNALS.contains(&id) && start < end && end <= END);
            signals.entry(id).or_default().push((start, end));
        }
        for id in SIGNALS {
            let (idle, active) = if id.starts_with("valid") {
                (3, 0)
            } else {
                (0, 3)
            };
            let mut points = format!("0 {idle}");
            let mut last = 0;
            for &(start, end) in signals.entry(id).or_default().iter() {
                assert!(start > last);
                points += &format!(" {start}n {idle} {start}.1n {active}");
                if end < END {
                    points += &format!(" {end}n {active} {end}.1n {idle}");
                }
                last = end;
            }
            deck += &format!("V{id} {id} 0 PWL({points})\n");
        }
        let step = if std::env::args().nth(1).as_deref() == Some("--fine") {
            1
        } else {
            5
        };
        deck += &format!(".include veto.inc\n.options reltol=1e-6\n.tran {step}n 80u 0 {step}n\n");
        for (id, node, start, end, high) in &self.checks {
            let mode = if *high { "MIN" } else { "MAX" };
            deck += &format!(".meas tran {id} {mode} v({node}) from={start}n to={end}n\n");
        }
        if self.peak {
            deck+=".meas tran exposed MAX v(allow1) from=2900n to=3300n\n.meas tran exposed2 MAX v(allow2) from=2900n to=3300n\n";
        }
        deck += ".end\n";
        fs::write("veto.cir", deck).unwrap();
        let output = Command::new("ngspice")
            .args(["-n", "-b", "veto.cir"])
            .output()
            .unwrap();
        let log = String::from_utf8(output.stdout).unwrap();
        assert!(
            output.status.success()
                && output.stderr.is_empty()
                && !log.to_lowercase().contains("error"),
            "{name} {} {log}",
            String::from_utf8_lossy(&output.stderr)
        );
        let read = |key: &str, start: u32, end: u32| {
            let mut values = log.lines().filter_map(|line| {
                let (id, v) = line.split_once('=')?;
                (key == id.trim()).then(|| {
                    // ngspice can report 0 at t=0 for an empty extrema window.
                    let (value, time) = v.split_once("at=").expect("missing extremum time");
                    let ns = time.trim().parse::<f64>().unwrap() * 1e9;
                    assert!(
                        ns >= start as f64 - 0.01 && ns <= end as f64 + 0.01,
                        "{name} {key} empty or out-of-window extremum {ns}"
                    );
                    value.trim().parse::<f64>().unwrap()
                })
            });
            let v = values
                .next()
                .unwrap_or_else(|| panic!("{name} missing {key} {log}"));
            assert!(v.is_finite() && values.next().is_none());
            v
        };
        for (id, node, start, end, high) in &self.checks {
            let v = read(id, *start, *end);
            assert!(
                (v - if *high { 3. } else { 0. }).abs() < 0.01,
                "{name} {node} {id} measured {v}"
            );
        }
        if self.peak {
            let value = read("exposed", 2900, 3300);
            assert!((value - read("exposed2", 2900, 3300)).abs() < 0.01);
            println!("{name} peak_allow_V={value:.3}");
        } else {
            println!("{name} {} extrema checked", self.checks.len());
        }
    }
}
fn main() {
    let mut t = Trial::new(&[RUN, A, B]);
    t.reference(100, 950, true);
    t.reference(1100, END, false);
    t.revision(100, 2999, false);
    t.revision(3100, END, true);
    t.run("normal");
    for source in ["ls", "ha", "hb", "iso", "pos", "neg", "valid_a", "valid_b"] {
        let mut t = Trial::new(&[RUN, A, B, (source, 10000, 35000)]);
        let bias = matches!(source, "ls" | "ha" | "hb");
        t.reference(5000, 9900, false);
        t.reference(21000, 34900, bias);
        t.reference(50000, END, false);
        t.expect(
            "j410",
            11000,
            34000,
            matches!(source, "iso" | "pos" | "neg"),
        );
        t.revision(5000, 9900, true);
        t.revision(10100, END, false);
        t.run(source);
    }
    for width in [40, 4000] {
        let mut t = Trial::new(&[RUN, A, B, ("ha", 10000, 10000 + width)]);
        t.reference(2000, END, false);
        t.revision(5000, 9900, true);
        t.revision(10100, END, false);
        t.run(&format!("ha_{width}ns"));
    }
    let mut t = Trial::new(&[
        RUN,
        A,
        B,
        ("ha", 10000, 14000),
        ("hb", 15000, 19000),
        ("ls", 20000, 24000),
    ]);
    t.reference(2000, 22500, false);
    t.reference(24000, 27500, true);
    t.reference(32000, END, false);
    t.revision(10100, END, false);
    t.run("alternating_domains");
    let mut t = Trial::new(&[("permit", 1000, 10000), ("permit", 11000, END), A, B]);
    t.revision(3500, 9900, true);
    t.reference(10100, 10900, true);
    t.reference(11100, END, false);
    t.revision(10100, END, false);
    t.run("permit_returns");
    for (name, events) in [
        (
            "held",
            vec![
                RUN,
                ("go_a", 3000, END),
                ("go_b", 3000, END),
                ("valid_b", 10000, 15000),
            ],
        ),
        (
            "rearm_during_fault",
            vec![
                RUN,
                A,
                B,
                ("iso", 10000, 15000),
                ("go_a", 11000, 16000),
                ("go_b", 11000, 16000),
            ],
        ),
        (
            "new_pair",
            vec![
                RUN,
                A,
                B,
                ("valid_a", 10000, 15000),
                ("go_a", 18000, 19000),
                ("go_b", 20000, 21000),
            ],
        ),
    ] {
        let mut t = Trial::new(&events);
        t.revision(3500, 9900, true);
        if name == "new_pair" {
            t.revision(10100, 17900, false);
            t.expect("allow1", 10100, 19999, false);
            t.expect("allow2", 10100, 19999, false);
            t.revision(20100, END, true);
        } else {
            t.revision(10100, END, false);
        }
        t.run(name);
    }
    for (name, events) in [
        ("no_votes", vec![RUN]),
        ("only_a", vec![RUN, A]),
        ("only_b", vec![RUN, B]),
        (
            "split_a",
            vec![RUN, A, ("valid_b", 5000, 6000), ("go_b", 7000, 8000)],
        ),
        (
            "split_b",
            vec![RUN, B, ("valid_a", 5000, 6000), ("go_a", 7000, 8000)],
        ),
        (
            "early_votes",
            vec![RUN, ("go_a", 100, 4000), ("go_b", 100, 4000)],
        ),
        ("invalid_a", vec![RUN, A, B, ("valid_a", 1500, 4500)]),
        ("invalid_b", vec![RUN, A, B, ("valid_b", 1500, 4500)]),
    ] {
        let mut t = Trial::new(&events);
        for node in ["allow1", "allow2"] {
            t.expect(node, 100, END, false);
        }
        t.run(name);
    }
    for offset in [-500, -10, -3, -1, 0, 1, 3, 5, 10, 20, 100] {
        let mut t = Trial::new(&[RUN, A, B, ("valid_b", (3000 + offset) as u32, 4000)]);
        t.revision(3300, END, false);
        t.peak = true;
        if offset <= -10 {
            for node in ["allow1", "allow2"] {
                t.expect(node, 100, END, false);
            }
        }
        if offset >= 20 {
            t.expect("allow1", 3012, 3018, true);
        }
        t.run(&format!("guard_loss_{offset}ns"));
    }
    // A single lane forced permissive. Do not count the failed channel
    // as a veto. Repeat with both outputs bypassed as a negative control.
    let clean = include_str!("veto.inc");
    for (mode, fail_dis, fail_mask) in [
        ("dis_failed", true, false),
        ("mask_failed", false, true),
        ("both_failed", true, true),
    ] {
        let mut net = clean.to_owned();
        if fail_dis {
            for i in [1, 2] {
                let port = format!("[~revised{i} masked]");
                assert_eq!(net.matches(&port).count(), 1);
                net = net.replace(&port, "[one masked]");
            }
        }
        if fail_mask {
            let port = "[req qb ~trip_b]";
            assert_eq!(net.matches(port).count(), 1);
            net = net.replace(port, "[req one]");
        }
        fs::write("veto.inc", net).unwrap();
        for source in ["ls", "ha", "hb", "iso", "pos", "neg", "valid_a", "valid_b"] {
            let mut t = Trial::new(&[RUN, A, B, (source, 10000, 11000)]);
            for node in ["allow1", "allow2"] {
                t.expect(node, 5000, 9900, true);
                t.expect(node, 10100, END, fail_dis && fail_mask);
            }
            t.run(&format!("{mode}_{source}"));
        }
    }
    fs::write("veto.inc", clean).unwrap();
    // A single grant has no inherent deadline. The synthetic expiry is
    // applied to an existing guard input, not generated by this deck.
    for expire in [false, true] {
        let mut t = Trial::new(&[RUN, A, ("go_b", 63000, 64000)]);
        if expire {
            t.events.push(("valid_a", 13000, 14000));
        }
        for node in ["allow1", "allow2"] {
            t.expect(node, 100, 62999, false);
            t.expect(node, 63100, END, !expire);
        }
        t.run(if expire {
            "external_expiry"
        } else {
            "stale_60us"
        });
    }
    // Hold the physical fault at grant -500 ns. Vary only the assumed
    // propagation to guard B. No upper bound for this delay is claimed.
    for delay in [0, 250, 490, 500, 510, 750, 1000] {
        let mut t = Trial::new(&[RUN, A, B, ("valid_b", 2500 + delay, 5000)]);
        t.revision(5500, END, false);
        for node in ["allow1", "allow2"] {
            if delay <= 490 {
                t.expect(node, 100, END, false);
            }
            if delay >= 510 {
                t.expect(node, 3010, 3016, true);
            }
        }
        t.peak = true;
        t.run(&format!("loss_minus500ns_delay_{delay}ns"));
    }
    timeout::run();
}
