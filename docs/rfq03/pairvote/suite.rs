use super::{Trial, A, B, END, RUN};
use crate::circuit::{
    deck, install, lose_first, qualified_reset, reset_request, stop, Bypass, Model::*, CORNERS,
    MODES,
};

fn legs(t: &mut Trial, from: u32, to: u32, high: bool) {
    for leg in ["allow1", "allow2"] {
        t.expect(leg, from, to, high);
    }
}

fn startup() {
    for (k, (corner, ..)) in CORNERS.into_iter().enumerate() {
        for model in [Original, Pair, Sample] {
            for mode in MODES {
                install(deck(k, model, mode));
                for (label, events) in [
                    ("none", vec![RUN]),
                    ("a", vec![RUN, A]),
                    ("b", vec![RUN, B]),
                    ("both", vec![RUN, A, B]),
                ] {
                    let mut t = Trial::new(&events);
                    let defeated = mode == Bypass::Both;
                    let single = events.len() == 2;
                    let early = model == Original
                        && matches!((label, mode), ("a", Bypass::Mask) | ("b", Bypass::Dis));
                    t.expect("locked", 100, 7200, false);
                    t.expect("locked", 10600, END, single);
                    if defeated {
                        legs(&mut t, 100, END, true);
                    } else if early {
                        legs(&mut t, 100, 2999, false);
                        legs(&mut t, 3020, if k == 0 { 7300 } else { 10300 }, true);
                        legs(&mut t, if k == 0 { 7400 } else { 10450 }, END, false);
                    } else if label == "both" {
                        legs(&mut t, 100, 2999, false);
                        legs(&mut t, if model == Sample { 3600 } else { 3020 }, END, true);
                    } else {
                        legs(&mut t, 100, END, false);
                    }
                    t.run(&format!("startup_{corner}_{model:?}_{mode:?}_{label}"));
                }
            }
        }
    }
}

fn skew() {
    for (k, (corner, ..)) in CORNERS.into_iter().enumerate() {
        for model in [Local, Sample] {
            for (first, second) in [("go_a", "go_b"), ("go_b", "go_a")] {
                for delta in [2000, 4000, if k == 0 { 4349 } else { 7369 }, 8000, 60000] {
                    install(deck(k, model, Bypass::None));
                    let next = 3000 + delta;
                    let mut t =
                        Trial::new(&[RUN, (first, 3000, 4000), (second, next, next + 1000)]);
                    if delta <= 4000 {
                        t.expect("locked", 100, END, false);
                        legs(&mut t, 100, next - 1, false);
                        legs(&mut t, next + 600, END, true);
                    } else {
                        t.expect("locked", 11000, END, true);
                        if delta < 8000 && model == Local {
                            legs(&mut t, 100, next - 1, false);
                            legs(&mut t, next + 9, next + 15, true);
                            legs(&mut t, next + 100, END, false);
                        } else {
                            legs(&mut t, 100, END, false);
                        }
                    }
                    t.run(&format!("skew_{corner}_{model:?}_{first}_{delta}ns"));
                }
            }
        }
    }
}

fn copies() {
    for (k, (corner, ..)) in CORNERS.into_iter().enumerate() {
        for model in [Pair, Local, Sample] {
            for (vote, again) in [("A", "go_a"), ("B", "go_b")] {
                install(lose_first(deck(k, model, Bypass::None), vote));
                let mut t = Trial::new(&[RUN, A, B, (again, 63000, 64000)]);
                t.expect("locked", 11000, END, model != Pair);
                if model == Pair {
                    legs(&mut t, 100, 62999, false);
                    legs(&mut t, 63100, END, true);
                } else {
                    legs(&mut t, 100, END, false);
                }
                t.run(&format!("lost_copy_{corner}_{model:?}_{vote}"));
            }
        }
    }
}

