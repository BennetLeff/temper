// U712–U714. Resolve the switched networks in ngspice, checking both nodes
// against the exponential solution immediately before every level transition.
use std::{fs, process::Command};
type Pulse = (u32, u32);
const TOL: f64 = 0.0001;
fn simulate(
    r: u32,
    c: u32,
    input: &[Pulse],
    step: &str,
    crossing_node: Option<usize>,
) -> (Vec<[f64; 2]>, Option<f64>) {
    let mut deck = format!(
        "two clock level timers\n.param r={r} c={c}p\n.include level.inc\nVclock clk 0 PWL(0 0"
    );
    let mut t = 10;
    let mut measurements = String::new();
    for (i, width) in input.iter().flat_map(|&(a, b)| [a, b]).enumerate() {
        let low = i % 2 * 3;
        deck += &format!(" {t}n {low} {t}.0001n {}", 3 - low);
        t += width;
        for id in ["h", "l"] {
            measurements += &format!(".meas tran m{i}{id} FIND v({id}) AT={t}n\n");
        }
    }
    let start = if let Some(index) = crossing_node {
        let (h, l) = input[input.len() - 1];
        let (node, start) = if index == 0 {
            ("h", t - h - l)
        } else {
            ("l", t - l)
        };
        measurements += &format!(".meas tran crossing WHEN v({node})=0.57 TD={start}n RISE=1\n");
        Some(start)
    } else {
        None
    };
    deck += &format!(
        ")\n.tran {step}n {}n 0 {step}n\n{measurements}.end\n",
        t + 2
    );
    fs::write("levels.cir", deck).unwrap();
    let run = Command::new("ngspice")
        .args(["-n", "-b", "levels.cir"])
        .output()
        .unwrap();
    let log = String::from_utf8(run.stdout).unwrap();
    assert!(
        run.status.success() && run.stderr.is_empty() && !log.to_lowercase().contains("error"),
        "{} {log}",
        String::from_utf8_lossy(&run.stderr)
    );
    let get = |key: String| {
        let mut hits = log
            .lines()
            .filter_map(|s| s.split_once('='))
            .filter(|(k, _)| k.trim() == key);
        let v = hits
            .next()
            .unwrap_or_else(|| panic!("missing {key} {log}"))
            .1
            .trim()
            .parse::<f64>()
            .unwrap();
        assert!(v.is_finite() && hits.next().is_none());
        v
    };
    let trace = (0..input.len() * 2)
        .map(|i| [get(format!("m{i}h")), get(format!("m{i}l"))])
        .collect();
    (
        trace,
        start.map(|t| get("crossing".to_owned()) * 1e9 - t as f64),
    )
}

fn reference(r: u32, c: u32, input: &[Pulse]) -> Vec<[f64; 2]> {
    let tau = r as f64 * c as f64 / 1000.;
    let discharge = tau * 10. / (r as f64 + 10.);
    let floor = 30. / (r as f64 + 10.);
    let mut v = [floor, 3.];
    input
        .iter()
        .flat_map(|&(a, b)| [a, b])
        .enumerate()
        .map(|(i, d)| {
            let a = i % 2;
            let b = 1 - a;
            v[a] = 3. - (3. - v[a]) * (-(d as f64) / tau).exp();
            v[b] = floor + (v[b] - floor) * (-(d as f64) / discharge).exp();
            v
        })
        .collect()
}

