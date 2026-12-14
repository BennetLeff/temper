// RFQ 03 R8-VIA J3 only. SI units. No device I/O.
mod fixture;
use std::{collections::BTreeMap, env, fs};
extern "C" {
    fn decode(code: u16, temp: *mut f32) -> i32;
}
fn check_pads(pads: &str, order: &str) {
    let mut parts = BTreeMap::new();
    for row in order.lines().filter(|r| r.starts_with("r8\t")) {
        let f: Vec<_> = row.split('\t').collect();
        for part in f[5].split(',') {
            assert!(parts.insert(part, (f[1], f[3])).is_none());
        }
    }
    assert_eq!(parts.len(), 343);
    let mut found = BTreeMap::new();
    for row in pads.lines() {
        let key = row.split('\t').next().unwrap();
        assert!(found.insert(key, row).is_none(), "duplicate {key}");
    }
    let contract = include_str!("pins.tsv");
    assert_eq!(contract.lines().count(), 57);
    for expected in contract.lines() {
        let mut f = expected.split('\t');
        let id = f.next().unwrap();
        assert_eq!(found[id], expected, "{id} pad or value change");
        if id == "R47" {
            assert_eq!(parts[id], ("C1870282", "TNPW060361K9BEEA"));
            assert_eq!(f.next(), Some("RT0603BRD0761K9L"));
        } else {
            assert_eq!(Some(parts[id].1), f.next(), "{id} assembly mismatch");
        }
    }
}

// Six unknown voltages, F+ S+ S- F- plus the two Pt100 terminals.
// Eliminate the high-impedance comparator nodes by series reduction,
// then recover their levels using the solved terminal voltages.
const N: usize = 6;
#[derive(Default)]
struct Circuit([[f64; N + 1]; N]);
impl Circuit {
    fn source(&mut self, i: usize, v: f64, r: f64) {
        self.0[i][i] += 1. / r;
        self.0[i][N] += v / r;
    }
    fn link(&mut self, i: usize, j: usize, r: f64) {
        self.0[i][i] += 1. / r;
        self.0[j][j] += 1. / r;
        self.0[i][j] -= 1. / r;
        self.0[j][i] -= 1. / r;
    }
    fn solve(mut self) -> [f64; N] {
        // Grounded, connected passive networks have positive definite conductance.
        for i in 0..N {
            let pivot = self.0[i][i];
            assert!(pivot > 0.);
            for j in i..=N {
                self.0[i][j] /= pivot;
            }
            for row in 0..N {
                if row == i {
                    continue;
                }
                let factor = self.0[row][i];
                for j in i..=N {
                    self.0[row][j] -= factor * self.0[i][j];
                }
            }
        }
        self.0.map(|row| row[N])
    }
}

const NOM: [f64; 16] = [
    430., 499000., 499000., 61900., 10000., 5900., 10000., 20000., 10000., 1.8, 1.8, 1.8, 1.8, 2.,
    2., 1.25,
];
const NAMES: [&str; 16] = [
    "R39", "R40", "R41", "R47", "R48", "R49", "R50", "R76", "R77", "F+", "S+", "S-", "F-",
    "switch", "BIAS", "Vhalf",
];
const ERR: f64 = 0.00775; // Project 5.75 mV comparator stress + 2 mV input loading stress.
fn range(i: usize) -> [f64; 2] {
    let e = match i {
        0 => 0.0018,
        1 | 2 => 0.02,
        3..=8 => 0.003,
        9..=12 => 0.10,
        13 => return [0.5, 20.],
        14 => return [1.95, 2.06],
        15 => 0.002,
        _ => unreachable!(),
    };
    [NOM[i] * (1. - e), NOM[i] * (1. + e)]
}
fn pt(temp: f64) -> f64 {
    100. * (1. + 3.9083e-3 * temp - 5.775e-7 * temp * temp)
}

