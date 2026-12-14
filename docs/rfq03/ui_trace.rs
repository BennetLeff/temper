//! Offline screen of a contiguous low-voltage UI-K3 logic trace. The time
//! column uses ns. Other columns hold sampled pin levels after each change.
//! Select order: EXP, OLED, TMAG, TMP. A zero is active on each pin.
use std::{env, fs, process::ExitCode};
const HEADER: &str = "ns,sck,exp_n,oled_n,tmag_n,tmp_n";
const PARK: [bool; 5] = [false, true, false, true, true];
#[derive(Default, Clone, Copy)]
struct Pulse {
    start: u64,
    rises: u32,
    last_rise: u64,
    last_fall: u64,
}
fn inspect(csv: &str) -> Result<[usize; 4], String> {
    let mut rows = csv.lines();
    if rows.next() != Some(HEADER) {
        return Err(format!("expected {HEADER}"));
    }
    let mut last = None;
    let mut prev = PARK;
    let mut overlap = None;
    let mut frames = [0usize; 4];
    let mut active = [Pulse::default(); 4];
    for (i, line) in rows.enumerate() {
        let err = |msg: &str| format!("line {}: {msg}", i + 2);
        let mut cells = line.split(',');
        let ns = cells
            .next()
            .and_then(|s| s.parse::<u64>().ok())
            .ok_or_else(|| err("timestamp"))?;
        let mut row = [false; 5];
        for v in &mut row {
            *v = match cells.next() {
                Some("0") => false,
                Some("1") => true,
                _ => return Err(err("expected digital level")),
            };
        }
        if cells.next().is_some() {
            return Err(err("unexpected field"));
        }
        if last.is_none() && row != PARK {
            return Err(err("begin at parked bus"));
        }
        if last.is_some_and(|time| time >= ns) {
            return Err(err("non-increasing timestamp"));
        }
        last = Some(ns);
        if (!row[3] || !row[4]) && (!row[1] || !row[2] || (!row[3] && !row[4])) {
            return Err(err("overlapping sensor select"));
        }
        if row[1..] != prev[1..] && (prev[0] || row[0]) {
            return Err(err("CS changed on or during high clock"));
        }
        // Firmware holds both lines low at idle clock before transferring
        // ownership in either direction. Simultaneous edges cannot prove this.
        if row[1] != prev[1] && (prev[2] || row[2]) {
            return Err(err("missing overlap at expander select"));
        }
        if !row[1] && !row[2] {
            overlap.get_or_insert(ns);
        } else if let Some(start) = overlap.take() {
            if ns - start < 1000 {
                return Err(err("short overlap at expander select"));
            }
        }
        for j in 0..4 {
            if prev[j + 1] == row[j + 1] {
                continue;
            }
            let p = &mut active[j];
            if !row[j + 1] {
                *p = Pulse {
                    start: ns,
                    ..Pulse::default()
                };
                continue;
            }
            let valid = match j {
                0 => matches!(p.rises, 24 | 32),
                1 => p.rises % 8 == 0 && p.rises <= 1024, // zero is a mask-only pulse
                2 => p.rises == 32,
                _ => p.rises == 16,
            };
            if !valid {
                return Err(err("unexpected frame length"));
            }
            if p.rises == 0 {
                continue;
            }
            if ns - p.last_fall < [600, 0, 1000, 1000][j] {
                return Err(err("short post-clock hold"));
            }
            frames[j] += 1;
        }
        if row[0] != prev[0] {
            let mut selected = (0..4).filter(|j| !row[j + 1]);
            let j = selected.next().ok_or_else(|| err("clock without owner"))?;
            if selected.next().is_some() {
                return Err(err("clock during CS handoff"));
            }
            let p = &mut active[j];
            if row[0] {
                if p.rises == 0 && j >= 2 && ns - p.start < 1000 {
                    return Err(err("sensor setup below 1 us"));
                }
                if p.rises != 0 && ns - p.last_rise < [200, 125, 400, 400][j] {
                    return Err(err("clock above screen limit"));
                }
                if p.rises >= 1024 {
                    return Err(err("oversize frame"));
                }
                p.rises += 1;
                p.last_rise = ns;
            } else {
                p.last_fall = ns;
            }
        }
        prev = row;
    }
    if prev != PARK || active[1].rises != 0 {
        return Err("end after the last clocked frame, in park".into());
    }
    if frames.contains(&0) {
        return Err("need clocked data from all four devices".into());
    }
    Ok(frames)
}
fn main() -> ExitCode {
    let args: Vec<_> = env::args().collect();
    if args.len() != 2 {
        eprintln!("usage: ui_trace capture.csv");
        return ExitCode::FAILURE;
    }
    let check = fs::read_to_string(&args[1])
        .map_err(|e| e.to_string())
        .and_then(|s| inspect(&s));
    match check {
        Err(e) => {
            eprintln!("HOLD: {e}");
            ExitCode::FAILURE
        }
        Ok([a, b, c, d]) => {
            println!("Screened {a} expander, {b} display, {c} Hall and {d} temperature frames. Timing uncertainty and release remain open.");
            ExitCode::SUCCESS
        }
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    fn fixture(lengths: [u32; 4], setup: u64, hold: u64) -> String {
        let mut s = format!("{HEADER}\n0,0,1,0,1,1\n");
        let mut time = 0;
        let mut push = |dt, levels: &str| {
            time += dt;
            s.push_str(&format!("{time},{levels}\n"))
        };
        for (j, n) in lengths.iter().enumerate() {
            let pins = ["0,1,1,1", "1,0,1,1", "1,1,0,1", "1,1,1,0"][j];
            if j == 0 {
                push(1000, "0,0,0,1,1")
            } else {
                push(1000, "0,1,1,1,1")
            }
            push(1000, &format!("0,{pins}"));
            for i in 0..*n {
                push(if i == 0 { setup } else { 500 }, &format!("1,{pins}"));
                push(500, &format!("0,{pins}"));
            }
            push(hold, if j == 0 { "0,0,0,1,1" } else { "0,1,1,1,1" });
            push(1000, "0,1,0,1,1");
        }
        s
    }
    #[test]
    fn boundary() {
        let lengths = [24, 1024, 32, 16];
        assert_eq!(inspect(&fixture(lengths, 1000, 1000)).unwrap(), [1; 4]);
        assert!(inspect(&fixture(lengths, 999, 1000))
            .unwrap_err()
            .contains("setup"));
        assert!(inspect(&fixture(lengths, 1000, 999))
            .unwrap_err()
            .contains("hold"));
        assert!(inspect(&fixture(lengths, 1000, 599))
            .unwrap_err()
            .contains("hold"));
    }
    #[test]
    fn bad_frames() {
        for lengths in [
            [23, 8, 32, 16],
            [24, 1032, 32, 16],
            [32, 8, 0, 16],
            [32, 8, 33, 16],
            [24, 8, 32, 15],
            [24, 0, 32, 16],
        ] {
            assert!(inspect(&fixture(lengths, 2000, 2000)).is_err());
        }
    }
    #[test]
    fn expander_overlap() {
        let ok = fixture([24, 8, 32, 16], 1000, 1000);
        // Entry and return must each have their own masked interval. Extra
        // samples at unchanged levels must not reset the start of that interval.
        for start in [1000u64, 27500] {
            let edge = format!("{start},0,0,0,1,1\n");
            let sample = format!("{},0,0,0,1,1\n", start + 1);
            assert!(ok.contains(&edge));
            assert!(inspect(&ok.replace(&edge, &format!("{edge}{sample}"))).is_ok());
            for (replacement, message) in
                [("", "missing overlap"), (sample.as_str(), "short overlap")]
            {
                let broken = ok.replace(&edge, replacement);
                assert!(inspect(&broken).unwrap_err().contains(message));
            }
        }
    }
    #[test]
    fn malformed() {
        let ok = fixture([32, 8, 32, 16], 2000, 2000);
        assert!(inspect(&ok).is_ok());
        for bad in [
            ok.replace("1,1,0,1", "1,1,0,0"),
            ok.replace("1000,0,0,0,1,1", "0,0,0,0,1,1"),
            ok.replace("0,0,0,1,1\n", "1,0,0,1,1\n"),
            ok.replace(HEADER, ""),
            ok.replace(",1,0,1,1", ",1,x,1,1"),
        ] {
            assert!(bad != ok && inspect(&bad).is_err());
        }
    }
}
