// Drive the U474 gate deck with the host callback timestamps. Never call
// the old driver's unrelated standalone cases.
#[allow(dead_code)]
mod receiver {
    include!("../resetproof/verify.rs");

    pub(super) fn exercise(line: &str) {
        let f: Vec<_> = line.split('\t').collect();
        assert_eq!(f.len(), 6);
        let name = f[0];
        let n = |j: usize| f[j].parse::<u32>().unwrap();
        let mut c = standard(name);
        c.period = 1010;
        c.reference_ns = 1010;
        // 10 us quiet startup for the initialized gate deck. First health
        // coincides with host observation zero. Request path is shifted by
        // 200 ns in both directions to leave a post-read injection window.
        const T: u32 = 10_000;
        c.good = vec![(0, T)];
        c.request.clear();
        c.old = false;
        c.stop = 100_000;
        if n(3) == 2 {
            let edge = T + 1000 * n(4) + 200;
            let release = T + 1000 * n(5) + 200;
            assert_eq!(release - edge, 20_000);
            c.request.push((edge, release));
            c.stop = release + 10_000;
            c.old = true;
            match name {
                "original" | "old_exact" | "old_phase999" | "old_1035" => {}
                "old_1036" | "old_phase0" | "fresh_exact" | "fresh_phase999" | "fresh_phase0" => {
                    c.grant = Some(edge)
                }
                "hidden" => c.good.push((T + 400_000, T + 600_000)),
                "after_read" => c.good.push((edge - 100, edge - 60)),
                "during" => c.good.push((edge + 500, edge + 600)),
                "power" => c.power.push((edge - 100, edge - 60)),
                "clock" => c.monitor.push((edge - 100, edge - 60)),
                _ => panic!("unexpected request {name}"),
            }
        } else {
            assert_eq!((n(3), n(4), n(5)), (0, 0, 0));
            assert!(matches!(
                name,
                "final_fault"
                    | "stale_adc"
                    | "short_wait"
                    | "initial_fault"
                    | "unconfirmed"
                    | "inhibited"
                    | "too_soon"
            ));
        }
        c.run();
    }
}
fn main() {
    let data = std::fs::read_to_string("host.tsv").unwrap();
    println!("case\tperiod_A_ns\tperiod_B_ns\tR8_Q_ever\tcandidate_Q_ever\tcleared_afterwards\tPERMIT_ever");
    for line in data.lines() {
        receiver::exercise(line)
    }
    assert_eq!(data.lines().count(), 21);
}