#[derive(Clone, Copy, Debug)]
enum Fault {
    Good,
    Open(usize),
    Bridge(usize, usize),
    Leak(f64),
    Across(f64),
}
struct Point {
    volts: [f64; 8],
    margin: [f64; 3],
    code: Option<u16>,
}
impl Point {
    fn new(p: [f64; 16], temp: f64, fault: Fault) -> Self {
        let [r39, r40, r41, r47, r48, r49, r50, r76, r77, fp, sp, sn, fn_, sw, bias, half] = p;
        let mut g = Circuit::default();
        g.source(0, bias, r39);
        g.source(1, bias, r40);
        g.source(2, bias, r41);
        g.source(2, bias, r76 + r77);
        g.source(2, half, r47 + r48);
        g.source(3, 0., sw);
        g.link(4, 5, pt(temp));
        for (i, r) in [fp, sp, sn, fn_].into_iter().enumerate() {
            if matches!(fault,Fault::Open(k) if k==i) || (i == 1 && matches!(fault, Fault::Leak(_)))
            {
                continue;
            }
            g.link(i, 4 + i / 2, r);
        }
        match fault {
            Fault::Bridge(i, j) => g.link(i, j, 0.05),
            Fault::Leak(r) => g.source(1, 0., r),
            Fault::Across(r) => g.link(4, 5, r),
            _ => {}
        }
        let [f, s, n, t, _, _] = g.solve();
        let low = n + (half - n) * r48 / (r47 + r48);
        let high = half * r50 / (r49 + r50);
        let threshold = n + (bias - n) * r77 / (r76 + r77);
        let vref = bias - f;
        let code = ((s - n) / vref * 32768.).round();
        // Refuse to model a conversion outside the limited ideal ADC domain.
        let valid = vref >= 0.3 * bias && vref <= bias && (0.0..=32767.).contains(&code);
        Self {
            volts: [f, s, n, t, low, high, s, threshold],
            margin: [s - low, high - s, threshold - s],
            code: valid.then_some(code as u16),
        }
    }
    fn display(&self) -> Option<f32> {
        let mut t = 0.;
        // Decoder has no retained state or hardware access.
        let ok = unsafe { decode(self.code?, &mut t) };
        (ok == 1 && t.is_finite()).then_some(t)
    }
    fn oracle(&self, path: &str) {
        let raw = fs::read_to_string(path).unwrap();
        let data: Vec<f64> = raw.split_whitespace().map(|v| v.parse().unwrap()).collect();
        assert_eq!(data.len(), 16);
        for (pair, expected) in data.chunks_exact(2).zip(self.volts) {
            assert!(
                (pair[1] - expected).abs() < 1e-8,
                "{path} disagree {pair:?} {expected}"
            );
        }
    }
}
fn report(fault: Fault, temp: f64) -> bool {
    let m = Point::new(NOM, temp, fault);
    let [l, h, r] = m.margin.map(|x| x * 1000.);
    let display = m.display();
    let clear = l > 0. && h > 0.;
    println!(
        "{temp}\t{fault:?}\t{l:.2}\t{h:.2}\t{r:.2}\t{}\t{}\t{}",
        if clear { "clear" } else { "fault" },
        m.code.map_or("-".into(), |v| v.to_string()),
        display.map_or("-".into(), |x| format!("{x:.2}"))
    );
    clear && r > 0. && display.is_some()
}
fn sweep() {
    println!("actual_C\tmin_U31_mV\tmin_U32_mV\tmin_U10_headroom_mV\tmax_single_factor_swing_mV");
    for temp in [0., 25., 250.] {
        let mut min = [f64::INFINITY; 3];
        let mut max = [f64::NEG_INFINITY; 3];
        for mask in 0..65536usize {
            let p = std::array::from_fn(|i| range(i)[(mask >> i) & 1]);
            for (j, v) in Point::new(p, temp, Fault::Good)
                .margin
                .into_iter()
                .enumerate()
            {
                min[j] = min[j].min(v);
                max[j] = max[j].max(v);
            }
        }
        let mut worst = [(0., ""); 3];
        for i in 0..16 {
            let [a, b] = range(i).map(|x| {
                let mut p = NOM;
                p[i] = x;
                Point::new(p, temp, Fault::Good).margin
            });
            for j in 0..3 {
                let d = (a[j] - b[j]).abs() * 1000.;
                if d > worst[j].0 {
                    worst[j] = (d, NAMES[i]);
                }
            }
        }
        let [l, h, r] = min.map(|v| (v - ERR) * 1000.);
        assert!(l > 0. && h > 0. && r > 0.);
        println!(
            "{temp}\t{l:.2}\t{h:.2}\t{r:.2}\t{}",
            worst.map(|(d, name)| format!("{name} {d:.2}")).join(" / ")
        );
        // Deterministic interior samples cross-check the independent vertex argument.
        let mut seed = 0xc4d9_1a3d_425e_7215u64;
        let mut margins = [Vec::new(), Vec::new(), Vec::new()];
        for _ in 0..10000 {
            let p = std::array::from_fn(|i| {
                seed ^= seed << 13;
                seed ^= seed >> 7;
                seed ^= seed << 17;
                let [a, b] = range(i);
                a + (b - a) * (seed >> 11) as f64 / 9007199254740992.
            });
            let q = Point::new(p, temp, Fault::Good);
            for j in 0..3 {
                let x = q.margin[j];
                assert!((min[j]..=max[j]).contains(&x));
                margins[j].push((x - ERR) * 1000.);
            }
        }
        for col in &mut margins {
            col.sort_by(f64::total_cmp);
        }
        for index in [100, 5000, 9900] {
            println!(
                "{temp} p{}\t{:.2}\t{:.2}\t{:.2}\t-",
                index / 100,
                margins[0][index],
                margins[1][index],
                margins[2][index]
            );
        }
    }
}
fn main() {
    check_pads(
        &fs::read_to_string("export.tsv").unwrap(),
        &fs::read_to_string("requirements.tsv").unwrap(),
    );
    if let Some(file) = env::args().nth(1) {
        let s = fs::read_to_string(file).unwrap();
        match fixture::inspect(&s) {
            Ok(p) => println!("J3 {} six-pair screen within supplied limits, pair uncertainty {} ohm, estimates {} ohm",p.id, p.uncertainty as f64 / fixture::SCALE as f64, p.estimates4.map(|r| format!("{:.5}", r as f64 / (4*fixture::SCALE) as f64)).join(", ")),
            Err(e) => {
                eprintln!("J3 HOLD: {e}");
                std::process::exit(1);
            }
        }
        return;
    }
    Point::new(NOM, 25., Fault::Good).oracle("good.dat");
    Point::new(NOM, 25., Fault::Leak(150000.)).oracle("leak.dat");
    sweep();
    println!(
        "\nactual_C\tfault_zero_based\tU31_mV\tU32_mV\tU10_headroom_mV\tP11_ideal\tcode\tunity_C"
    );
    for temp in [25., 250.] {
        assert!(report(Fault::Good, temp));
        for i in 0..4 {
            assert!(!report(Fault::Open(i), temp));
            for j in i + 1..4 {
                report(Fault::Bridge(i, j), temp);
            }
        }
        assert!(report(Fault::Leak(150000.), temp));
        assert!(report(Fault::Across(7000.), temp));
    }
    // One-point non-identifiability. At a broken S+ contact, the other
    // three input voltages are independent of the S+ shunt to ground.
    let nominal = Point::new(NOM, 25., Fault::Good);
    let opened = Point::new(NOM, 25., Fault::Open(1));
    let bias = NOM[14];
    let target =
        opened.volts[2] + (bias - opened.volts[0]) * f64::from(nominal.code.unwrap()) / 32768.;
    let alias = Fault::Leak((NOM[1] * target / (bias - target)).round());
    assert_eq!(Point::new(NOM, 25., alias).code, nominal.code);
    assert!(report(alias, 25.));
    assert!(report(alias, 0.));
    assert!(report(Fault::Good, 0.));
    assert_ne!(
        Point::new(NOM, 0., alias).code,
        Point::new(NOM, 0., Fault::Good).code
    );
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn mutations() {
        let truth = include_str!("pins.tsv");
        let order = fs::read_to_string("requirements.tsv").unwrap();
        check_pads(truth, &order);
        for bad in [
            truth.replace("1=rtd_force_p", "1=rtd_sense_p_ext"),
            truth.replace("14=RTD_FAULT_RB", "14=HS_FAULT_RB"),
            truth.replace("R47\t", "RX47\t"),
            format!("{truth}{truth}"),
        ] {
            assert!(std::panic::catch_unwind(|| check_pads(&bad, &order)).is_err());
        }
        let swapped = order.replace("TNPW060361K9BEEA", "RT0603BRD0761K9L");
        assert!(std::panic::catch_unwind(|| check_pads(truth, &swapped)).is_err());
    }
}
