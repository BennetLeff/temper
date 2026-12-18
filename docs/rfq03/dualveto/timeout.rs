// Extend the isolated deck only. The two branches share the mismatch signal
// and final logic. The mechanism cannot reject two matching false approvals.
use super::{fs, Trial, A, B, END, RUN};

fn circuit(r: u32, c: u32, rising: f64, falling: f64, monitors: &str) {
    let base = include_str!("veto.inc");
    assert_eq!(base.matches(" bad] trip_").count(), 2);
    let mut net = base.replace(" bad] trip_", " bad timeout] trip_");
    let timer = include_str!("timeout.inc")
        .replace("__RA__", &r.to_string())
        .replace("__RB__", &r.to_string())
        .replace("__CA__", &c.to_string())
        .replace("__CB__", &c.to_string())
        .replace("__MID__", &((rising + falling) / 2.).to_string())
        .replace("__HALF__", &((rising - falling) / 2.).to_string())
        .replace("[ta tb] late", &format!("[{monitors}] late"));
    net.push_str(&timer);
    fs::write("veto.inc", net).unwrap();
}

pub(super) fn run() {
    for (label, r, c, up, down) in [
        ("quick", 6732, 950, 1.48, 0.89),
        ("slow", 6868, 1050, 1.92, 1.20),
    ] {
        let us = -(r as f64) * (c as f64) / 1e6 * (1_f64 - up / 3.).ln();
        println!("Mismatch RC {label} crossing from zero at {us:.6} us before logic delays.");
        circuit(r, c, up, down, "ta tb");
        for skew in [0, 2000, 4000, 8000, 10000, 60000] {
            for first in ["go_a", "go_b"] {
                let second = if first == "go_a" { "go_b" } else { "go_a" };
                let next = 3000 + skew;
                let mut t = Trial::new(&[RUN, (first, 3000, 4000), (second, next, next + 1000)]);
                let ok = skew <= 4000;
                for node in ["allow1", "allow2"] {
                    t.expect(node, 100, if ok { next - 1 } else { END }, false);
                }
                if ok {
                    t.expect("locked", 100, END, false);
                    t.revision(next + 100, END, true);
                } else {
                    t.expect("locked", 11000, END, true);
                    t.revision(11000, END, false);
                }
                t.run(&format!("timer_{label}_{first}_{skew}ns"));
            }
        }
        let mut t = Trial::new(&[RUN, A, ("go_a", 20000, 21000), ("go_b", 20000, 21000)]);
        t.expect("locked", 11000, END, true);
        t.revision(11000, END, false);
        t.run(&format!("timer_{label}_replay"));
        let mut t = Trial::new(&[
            ("permit", 1000, 24000),
            ("permit", 56000, END),
            A,
            ("go_a", 62000, 63000),
            ("go_b", 64000, 65000),
        ]);
        t.expect("locked", 11000, 23000, true);
        t.expect("locked", 55000, END, false);
        for node in ["allow1", "allow2"] {
            t.expect(node, 100, 63999, false);
        }
        t.revision(64100, END, true);
        t.run(&format!("timer_{label}_fresh"));
        let mut t = Trial::new(&[RUN, A, B, ("ha", 10000, 10040)]);
        t.revision(5000, 9900, true);
        t.revision(10100, END, false);
        t.run(&format!("timer_{label}_local"));
    }
    for (id, monitors) in [("A", "ta ta"), ("B", "tb tb"), ("neither", "~one ~one")] {
        circuit(6868, 1050, 1.92, 1.20, monitors);
        let mut t = Trial::new(&[RUN, A, ("go_b", 63000, 64000)]);
        t.expect("locked", 11000, END, id != "neither");
        t.revision(63100, END, id == "neither");
        t.run(&format!("timer_remaining_{id}"));
    }
    fs::write("veto.inc", include_str!("veto.inc")).unwrap();
}
