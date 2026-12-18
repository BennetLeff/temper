//! Discrete ideal publications only. Compare exact simulated consumer ticks,
//! then enumerate independent 2 or 3 ms intervals up to the inclusive expiry.
use std::{env, fs};

const EXPIRY: u32 = 35;

fn hit(mask: u64, at: u32) -> bool {
    mask & (1 << at) != 0
}

fn gap(mask: u64, start: u32, alternate: bool) -> u32 {
    (start..=EXPIRY)
        .find(|&t| {
            hit(mask, t)
                && if alternate {
                    t % 20 == start || t % 20 == 0
                } else {
                    (t - start) % 10 == 0
                }
        })
        .unwrap_or(0)
}

fn triples() -> Vec<[u32; 3]> {
    let mut all = Vec::new();
    for a in 9..=11 {
        for b in 9..=11 {
            for c in 9..=11 {
                all.push([a, b, c]);
            }
        }
    }
    all
}

fn accepted(mask: u64, [a, b, c]: [u32; 3]) -> u32 {
    [a, a + b, a + b + c]
        .into_iter()
        .find(|&t| hit(mask, t))
        .unwrap_or(0)
}

// Independently specified elapsed ticks of the "both" experiment. A missed
// interval gives no permission to consume the preceding publication.
fn verify(text: &str, trials: &[[u32; 3]]) {
    let mask = [2, 4, 7, 10, 13, 15, 18, 20, 22, 24, 26, 29, 31, 33, 35]
        .into_iter()
        .fold(0u64, |x, t| x | (1u64 << t));
    let section = text.split_once("\nboth\n").unwrap().1;
    let mut rows = section.lines().filter(|s| {
        s.starts_with("phase_step\t")
            || s.starts_with("alternating\t")
            || s.starts_with("intervals\t")
    });
    for alt in [false, true] {
        let label = if alt { "alternating" } else { "phase_step" };
        for start in 6..=15 {
            let t = gap(mask, start, alt);
            assert!(t > 0);
            assert_eq!(
                rows.next().unwrap(),
                format!("{label}\t{start}\thits\t190/190\tlatest_gap_ms\t{t}")
            );
        }
    }
    for &[a, b, c] in trials {
        let t = accepted(mask, [a, b, c]);
        let request = if t == 0 { 0 } else { 340 + t };
        assert_eq!(
            rows.next().unwrap(),
            format!("intervals\t{a},{b},{c}\trequest\t{request}\tgap_ms\t{t}")
        );
    }
    assert!(rows.next().is_none());
}

// List distinct sets of publication ticks, folding any identical tails
// that overshoot the deadline. Start at a known first observation at 0.
fn visit(at: u32, mask: u64, apply: &mut impl FnMut(u64)) {
    if at + 3 > EXPIRY {
        apply(mask);
    }
    for next in [at + 2, at + 3] {
        if next <= EXPIRY {
            visit(next, mask | (1 << next), apply);
        }
    }
}

fn main() {
    let trials = triples();
    verify(
        &fs::read_to_string(env::args().nth(1).unwrap()).unwrap(),
        &trials,
    );
    let mut stats = [(0u32, 0usize, 0u32); 3];
    visit(0, 0, &mut |mask| {
        let n = trials.iter().filter(|&&t| accepted(mask, t) > 0).count();
        let all = (6..=15).all(|i| gap(mask, i, false) > 0 && gap(mask, i, true) > 0);
        for (stat, eligible) in stats
            .iter_mut()
            .zip([true, hit(mask, 10), hit(mask, 10) && all])
        {
            if eligible {
                stat.0 += 1;
                if n > stat.1 {
                    stat.1 = n;
                    stat.2 = 0;
                }
                if n == stat.1 {
                    stat.2 += 1;
                }
            }
        }
    });
    println!("family\tpatterns\tbest_of_27\tpatterns_at_best");
    for (name, (count, best, ties)) in ["all", "tick10", "tick10_and_phase_sweeps"]
        .iter()
        .zip(stats)
    {
        println!("{name}\t{count}\t{best}\t{ties}");
    }
    assert_eq!(stats.map(|s| s.1), [26, 25, 23]);
}
