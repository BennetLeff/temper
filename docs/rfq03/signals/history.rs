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

fn verify(history: &str, probe: &str, limit: f64) -> Result<(), String> {
    previous::validate(history)?;
    let (estimates, uncertainty) = fixture::inspect(probe)?;
    let measured = estimates[4];
    if !limit.is_finite() || limit <= 0. {
        return Err("invalid comparison budget in ohms".into());
    }
    let mut n = 0;
    for row in history.lines().filter(|r| r.starts_with("pan RTD: ")) {
        n += 1;
        let value = row
            .split_once(" C, ")
            .and_then(|(_, s)| s.split_once(" ohm, code "))
            .and_then(|(r, _)| r.parse::<f64>().ok())
            .ok_or("missing pan resistance")?;
        let bound = (value - measured).abs() + 2. * uncertainty + 0.00055;
        if !bound.is_finite() || bound > limit {
            return Err(format!(
                "J3 snapshot {n} discrepancy bound {bound:.5} ohm exceeds {limit:.5}"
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
    // At 25 C the constructed contact fault produces exactly the good code.
    // At a second known resistance the same shunt gives a different answer.
    let cold = "id,uncertainty,min_element,max_element,R12,R13,R14,R23,R24,R34\nSYNTHETIC,0.01,99.90,100.10,3.50,103.55,103.60,103.65,103.70,3.75\n";
    assert!(verify(&replay(0, 7624), cold, 0.5).is_ok());
    let alias = replay(0, 8211);
    previous::validate(&alias).unwrap();
    assert!(verify(&alias, cold, 0.5)
        .unwrap_err()
        .contains("discrepancy"));
    println!(
        "Second synthetic reference rejected the contact fault that exactly matched the first."
    );
    assert!(verify(&good, probe, 0.5).is_ok());
    assert!(verify(
        &good.replace("age 10 ms | cal", "age 101 ms | cal"),
        probe,
        0.5
    )
    .is_err());
    assert!(verify(&good, probe, f64::NAN).is_err());
    // Nominal 25 C codes from results.tsv for bridges 1-2,3-4, leakage, and a shunted RTD.
    let mut count = 0;
    for code in [8434, 8437, 9307, 8237] {
        for step in 1..=7 {
            let log = replay(step, code);
            previous::validate(&log).unwrap();
            assert!(verify(&log, probe, 0.5)
                .unwrap_err()
                .contains("discrepancy"));
            count += 1;
        }
    }
    println!("321 prior mutations rejected. {count} additional synthetic discrepancies passed the prior screen and failed the independent resistance check.");
}
fn main() -> Result<(), String> {
    exercise();
    if let [_, probe, history, limit] = env::args().collect::<Vec<_>>().as_slice() {
        let data = fs::read_to_string(probe).map_err(|e| e.to_string())?;
        if data.lines().nth(1).unwrap_or("").starts_with("SYNTHETIC,") {
            return Err("synthetic data cannot support an external history".into());
        }
        verify(
            &fs::read_to_string(history).map_err(|e| e.to_string())?,
            &data,
            limit.parse::<f64>().map_err(|e| e.to_string())?,
        )?;
        println!("J3 saved data agree within the supplied budget. Fixture evidence only.");
    }
    Ok(())
}
