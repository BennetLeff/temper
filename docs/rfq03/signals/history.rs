// Add a physical reference constraint after the existing entire history contract.
// The old parser owns order, freshness, ADC, R8, calibration and P11.
use std::{env, fs};
mod fixture;
#[allow(dead_code)]
mod previous {
    include!(env!("PREVIOUS"));
    pub fn validate(s: &str) -> Result<(), String> {
        verify(s)
    }
    pub fn self_check() {
        let mutations: usize = [2956, 3100, 3266].into_iter().map(exercise).sum();
        assert_eq!(mutations, 321);
    }
}
extern "C" {
    fn decode(code: u16, temp: *mut f32) -> i32;
    fn reported_ohms(code: u16) -> f32;
}
// Reject numeric forms that the pinned R8 diag_console.c cannot print.
// The original validator above still owns all semantic checks.
fn printed(s: &str, digits: usize) -> bool {
    fn uint(s: &str) -> bool {
        !s.is_empty()
            && s.bytes().all(|c| c.is_ascii_digit())
            && (s.len() == 1 || !s.starts_with('0'))
    }
    if digits == 0 {
        return uint(s);
    }
    s.split_once('.')
        .is_some_and(|(a, b)| uint(a) && b.len() == digits && b.bytes().all(|x| x.is_ascii_digit()))
}
fn printed_ohms(row: &str) -> Result<i128, String> {
    let malformed = "value does not match printed J3 format";
    let rest = row
        .strip_prefix("pan RTD: sample (converting), ")
        .ok_or(malformed)?;
    let (t, rest) = rest.split_once(" C, ").ok_or(malformed)?;
    let (r, rest) = rest.split_once(" ohm, code ").ok_or(malformed)?;
    let (code, rest) = rest
        .split_once(", 07h 0x00, spi 1, seq ")
        .ok_or(malformed)?;
    let (seq, rest) = rest.split_once(", age ").ok_or(malformed)?;
    let (age, cal) = rest.split_once(" ms | cal ").ok_or(malformed)?;
    let (_, gain) = cal.split_once(" gain ").ok_or(malformed)?;
    if !printed(t.strip_prefix('-').unwrap_or(t), 2)
        || !printed(r, 3)
        || !printed(code, 0)
        || !printed(seq, 0)
        || !printed(age, 0)
        || !printed(gain, 7)
    {
        return Err(malformed.into());
    }
    fixture::decimal(r)
}