fn gaps() {
    for (k, (corner, ..)) in CORNERS.into_iter().enumerate() {
        for gap in [40, 2000, 16000] {
            let start = 32000;
            for (label, edge, accept) in [
                ("old", None, true),
                ("absent", None, false),
                ("held", Some(24000), false),
                ("fresh", Some(start + gap / 2), true),
                ("quiet", Some(start + gap / 2), gap >= 2000),
                ("quiet_held", Some(24000), false),
                ("quiet_fault", Some(start + gap / 2), false),
                ("late", Some(54000), false),
            ] {
                let net = deck(k, Sample, Bypass::None);
                install(match label {
                    "old" => net,
                    label if label.starts_with("quiet") => qualified_reset(net, edge),
                    _ => reset_request(net, edge),
                });
                let mut t = Trial::new(&[
                    ("permit", 1000, start),
                    ("permit", start + gap, END),
                    A,
                    ("go_a", 62000, 63000),
                    ("go_b", 62000, 63000),
                ]);
                if label == "quiet_fault" {
                    t.events.push(("ha", start - 200, start + gap + 200));
                }
                t.expect("locked", 11000, start - 1, true);
                t.expect("locked", 55000, END, !accept);
                if accept {
                    legs(&mut t, 100, 61999, false);
                    legs(&mut t, 62600, END, true);
                } else {
                    legs(&mut t, 100, END, false);
                }
                t.run(&format!("gap_{corner}_{gap}ns_{label}"));
            }
        }
    }
}

fn withdrawal() {
    for (k, (corner, ..)) in CORNERS.into_iter().enumerate() {
        for mode in [Bypass::None, Bypass::Dis, Bypass::Mask] {
            install(deck(k, Sample, mode));
            for delay in [510, 750, 900, 1100] {
                let mut t = Trial::new(&[RUN, A, B, ("valid_b", 2500 + delay, 5000)]);
                // A is ready first. With the mask defeated that is sufficient.
                let admitted = delay == 1100 || (mode == Bypass::Mask && delay == 900);
                if admitted {
                    legs(&mut t, 100, 3250, false);
                    legs(
                        &mut t,
                        if mode == Bypass::Mask { 3340 } else { 3530 },
                        2500 + delay - 1,
                        true,
                    );
                    legs(&mut t, 2600 + delay, END, false);
                } else {
                    legs(&mut t, 100, END, false);
                }
                t.run(&format!("loss_{corner}_{mode:?}_{delay}ns"));
            }
        }
    }
}

fn clocks() {
    for mode in [Bypass::None, Bypass::Dis, Bypass::Mask] {
        for (name, a, b) in [("a", true, false), ("b", false, true), ("ab", true, true)] {
            install(stop(deck(1, Sample, mode), a, b, 2000));
            let mut t = Trial::new(&[RUN, A, B]);
            if (a && mode != Bypass::Dis) || (b && mode != Bypass::Mask) {
                legs(&mut t, 100, END, false);
            } else {
                legs(&mut t, 3600, END, true);
            }
            t.run(&format!("stop_{name}_{mode:?}_before"));
        }
        // After authorization a stopped clock does not cause a trip by itself.
        install(stop(deck(1, Sample, mode), true, true, 6000));
        for input in ["ls", "ha", "hb", "iso", "pos", "neg", "valid_a", "valid_b"] {
            let mut t = Trial::new(&[RUN, A, B, (input, 10000, 11000)]);
            legs(&mut t, 4000, 9900, true);
            legs(&mut t, 10100, END, false);
            t.run(&format!("stop_ab_{mode:?}_{input}"));
        }
        let mut t = Trial::new(&[RUN, A, B]);
        legs(&mut t, 4000, END, true);
        t.run(&format!("stop_ab_{mode:?}_silent"));
    }
}

include!("clockloss.rs");

pub fn run() {
    // Each group runs in a private directory. The shared runner uses argv[1]
    // to select the maximum step and writes fixed simulation filenames.
    match std::env::args().nth(2).as_deref() {
        Some("startup") => startup(),
        Some("copies") => copies(),
        Some("skew") => skew(),
        Some("gaps") => gaps(),
        Some("withdrawal") => withdrawal(),
        Some("clocks") => clocks(),
        Some("duration") => duration(None),
        Some("quick") => duration(Some(0)),
        Some("slow") => duration(Some(1)),
        _ => panic!("choose a test group"),
    }
}
