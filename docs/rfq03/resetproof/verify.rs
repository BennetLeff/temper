// Adversarial waveforms for the ngspice gate deck. All times below in ns.
// No command or data path to a device. Every measurement is a simulation.
use std::{env, fs, process::Command};
type Window = (u32, u32);
const REQUEST: u32 = 1_100_000;
const START: u32 = 100;
const END: u32 = 1_140_000;
const FULL: u32 = 2_200_000;

#[derive(Clone)]
struct Test {
    name: String,
    period: u32,
    reference_ns: u32,
    stop: u32,
    good: Vec<Window>,
    monitor: Vec<Window>,
    power: Vec<Window>,
    run: Vec<Window>,
    clocks: Vec<Window>,
    request: Vec<Window>,
    old: bool,
    grant: Option<u32>,
    clear: Option<u32>,
}
fn input(name: &str, hi: bool, intervals: &[Window]) -> String {
    let (base, active) = if hi { ("3.3", "0") } else { ("0", "3.3") };
    if intervals.is_empty() {
        return format!("V{name} {name} 0 {base}\n");
    }
    let mut value = if intervals[0].0 == 0 {
        format!("0 {active}")
    } else {
        format!("0 {base}")
    };
    let mut last = 0;
    for &(a, b) in intervals {
        assert!(b > a && (a > last || a == 0 && last == 0));
        if a != 0 {
            value.push_str(&format!(" {a}n {base} {a}.1n {active}"))
        }
        value.push_str(&format!(" {b}n {active} {b}.1n {base}"));
        last = b;
    }
    format!("V{name} {name} 0 PWL({value})\n")
}
fn standard(name: &str) -> Test {
    Test {
        name: name.to_string(),
        period: 990,
        reference_ns: 1000,
        stop: END,
        good: vec![(0, START)],
        monitor: vec![],
        power: vec![],
        run: vec![],
        clocks: vec![],
        request: vec![(REQUEST, REQUEST + 20_000)],
        old: true,
        grant: None,
        clear: None,
    }
}
impl Test {
    fn run(&self) {
        let mut deck=format!("{}\nVhi hi 0 3.3\nVrefclk refclk 0 PULSE(0 3.3 641n 0.1n 0.1n 420n {}n)\nVosc osc 0 PULSE(0 3.3 200n 0.1n 0.1n 440n {}n)\nBclock clk 0 V=V(osc)*V(clocks)/3.3\n",self.name,self.reference_ns,self.period);
        for (name, hi, windows) in [
            ("good", true, &self.good),
            ("monitor", true, &self.monitor),
            ("power", true, &self.power),
            ("run", false, &self.run),
            ("clocks", true, &self.clocks),
            ("req", false, &self.request),
        ] {
            deck.push_str(&input(name, hi, windows));
        }
        let last = self.stop;
        deck.push_str(&format!(".include receiver.inc\n.tran 100n {last}n\n"));
        let mut tests = Vec::new();
        let mut measure = |id: &str, net: &str, peak: bool, from: u32, to: u32, expect: bool| {
            assert!(from < to && to <= last);
            let mode = if peak { "MAX" } else { "MIN" };
            deck.push_str(&format!(
                ".meas tran {id} {mode} v({net}) from={from}n to={to}n\n"
            ));
            tests.push((id.to_string(), expect));
        };
        measure("original", "baseline", true, 10, last, self.old);
        measure("permit", "output", true, 10, last, false);
        if let Some(edge) = self.grant {
            // No clock may reach the latch before a full 1 us request. Every
            // positive trial must then hold Q until the next injected invalidity.
            measure("early", "trial", true, 10, edge + 1_000, false);
            measure(
                "positive",
                "trial",
                false,
                edge + 4_000,
                self.clear.unwrap_or(last),
                true,
            );
            if let Some(t) = self.clear {
                measure("after", "trial", true, t + 100, last, false)
            }
        } else {
            measure("never", "trial", true, 10, last, false);
            measure("never_clock", "accepted", true, 10, last, false);
        }
        if self.name == "reference" {
            measure("before_timer", "ready", true, 10, START + 1_000_000, false);
            measure("after_timer", "ready", false, START + 1_027_000, last, true);
            deck.push_str(".meas tran timer_t WHEN v(ready)=1.65 RISE=1\n.meas tran grant_t WHEN v(trial)=1.65 RISE=1\n");
        }
        deck.push_str(".end\n");
        fs::write("test.cir", deck).unwrap();
        let log = Command::new("ngspice")
            .args(["-n", "-b", "test.cir"])
            .output()
            .unwrap();
        let out = String::from_utf8(log.stdout).unwrap();
        let err = String::from_utf8(log.stderr).unwrap();
        assert!(
            log.status.success() && !out.to_lowercase().contains("error") && err.trim().is_empty(),
            "{} {err} {out}",
            self.name
        );
        let reading = |id: &str| {
            let mut found = out.lines().filter_map(|line| {
                let (name, value) = line.split_once('=')?;
                (name.trim() == id).then(|| {
                    value
                        .split_whitespace()
                        .next()
                        .unwrap()
                        .parse::<f64>()
                        .unwrap()
                })
            });
            let v = found
                .next()
                .unwrap_or_else(|| panic!("{} missing {id}", self.name));
            assert!(found.next().is_none());
            v
        };
        for (key, want) in tests {
            let v = reading(&key);
            assert!(
                (v - if want { 3.3 } else { 0.0 }).abs() < 0.01,
                "{} {key} observed {v}",
                self.name
            );
        }
        if self.name == "reference" {
            let t = reading("timer_t") * 1e6;
            let q = reading("grant_t") * 1e6;
            assert!((1025.5..1025.8).contains(&t) && (1102.5..1102.8).contains(&q));
            println!(
                "Independent-clock example, simulated timer {t:.2} us and latch {q:.2} us from origin."
            );
            println!(
                "case\tperiod_A_ns\tperiod_B_ns\tR8_Q_ever\tcandidate_Q_ever\tcleared_afterwards\tPERMIT_ever"
            );
        }
        println!(
            "{}\t{}\t{}\t{}\t{}\t{}\tfalse",
            self.name,
            self.period,
            self.reference_ns,
            self.old,
            self.grant.is_some(),
            self.clear.is_some()
        );
    }
}
fn main() {
    let mut cases = Vec::new();
    let mut add = |name: &str, edit: fn(&mut Test)| {
        let mut t = standard(name);
        edit(&mut t);
        cases.push(t);
    };
    add("reference", |t| t.grant = Some(REQUEST));
    add("slow_valid", |t| {
        t.period = 1010;
        t.grant = Some(REQUEST)
    });
    add("saturation", |t| {
        t.stop = 3_250_000;
        t.request = vec![(3_200_000, 3_220_000)];
        t.grant = Some(3_200_000)
    });
    add("one_ms_only", |t| {
        t.request = vec![(START + 1_000_000, START + 1_020_000)]
    });
    add("partial_start", |t| {
        t.good = vec![(0, 100_101)];
        t.request = vec![(REQUEST, 1_139_900)]
    });
    add("recovered_400_600", |t| {
        t.good.push((400_000, 600_000));
        t.request = vec![(1_000_000, 1_020_000)]
    });
    add("late_40ns", |t| t.good.push((REQUEST - 100, REQUEST - 60)));
    add("simultaneous", |t| {
        t.good.push((REQUEST, REQUEST + 80));
        t.old = false
    });
    add("during_low", |t| {
        t.good.push((REQUEST + 500, REQUEST + 600))
    });
    add("held_across_fault", |t| {
        t.good.push((REQUEST + 500, REQUEST + 600));
        t.stop = FULL;
        t.request = vec![(REQUEST, FULL + 100)]
    });
    add("already_held", |t| {
        t.request = vec![(0, END + 100)];
        t.old = false
    });
    add("fresh_second", |t| {
        t.good.push((REQUEST - 100, REQUEST - 60));
        t.stop = FULL;
        t.request.push((2_150_000, 2_170_000));
        t.grant = Some(2_150_000)
    });
    add("narrow", |t| t.request = vec![(REQUEST, REQUEST + 999)]);
    add("minimum_width", |t| {
        t.request = vec![(REQUEST, REQUEST + 1_000)]
    });
    add("two_short", |t| {
        t.request = vec![(REQUEST, REQUEST + 950), (REQUEST + 1_000, REQUEST + 1_950)]
    });
    add("veto_run", |t| t.run.push((REQUEST - 500, REQUEST + 500)));
    add("power_recovery", |t| {
        t.power.push((REQUEST - 100, REQUEST - 60))
    });
    add("invalid_clock", |t| {
        t.monitor.push((REQUEST - 100, REQUEST - 60))
    });
    add("late_clear", |t| {
        t.good.push((REQUEST + 9_100, REQUEST + 9_160));
        t.grant = Some(REQUEST);
        t.clear = Some(REQUEST + 9_100)
    });
    add("power_cut", |t| {
        t.power.push((REQUEST + 10_100, REQUEST + 10_160));
        t.grant = Some(REQUEST);
        t.clear = Some(REQUEST + 10_100)
    });
    add("stalled_clock", |t| {
        t.clocks.push((REQUEST + 8_100, REQUEST + 25_000));
        t.monitor.push((REQUEST + 10_100, REQUEST + 28_000));
        t.grant = Some(REQUEST);
        t.clear = Some(REQUEST + 10_100)
    });
    add("fast_detected", |t| {
        t.period = 900;
        t.monitor.push((0, END + 100));
        t.request = vec![(950_000, 970_000)]
    });
    add("fast_A_silent", |t| {
        t.period = 900;
        t.request = vec![(950_000, 970_000)]
    });
    add("fast_B_silent", |t| {
        t.reference_ns = 900;
        t.request = vec![(950_000, 970_000)]
    });
    add("fast_both_detected", |t| {
        t.period = 900;
        t.reference_ns = 900;
        t.monitor.push((0, END + 100));
        t.request = vec![(950_000, 970_000)]
    });
    // Deliberately violate the clock assumption. A silent failure is real
    // evidence of the dependence on independent clock coverage.
    add("fast_both_silent_UNSAFE", |t| {
        t.period = 900;
        t.reference_ns = 900;
        t.request = vec![(950_000, 970_000)];
        t.grant = Some(950_000)
    });
    for i in 0..10 {
        let mut t = standard("phase");
        let start = 1_089_200 + i * 99;
        t.name = format!("fault_phase_{i}");
        t.good.push((start, start + 40));
        cases.push(t);
    }
    if let Some(case) = env::args().nth(1) {
        cases.iter().find(|t| t.name == case).unwrap().run();
    } else {
        for t in &cases {
            t.run();
        }
        println!(
            "{} waveforms. The deliberate common overspeed control grants early.",
            cases.len()
        );
    }
}
