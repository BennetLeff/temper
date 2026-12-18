// Trial overlays use only the pinned U684 inputs, including its two RC pairs.
use std::fs;
const BASE: &str = include_str!("../dualveto/veto.inc");
const TIMER: &str = include_str!("../dualveto/timeout.inc");
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Bypass {
    None,
    Dis,
    Mask,
    Both,
}
pub const MODES: [Bypass; 4] = [Bypass::None, Bypass::Dis, Bypass::Mask, Bypass::Both];
pub const CORNERS: [(&str, u32, u32, f64, f64); 2] = [
    ("quick", 6732, 950, 1.48, 0.89),
    ("slow", 6868, 1050, 1.92, 1.20),
];

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Model {
    Original, // U684
    Pair,     // Store both approvals at each veto.
    Local,    // Also measure both local disagreements.
    Sample,   // Also require two local observation edges.
}

fn replace(net: &mut String, before: &str, after: &str) {
    assert_eq!(net.matches(before).count(), 1, "{before}");
    *net = net.replacen(before, after, 1);
}

pub fn deck(k: usize, model: Model, bypass: Bypass) -> String {
    let (_, r, c, rise, fall) = CORNERS[k];
    let mut net = BASE.to_owned();
    let pair = model != Model::Original;
    if pair {
        let start = net.find("aMemA ").unwrap();
        let end = net.find("* Sentinel").unwrap();
        net.replace_range(start..end, include_str!("pair.inc"));
    }
    for lane in ["a", "b"] {
        replace(
            &mut net,
            &format!(" bad] trip_{lane}"),
            &format!(" bad timeout] trip_{lane}"),
        );
    }
    if model == Model::Sample {
        net.push_str(include_str!("sample.inc"));
        for leg in [1, 2] {
            replace(
                &mut net,
                &format!("~qab] revised{leg}"),
                &format!("~qab ~ready_a] revised{leg}"),
            );
        }
        replace(&mut net, "~trip_b] masked", "~trip_b ready_b] masked");
    }
    // Same injection points as U681. Preserve the request even under a mask bypass.
    if matches!(bypass, Bypass::Dis | Bypass::Both) {
        for leg in [1, 2] {
            replace(&mut net, &format!("[~revised{leg} masked]"), "[one masked]");
        }
    }
    if matches!(bypass, Bypass::Mask | Bypass::Both) {
        let begin = net.find("aMask [req ").unwrap();
        let end = net.find("] masked both").unwrap();
        net.replace_range(begin..end, "aMask [req one");
    }
    let mut timer = TIMER
        .replace("__RA__", &r.to_string())
        .replace("__RB__", &r.to_string())
        .replace("__CA__", &c.to_string())
        .replace("__CB__", &c.to_string())
        .replace("__MID__", &((rise + fall) / 2.).to_string())
        .replace("__HALF__", &((rise - fall) / 2.).to_string());
    assert!(!timer.contains("__"));
    if matches!(model, Model::Local | Model::Sample) {
        replace(
            &mut timer,
            "aCompare [qa qb] mismatch different\naPulse [mismatch] [diff] probe\n",
            include_str!("local.inc"),
        );
        replace(&mut timer, "RB diff slope_b", "RB diff_b slope_b");
    }
    net.push_str(&timer);
    net
}

pub fn lose_first(mut net: String, vote: &str) -> String {
    // One branch misses the initial edge. A second real edge on the same
    // command line at 63 us reaches both copies.
    let (port, clk) = match vote {
        "A" => ("aMemBA one ca NULL", "ca"),
        "B" => ("aMemAB one cb NULL", "cb"),
        _ => unreachable!(),
    };
    replace(&mut net, port, &port.replace(clk, "limited"));
    net.push_str(&format!("Vrestore good 0 PWL(0 0 10000n 0 10000.1n 3)\naGood [good] [restored] sense\naDrop [{clk} restored] limited both\n"));
    net
}

pub fn reset_request(mut net: String, when: Option<u32>) -> String {
    replace(
        &mut net,
        "aLock one late NULL ~p expired NULL mem\n",
        include_str!("reset.inc"),
    );
    let points = match when {
        None => "0 0".to_owned(),
        Some(ns) => format!("0 0 {ns}n 0 {ns}.1n 3"),
    };
    net.push_str(&format!("VresetRequest reset_request 0 PWL({points})\n"));
    net
}

pub fn install(net: String) {
    fs::write("veto.inc", net).unwrap();
}

pub fn qualified_reset(mut net: String, when: Option<u32>) -> String {
    net = reset_request(net, when);
    replace(
        &mut net,
        "aBusy [p late] busy gate\naAcceptReset one reset_edge NULL busy reset_grant NULL mem\n",
        include_str!("quiet.inc"),
    );
    net
}

// Stop one or both clocks at an explicit time without changing the fault stimulus.
pub fn stop(mut net: String, a: bool, b: bool, at: u32) -> String {
    replace(&mut net, "[tick_a tick_b] sense", "[orig_a orig_b] sense");
    net.push_str(&format!(
        "Vlive running 0 PWL(0 3 {at}n 3 {at}.1n 0)\naLive [running] [alive] sense\n"
    ));
    for (name, cut) in [("a", a), ("b", b)] {
        let enable = if cut { "alive" } else { "one" };
        net.push_str(&format!(
            "aCut{name} [orig_{name} {enable}] tick_{name} both\n"
        ));
    }
    net
}

// Clock fault applied before both the samples and their duration monitors.
// A missed fanout is modeled separately to expose the shared observation limit.
pub fn monitor(k: usize, mode: Bypass, lane: &str, high: bool, blind: bool) -> String {
    let mut net = qualified_reset(deck(k, Model::Sample, mode), None);
    replace(&mut net, "[tick_a tick_b] sense", "[orig_a orig_b] sense");
    net.push_str(
        "Vloss stop 0 PWL(0 0 6000n 0 6000.1n 3 9000n 3 9000.1n 0)\naDetect [stop] [halt] sense\n",
    );
    for id in ["a", "b"] {
        let (gate, input) = match (lane.contains(id), high) {
            (true, true) => ("gate", "halt"),
            (true, false) => ("both", "~halt"),
            (false, _) => ("both", "one"),
        };
        net.push_str(&format!("aCut{id} [orig_{id} {input}] tick_{id} {gate}\n"));
    }
    let (_, _, c, ..) = CORNERS[k];
    let r = [990, 1010][k];
    let mut monitor = include_str!("duration.inc")
        .replace("__R__", &r.to_string())
        .replace("__C__", &c.to_string());
    if blind {
        monitor = monitor
            .replace("tick_a", "orig_a")
            .replace("tick_b", "orig_b");
    }
    net.push_str(&monitor);
    for lane in ["a", "b"] {
        replace(
            &mut net,
            &format!("timeout] trip_{lane}"),
            &format!("timeout lost] trip_{lane}"),
        );
    }
    replace(&mut net, "~vb] busy", "~vb lost] busy");
    net
}
