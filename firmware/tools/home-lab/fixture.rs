// Offline screen for four static J1 loads on a disconnected, inhibited controller.
// P13 reports the OR of hot and open. It is diagnostic only under the imposed loads.
use super::KEYS;

type Check<T> = Result<T, &'static str>;

fn number(s: &str) -> Check<f64> {
    s.parse::<f64>()
        .ok()
        .filter(|x| x.is_finite())
        .ok_or("missing or non-finite voltage")
}

fn inputs(row: &str, open: bool) -> Check<()> {
    let fields: Vec<_> = row.split_whitespace().collect();
    let ["TCA9555", "0x20", "raw", hex, "fresh", "age", age, "ms", "|", "rail_ok", "1", "sup_run_ok", _, "rtd_drdy", _, "latched_fault", _, "rtd_fault", _, "hs_fault", "0", "coil_fault", coil, "blw_pg", _] =
        fields[..]
    else {
        return Err("check expander freshness, rail and heatsink feedback");
    };
    if !matches!(age.parse::<u32>(), Ok(0..=50)) {
        return Err("expander older than 50 ms");
    }
    let raw = hex
        .strip_prefix("0x")
        .filter(|s| s.len() == 4)
        .and_then(|s| u16::from_str_radix(s, 16).ok())
        .ok_or("invalid input word")?;
    // U8 P02 RAIL_OK, P12 HS_FAULT, P13 COIL_FAULT. Recheck the raw pins.
    let expected = if open { 0x0804 } else { 0x0004 };
    if raw & 0x0c04 != expected || coil != if open { "1" } else { "0" } {
        return Err("unexpected P02/P12/P13 pattern or decoded coil fault");
    }
    Ok(())
}

fn sample(lines: &[&str], step: usize) -> Check<()> {
    if !lines
        .iter()
        .zip(KEYS)
        .all(|(row, key)| row.starts_with(key))
    {
        return Err("wrong record order or diagnostic format");
    }
    let state: Vec<_> = lines[0].split(" | ").collect();
    if state.len() != 4
        || state[3] != "mode INHIBITED"
        || !matches!(
            state[1],
            "RUN_EN low 1, killed 0" | "RUN_EN low 1, killed 1"
        )
    {
        return Err("require INHIBITED status and RUN_EN reported low");
    }
    inputs(lines[1], step == 2)?;
    let (_, temps) = lines[4]
        .split_once(" | sink ok ")
        .ok_or("check J2 status")?;
    let (sink, coil) = temps
        .split_once(" C, coil ")
        .ok_or("missing thermistor status")?;
    let (coil, _) = coil.split_once(" C, rim ").ok_or("missing coil reading")?;
    let (kind, degrees) = coil.split_once(' ').ok_or("missing coil status")?;
    let adc = lines[5]
        .strip_prefix("NTC ADC mV: hs ")
        .ok_or("missing fresh ADC frame")?;
    let (hs, rest) = adc.split_once(", coil ").ok_or("missing coil sample")?;
    let mv = number(rest.split_once(", bay ").ok_or("incomplete ADC record")?.0)?;
    if !(1991.0..=2342.0).contains(&number(hs)?) || !(41.5..=59.4).contains(&number(sink)?) {
        return Err("check J2 33 kΩ fixture, rail and heatsink channel");
    }
    match step {
        0 | 3
            if kind == "ok"
                && (2339.0..=2728.0).contains(&mv)
                && (41.4..=58.0).contains(&number(degrees)?) =>
        {
            Ok(())
        }
        0 | 3 => Err("check J1 33 kΩ fixture and return to baseline"),
        // Above calibration full scale the voltage is only an indication.
        // The raw fault bit and the known loads distinguish these two checks.
        1 | 2
            if (2900.0..=3300.0).contains(&mv)
                && kind == "cold/open"
                && (degrees.eq_ignore_ascii_case("nan")
                    || degrees.eq_ignore_ascii_case("-nan")
                    || degrees == "32.2") =>
        {
            Ok(())
        }
        1 | 2
            if (2750.0..2900.0).contains(&mv)
                && kind == "ok"
                && (32.0..=42.0).contains(&number(degrees)?) =>
        {
            Ok(())
        }
        _ => Err("unexpected cold or open response, check the fixture and ADC separately"),
    }
}

