// Settled controller model. The asserted U20 latch, GPIO14 level and
// ARMED cable level are independent inputs. This has no timing semantics.
use std::{collections::BTreeMap, fs, path::Path};

pub fn check_export(dir: &Path) {
    let mut nets = BTreeMap::new();
    let mut parts = BTreeMap::new();
    for (name, t) in [("xml-pins.tsv", &mut nets), ("xml-parts.tsv", &mut parts)] {
        for line in fs::read_to_string(dir.join(name)).unwrap().lines() {
            let mut f = line.split('\t');
            assert!(t
                .insert(f.next().unwrap().to_string(), f.next().unwrap().to_string())
                .is_none());
        }
    }
    assert_eq!((parts.len(), nets.len()), (369, 1147));
    for row in include_str!("parts.tsv").lines() {
        let mut f = row.split('\t');
        let r = f.next().unwrap();
        assert_eq!(parts[r], f.next().unwrap());
        for (k, v) in f.enumerate() {
            assert_eq!(nets[&format!("{r}.{}", k + 1)], v, "{r}.{}", k + 1);
        }
    }
    for (n, list) in [
        ("arm_status", "J16.1 R160.1 R161.1 U53.2 U54.2 U61.2"),
        ("arm_local", "U53.4 R162.1"),
        ("p03", "U8.7 R162.2 R163.1"),
        ("arm_check", "U54.4 U55.3 U58.3 U59.6 R164.1"),
        ("arm_vote", "U61.4 U55.1 R165.1"),
        (
            "RUN_EN",
            "U4.22 R102.1 U42.4 U42.13 U37.2 U56.1 U58.1 U60.2",
        ),
        ("PERMIT_LATCH", "U20.5 R71.1 U37.1 U55.6"),
        ("ctrl_clear_n", "U55.4 U56.6"),
        ("ctrl_ok", "U56.5 U57.3"),
        ("ctrl_free", "U59.3 U56.2 U58.6"),
        ("ctrl_check", "U58.4 U57.6"),
        ("ctrl_fall", "U60.4 U59.1"),
        ("permit_raw", "U37.4 U57.1"),
        ("permit", "U57.4 R103.1 U9.2 J4.9"),
        ("PERMIT_RB", "U9.18 U4.29"),
    ] {
        let mut want = list.split_whitespace().collect::<Vec<_>>();
        want.sort_unstable();
        let actual = nets
            .iter()
            .filter(|(_, v)| *v == n)
            .map(|(k, _)| k.as_str())
            .collect::<Vec<_>>();
        assert_eq!(actual, want, "fanout {n}");
    }
    for pin in ["U9.1", "U9.19", "R103.2", "J16.2"] {
        assert_eq!(nets[pin], "selv_gnd");
    }
    assert_eq!(parts["U9"], "SN74LVC244APWR");
    assert_eq!(parts["U37"], "SN74LVC1G08QDBVRQ1");
}

#[derive(Default, Copy, Clone, Debug, Eq, PartialEq, Hash)]
pub struct Controller {
    last_run: bool,
    last_inverted: bool,
    authorized: bool,
    spent: bool,
}
impl Controller {
    pub fn step(&mut self, arm: bool, run: bool, latch: bool, stuck: Option<(u8, bool)>) -> bool {
        let gate = |site, normal| match stuck {
            Some((u, v)) if u == site => v,
            _ => normal,
        };
        let a = gate(54, arm);
        let b = gate(61, arm);
        let clear_n = gate(55, a && b && latch);
        let inverted = gate(60, !run);
        // U59 clears only from the wire receiver. An interlock reset alone
        // must not make a used request available a second time.
        self.spent = a && (self.spent || (inverted && !self.last_inverted));
        let free = gate(59, !self.spent);
        self.authorized = clear_n
            && if run && !self.last_run {
                free
            } else {
                self.authorized
            };
        self.last_run = run;
        self.last_inverted = inverted;
        let raw = gate(37, latch && run);
        let check = gate(58, run && a && free);
        gate(57, raw && gate(56, self.authorized) && check)
    }
}

#[cfg(not(j4i))]
fn main() {
    use std::collections::{HashSet, VecDeque};
    check_export(Path::new("."));
    let mut start = Controller::default();
    assert!(!start.step(false, false, false, None));
    // Reference protocol. Change one external input at a time, and reject
    // reuse of a held high on the second or later RUN assertion.
    let first = (start, 0u8, false, false);
    let mut seen = HashSet::from([first]);
    let mut queue = VecDeque::from([first]);
    let (mut transitions, mut active) = (0, 0);
    while let Some((old, prev, used, live)) = queue.pop_front() {
        for bit in [0, 1, 2, 4] {
            let mut s = old;
            let inputs = prev ^ bit;
            let (armed, run, latch) = (inputs & 1 != 0, inputs & 2 != 0, inputs & 4 != 0);
            let used = armed && (used || (prev & 2 != 0 && !run));
            let expected = armed && latch && run && !used && (live || prev & 2 == 0);
            let permit = s.step(armed, run, latch, None);
            assert_eq!(permit, expected);
            let next = (s, inputs, used, expected);
            if seen.insert(next) {
                queue.push_back(next);
            }
            transitions += 1;
            active += usize::from(permit);
        }
    }
    assert!(active > 0);
    println!(
        "{} states, {transitions} settled transitions, {active} permit outcomes. No stale restart.",
        seen.len()
    );

    let mut fresh = start;
    fresh.step(true, false, true, None);
    assert!(fresh.step(true, true, true, None));
    let mut stale = fresh;
    assert!(!stale.step(true, false, true, None));
    assert!(!stale.step(true, true, true, None));
    stale.step(false, false, true, None);
    stale.step(true, false, true, None);
    assert!(stale.step(true, true, true, None));
    let mut failures = Vec::new();
    let mut reuse = Vec::new();
    for site in [37, 54, 55, 56, 57, 58, 59, 60, 61] {
        for level in [false, true] {
            let fault = Some((site, level));
            let mut s = fresh;
            if s.step(false, true, true, fault) {
                failures.push((site, level));
            }
            let mut s = fresh;
            s.step(true, false, true, fault);
            if s.step(true, true, true, fault) {
                reuse.push((site, level));
            }
        }
    }
    println!("Single-output faults allowing continued permit after ARMED low {failures:?}. Held-high repeat request faults {reuse:?}.");
    assert_eq!(failures, [(57, true)]);
    assert_eq!(reuse, [(57, true), (59, true), (60, false)]);
}