fn main() {
    println!("case\tR_ohm\tC_pF\tlast_high_mV\tlast_low_mV\taccepted_of_8\tcross_570mV_ns");
    for r in [990, 1010] {
        for c in [950, 1050] {
            for (label, input) in [
                ("clock_a", vec![(100, 150); 4]),
                ("clock_b", vec![(100, 163); 4]),
                ("fast", vec![(50, 75); 4]),
                ("near", vec![(72, 110); 4]),
                ("slow", vec![(1050, 1050); 4]),
                ("long_h", vec![(400, 150); 4]),
                ("long_l", vec![(100, 400); 4]),
                ("miss_low_a", vec![(100, 150), (100, 150), (350, 150)]),
                ("miss_low_b", vec![(100, 163), (100, 163), (363, 163)]),
                ("miss_high_a", vec![(100, 150), (100, 150), (100, 400)]),
                ("miss_high_b", vec![(100, 163), (100, 163), (100, 426)]),
                ("merge_high", vec![(100, 150), (100, 150), (230, 150)]),
                ("merge_low", vec![(100, 150), (100, 150), (100, 265)]),
                ("residual", vec![(100, 150), (100, 5), (50, 150)]),
            ] {
                let exact = reference(r, c, &input);
                let mut accepted = None;
                for step in ["0.25", "0.1"] {
                    let node = match label {
                        "miss_low_a" | "miss_low_b" | "merge_high" => Some(0),
                        "miss_high_a" | "miss_high_b" | "merge_low" => Some(1),
                        _ => None,
                    };
                    let (sim, crossing) = simulate(r, c, &input, step, node);
                    if let Some(t) = crossing {
                        let index = node.unwrap();
                        let initial = exact[exact.len() - 3 + index][index];
                        let want = r as f64 * c as f64 / 1000. * ((3. - initial) / 2.43).ln();
                        assert!(
                            (t - want).abs() < 0.01,
                            "{label} crossing {t} expected {want}"
                        );
                    }
                    for (i, (meas, want)) in sim.iter().zip(&exact).enumerate() {
                        for j in 0..2 {
                            assert!(
                                (meas[j] - want[j]).abs() < TOL,
                                "{label} {r} {c} {step} edge {i} node {j} measured {} expected {}",
                                meas[j],
                                want[j]
                            );
                        }
                    }
                    let levels: Vec<_> = sim.iter().enumerate().map(|(i, p)| p[i % 2]).collect();
                    let h = levels[levels.len() - 2];
                    let l = levels[levels.len() - 1];
                    let mut n = 0;
                    for high in [0.24, 0.26] {
                        for low in [0.35, 0.37] {
                            for upper in [0.80, 0.90] {
                                if levels
                                    .iter()
                                    .enumerate()
                                    .all(|(i, &v)| v >= [high, low][i % 2] && v < upper)
                                {
                                    n += 1;
                                }
                            }
                        }
                    }
                    match label {
                        "clock_a" | "clock_b" => {
                            assert_eq!(n, 8);
                            assert!(levels.iter().all(|&v| v < 0.55));
                        }
                        "near" => assert_eq!(n, if c == 950 { 2 } else { 0 }),
                        "slow" => {
                            assert!(n == 0 && (r != 1010 || c != 1050 || (h < 1.92 && l < 1.92)))
                        }
                        "miss_low_a" | "miss_low_b" => {
                            assert!(h > 0.8);
                            let escapes = c == 1050 && (r == 1010 || label == "miss_low_a");
                            assert_eq!(n, if escapes { 4 } else { 0 });
                        }
                        "miss_high_a" | "miss_high_b" => assert!(n == 0 && l > 0.9),
                        "merge_low" | "merge_high" => assert!(n == 8 && h.max(l) > 0.57),
                        "residual" => assert!(
                            n == 0
                                && levels[3] < 0.35
                                && h > 0.26
                                && h < 0.80
                                && l > 0.37
                                && l < 0.80
                        ),
                        _ => assert_eq!(n, 0),
                    }
                    if let Some(count) = accepted {
                        assert_eq!(n, count);
                    } else {
                        accepted = Some(n);
                    }
                    if step == "0.1" {
                        let delay = crossing.map_or_else(|| "-".to_string(), |t| format!("{t:.2}"));
                        println!(
                            "{label}\t{r}\t{c}\t{:.1}\t{:.1}\t{n}\t{delay}",
                            1000. * h,
                            1000. * l
                        );
                    }
                }
            }
        }
    }
}
