// U25 output to U40 input. Times in ns, capacitance in pF.
use std::{fs, process::Command};
const DECK: &str = include_str!("filter.cir");
const LEVEL: f64 = 3.0;

#[derive(Clone, Copy)]
struct Filter {
    r: u32,
    c: u32,
    rise: f64,
    fall: f64,
}

#[derive(Default)]
struct Response {
    peak: f64,
    first: Option<f64>,
    last: Option<f64>,
    trips: usize,
}

impl Filter {
    fn tau(self) -> f64 {
        (self.r * self.c) as f64 / 1000.
    }

    fn pulse(self, high: u32, low: u32, count: u32) -> Response {
        let mut out = Response::default();
        let (mut v, mut tripped) = (0., false);
        let t = self.tau();
        for i in 0..count {
            let start = (1000 + i * (high + low)) as f64;
            let peak = LEVEL - (LEVEL - v) * (-(high as f64) / t).exp();
            out.peak = out.peak.max(peak);
            if !tripped && peak >= self.rise {
                let crossing = start + t * ((LEVEL - v) / (LEVEL - self.rise)).ln();
                out.first.get_or_insert(crossing);
                out.trips += 1;
                tripped = true;
            }
            // The last pulse is followed by a long quiet interval.
            let hold = if i + 1 == count { 50000 } else { low };
            v = peak * (-(hold as f64) / t).exp();
            if tripped && v <= self.fall {
                out.last = Some(start + high as f64 + t * (peak / self.fall).ln());
                tripped = false;
            }
        }
        assert!(!tripped);
        out
    }

    fn compare(self, high: u32, low: u32, count: u32) -> Response {
        let out = self.pulse(high, low, count);
        let mut history = String::from("0 0");
        let mut end = 0;
        for i in 0..count {
            let start = 1000 + i * (high + low);
            end = start + high;
            history.push_str(&format!(" {start}n 0 {start}.1n 3 {end}n 3 {end}.1n 0"));
        }
        let edges = if out.first.is_some() {
            ".meas tran first WHEN v(bad)=1.5 RISE=1\n.meas tran last WHEN v(bad)=1.5 FALL=LAST"
        } else {
            ""
        };
        let deck = DECK
            .replace("__HISTORY__", &history)
            .replace("__R__", &self.r.to_string())
            .replace("__C__", &self.c.to_string())
            .replace("__MID__", &((self.rise + self.fall) / 2.).to_string())
            .replace("__HALF__", &((self.rise - self.fall) / 2.).to_string())
            .replace("__END__", &(end + 50000).to_string())
            .replace("__TAIL__", &(end + 40000).to_string())
            .replace("__EDGES__", edges);
        fs::write("filter.cir", deck).unwrap();
        let log = Command::new("ngspice")
            .args(["-n", "-b", "filter.cir"])
            .output()
            .unwrap();
        let txt = String::from_utf8(log.stdout).unwrap();
        assert!(
            log.status.success() && log.stderr.is_empty() && !txt.to_lowercase().contains("error"),
            "{} {txt}",
            String::from_utf8_lossy(&log.stderr)
        );
        let read = |name: &str| {
            let mut values = txt.lines().filter_map(|line| {
                let (id, v) = line.split_once('=')?;
                (id.trim() == name)
                    .then(|| v.split_whitespace().next().unwrap().parse::<f64>().unwrap())
            });
            let value = values
                .next()
                .unwrap_or_else(|| panic!("missing {name}: {txt}"));
            assert!(values.next().is_none() && value.is_finite());
            value
        };
        assert!(
            (read("peak") - out.peak).abs() < 0.0001,
            "RC peak mismatch {txt}"
        );
        assert!(read("recovered").abs() < 0.001, "no recovery");
        if let (Some(up), Some(down)) = (out.first, out.last) {
            assert!(read("trip") > 2.99);
            assert!(
                (read("first") * 1e9 - up).abs() < 3. && (read("last") * 1e9 - down).abs() < 3.,
                "{up} {down} {txt}"
            );
        } else {
            assert!(read("trip").abs() < 0.001, "unexpected assertion {txt}");
        }
        out
    }
}

fn main() {
    // One illustrative threshold pair. Other pairs are sensitivity
    // cases inside the independent windows, not a joint device distribution.
    let nominal = Filter {
        r: 10000,
        c: 1000,
        rise: 1.92,
        fall: 1.2,
    };
    println!(
        "high_ns gap_ns count peak_V assertions first_ns last_ns (origin 1000 ns before pulse)"
    );
    for (w, g, n, want) in [
        (4000, 0, 1, 0),
        (4000, 1000, 3, 1),
        (4000, 10000, 3, 0),
        (25000, 0, 1, 1),
        (25000, 30000, 2, 2),
    ] {
        let p = nominal.compare(w, g, n);
        assert_eq!(p.trips, want);
        println!(
            "{w} {g} {n} {:.6} {} {:.2} {:.2}",
            p.peak,
            p.trips,
            p.first.unwrap_or(-1.),
            p.last.unwrap_or(-1.)
        );
    }
    let (mut min_up, mut max_up, mut min_down, mut max_down) = (f64::MAX, 0_f64, f64::MAX, 0_f64);
    let (mut networks, mut cases, mut seen, mut repeated) = (0, 0, 0, 0);
    for r in [9900, 10100] {
        for c in [950, 1050] {
            for (rise, fall) in [(1.48, 0.89), (1.92, 1.20)] {
                let f = Filter { r, c, rise, fall };
                networks += 1;
                let p = f.compare(25000, 0, 1);
                let up = p.first.unwrap() - 1000.;
                let down = p.last.unwrap() - 26000.;
                min_up = min_up.min(up);
                max_up = max_up.max(up);
                min_down = min_down.min(down);
                max_down = max_down.max(down);
                assert_eq!(f.compare(4000, 0, 1).trips, 0);
                // Independent closed form for the highest of n peaks.
                for w in (250..=25000).step_by(250) {
                    for g in (250..=30000).step_by(250) {
                        let decay = (-((w + g) as f64) / f.tau()).exp();
                        for n in 1..=12 {
                            let trial = f.pulse(w, g, n);
                            let predicted = LEVEL
                                * (1. - (-(w as f64) / f.tau()).exp())
                                * (1. - decay.powi(n as i32))
                                / (1. - decay);
                            assert!((trial.peak - predicted).abs() < 1e-12);
                            assert_eq!(trial.first.is_some(), predicted >= rise);
                            cases += 1;
                            seen += usize::from(trial.first.is_some());
                            repeated += usize::from(trial.trips > 1);
                        }
                    }
                }
            }
        }
    }
    println!("{networks} sensitivity corners, {} ngspice comparisons. All 25 us singles assert then release. All 4 us singles missed.",5+2*networks);
    println!("25 us pulse at ideal U25: assert after {min_up:.2}..{max_up:.2} ns, release after end + {min_down:.2}..{max_down:.2} ns.");
    println!("{cases} histories, {seen} reach rising threshold, {repeated} retrigger after hysteresis release.");
}