fn verify(history: &str, probe: &str, budget: &str) -> Result<(), String> {
    previous::validate(history)?;
    let p = fixture::inspect(probe)?;
    let measured4 = p.estimates4[4];
    let limit4 = 4 * fixture::decimal(budget)?;
    let (low, high) = fixture::limits();
    // The R8 consistency guard allows 0.00055 ohm for conversion and
    // printing. Its log has 0.001 ohm steps. Reject a budget that spans
    // the entire printable envelope, even after instrument uncertainty.
    let print = 550_000;
    let step = 1_000_000;
    let first = (low - print + step - 1) / step * step;
    let last = (high + print) / step * step;
    let offset4 = 8 * p.uncertainty + 4 * print;
    if limit4 >= (4 * last - measured4).max(measured4 - 4 * first) + offset4 {
        return Err("vacuous comparison budget covers the entire R8 pan range".into());
    }
    let mut n = 0;
    for row in history.lines().filter(|r| r.starts_with("pan RTD: ")) {
        n += 1;
        let value = printed_ohms(row)?;
        let bound4 = (4 * value - measured4).abs() + offset4;
        if bound4 > limit4 {
            let bound = bound4 as f64 / (4 * fixture::SCALE) as f64;
            return Err(format!(
                "J3 snapshot {n} discrepancy bound {bound:.11} ohm exceeds {budget}"
            ));
        }
    }
    if n != 7 {
        return Err("expected seven pan records".into());
    }
    Ok(())
}
fn exercise() {
    previous::self_check();
    let base = fs::read_to_string("synthetic-3100.txt").unwrap();
    let probe = include_str!("synthetic.csv");
    let replay = |fault: usize, code: u16| {
        let mut log = base.clone();
        for seq in 1..=7 {
            let this = if seq == fault || fault == 0 {
                code
            } else {
                8366
            };
            let mut t = 0.;
            let r = unsafe {
                assert_eq!(decode(this, &mut t), 1);
                reported_ohms(this)
            };
            log=log.replacen("pan RTD: simulated",&format!("pan RTD: sample (converting), {t:.2} C, {r:.3} ohm, code {this}, 07h 0x00, spi 1, seq {seq}, age 10 ms | cal uncalibrated gain 1.0000000"),1);
        }
        log
    };
    let good = replay(0, 8366);
    for faulty in [
        good.replace("1.0000000", "1.00000001"),
        good.replace("1.0000000", "1e0"),
        good.replace("24.93 C", "24.9300 C"),
        good.replace("code 8366,", "code +8366,"),
        good.replace("seq 1,", "seq 01,"),
        good.replace("age 10 ms | cal", "age +10 ms | cal"),
        good.replace(" ohm, code", "0 ohm, code"),
    ] {
        assert_ne!(faulty, good);
        previous::validate(&faulty).unwrap();
        assert!(verify(&faulty, probe, "0.5")
            .unwrap_err()
            .contains("printed"));
    }
    for budget in ["1e308", "200", "123.50455", "0", "NaN", "-0.001"] {
        assert!(verify(&good, probe, budget).is_err());
    }
    let r = printed_ohms(good.lines().nth(4).unwrap()).unwrap();
    let boundary = (r - 109_730_000_000).abs() + 20_550_000;
    assert!(verify(&good, probe, &format!("0.{boundary:09}")).is_ok());
    assert!(verify(&good, probe, &format!("0.{:09}", boundary - 1)).is_err());
    println!("Rejected seven altered numeric formats accepted by the earlier history parser, six invalid budgets and a 1 nΩ budget violation.");
    // At 25 C the constructed contact fault produces exactly the good code.
    // At a second known resistance the same shunt gives a different answer.
    let cold = "id,uncertainty,min_element,max_element,R12,R13,R14,R23,R24,R34\nSYNTHETIC,0.01,99.90,100.10,3.50,103.55,103.60,103.65,103.70,3.75\n";
    assert!(verify(&replay(0, 7624), cold, "0.5").is_ok());
    let alias = replay(0, 8211);
    previous::validate(&alias).unwrap();
    assert!(verify(&alias, cold, "0.5")
        .unwrap_err()
        .contains("discrepancy"));
    println!(
        "Second synthetic reference rejected the contact fault that exactly matched the first."
    );
    assert!(verify(&good, probe, "0.5").is_ok());
    assert!(verify(
        &good.replace("age 10 ms | cal", "age 101 ms | cal"),
        probe,
        "0.5"
    )
    .is_err());
    assert!(verify(&good, probe, "NaN").is_err());
    // Nominal 25 C codes from results.tsv for bridges 1-2,3-4, leakage, and a shunted RTD.
    let mut count = 0;
    for code in [8434, 8437, 9307, 8237] {
        for step in 1..=7 {
            let log = replay(step, code);
            previous::validate(&log).unwrap();
            assert!(verify(&log, probe, "0.5")
                .unwrap_err()
                .contains("discrepancy"));
            count += 1;
        }
    }
    println!("321 prior mutations rejected. {count} additional synthetic discrepancies passed the prior screen and failed the independent resistance check.");
}
fn main() -> Result<(), String> {
    exercise();
    let args = env::args().collect::<Vec<_>>();
    match args.as_slice() {
        [_] => Ok(()),
        [_, probe, history, limit] => {
            let data = fs::read_to_string(probe).map_err(|e| e.to_string())?;
            if fixture::inspect(&data)?
                .id
                .eq_ignore_ascii_case("synthetic")
            {
                return Err("synthetic data cannot support an external history".into());
            }
            verify(
                &fs::read_to_string(history).map_err(|e| e.to_string())?,
                &data,
                limit,
            )?;
            println!("J3 saved data agree within the supplied budget. Fixture evidence only.");
            Ok(())
        }
        _ => Err("expected either no inputs or probe, history and resistance budget".into()),
    }
}