pub fn check(log: &str) -> Result<(), String> {
    let rows: Vec<_> = log.lines().collect();
    const N: usize = KEYS.len() + 1;
    if rows.len() != 4 * N {
        return Err("use a new log with exactly four complete snapshots".into());
    }
    let mut last = 0;
    let mut port = None;
    for (step, block) in rows.chunks_exact(N).enumerate() {
        let words: Vec<_> = block[0].split_whitespace().collect();
        let ["---", stamp, "UTC", "epoch", "seconds", device, "---"] = words[..] else {
            return Err("invalid capture header".into());
        };
        let epoch = stamp.parse::<u64>().map_err(|_| "invalid timestamp")?;
        if epoch <= last
            || !device.starts_with("/dev/cu.usbmodem")
            || port.is_some_and(|p| p != device)
        {
            return Err("require one USB port with increasing timestamps".into());
        }
        last = epoch;
        port = Some(device);
        sample(&block[1..], step).map_err(|why| {
            format!(
                "snapshot {} ({}) failed — {why}",
                step + 1,
                ["33 kΩ", "100 kΩ", "open", "33 kΩ"][step]
            )
        })?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    fn log() -> String {
        let mut text = String::new();
        for i in 1..=4 {
            let (status, mv) = match i {
                2 => ("cold/open 32.2", "3003.6"),
                3 => ("cold/open nan", "3300.0"),
                _ => ("ok 50.1", "2535.6"),
            };
            let coil = u16::from(i == 3);
            let raw = 4 | coil << 11;
            let mut snap = super::super::Snapshot::default();
            for body in [
                "state INIT, fault NONE (0) | RUN_EN low 1, killed 0 | monitor stack min free 800 B | mode INHIBITED".to_string(),
                format!("TCA9555 0x20 raw 0x{raw:04X} fresh age 20 ms | rail_ok 1 sup_run_ok 0 rtd_drdy 0 latched_fault 1 rtd_fault 0 hs_fault 0 coil_fault {coil} blw_pg unknown"),
                "TCA9555 keeper (F5): latch_ok 1".into(), "pan RTD: sample".into(),
                format!("food probe J9: absent nan C | sink ok 51.0 C, coil {status} C, rim ok 70.0 C"),
                format!("NTC ADC mV: hs 2168.2, coil {mv}, bay 2000.0, rim 2000.0"),
                "blower J10: idle".into(),"face fan J15: idle".into(),"UI: ABSENT".into()
            ] {snap.add(&format!("I (234) diag: {body}"));}
            text += &format!(
                "--- {i} UTC epoch seconds /dev/cu.usbmodem101 ---\n{}\n",
                snap.lines.join("\n")
            );
        }
        text
    }
    #[test]
    fn captures_and_low_rail() {
        check(&log()).unwrap();
        check(
            &log()
                .replace("cold/open 32.2", "ok 33.5")
                .replace("3003.6", "2840.0"),
        )
        .unwrap();
    }
    #[test]
    fn reject_bad_history() {
        let good = log();
        for (before, after) in [
            ("INHIBITED", "OTHER"),
            ("RUN_EN low 1", "RUN_EN low 0"),
            ("fresh", "STALE"),
            ("age 20", "age 51"),
            ("0x0804", "0x0004"),
            ("0x0004", "0x0404"),
            ("0x0004", "0x0000"),
            ("coil_fault 1", "coil_fault 0"),
            ("coil_fault 0", "coil_fault 1"),
            ("hs_fault 0", "hs_fault 1"),
            ("sink ok", "sink invalid"),
            ("2535.6", "2168.2"),
            ("2168.2", "NaN"),
            ("3003.6", "2535.6"),
            ("3003.6", "4000.0"),
            ("cold/open 32.2", "cold/open 100.0"),
            ("--- 4", "--- 2"),
            ("modem101", "modem102"),
            ("UI: ABSENT\n", ""),
            ("pan RTD:", "blower J10:"),
        ] {
            assert!(
                check(&good.replacen(before, after, 1)).is_err(),
                "{before} -> {after}"
            );
        }
        assert!(check(&good.replacen("2535.6", "3003.6", 2)).is_err());
        assert!(check(&good.lines().take(30).collect::<Vec<_>>().join("\n")).is_err());
        let last = good.rfind("2535.6").unwrap();
        assert!(check(&format!("{}0001.0{}", &good[..last], &good[last + 6..])).is_err());
    }
}
