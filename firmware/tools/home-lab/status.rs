// One read-only diagnostic request per invocation. No reset, fan override or PWM commands.
mod fixture;
use std::{
    env,
    fs::OpenOptions,
    io::{self, Read, Write},
    process::Command,
    time::{Duration, Instant, SystemTime, UNIX_EPOCH},
};
const KEYS: [&str; 9] = [
    "state ",
    "TCA9555 0x20 raw ",
    "TCA9555 keeper",
    "pan RTD:",
    "food probe J9:",
    "NTC ADC mV:",
    "blower J10:",
    "face fan J15:",
    "UI:",
];
#[derive(Default)]
struct Snapshot {
    lines: Vec<String>,
}
impl Snapshot {
    fn add(&mut self, line: &str) -> bool {
        let Some((_, body)) = line.split_once("diag: ") else {
            return false;
        };
        let clean: String = body
            .split('\x1b')
            .next()
            .unwrap()
            .chars()
            .filter(|c| !c.is_control())
            .collect();
        if clean.starts_with(KEYS[0]) {
            self.lines.clear()
        }
        if KEYS
            .get(self.lines.len())
            .is_some_and(|key| clean.starts_with(key))
        {
            self.lines.push(clean)
        }
        self.lines.len() == KEYS.len()
    }
}
struct Port(String, String);
impl Drop for Port {
    fn drop(&mut self) {
        let _ = Command::new("stty").args(["-f", &self.0, &self.1]).status();
    }
}
fn main() -> Result<(), Box<dyn std::error::Error>> {
    let args: Vec<_> = env::args().collect();
    if args.len() == 3 && args[1] == "--check-ntc" {
        let file = std::path::Path::new(&args[2]);
        if !file.is_file() {
            return Err("expected a regular history file".into());
        }
        fixture::check(&std::fs::read_to_string(file)?)?;
        println!("J1/J2 fixture pattern matched. Check the other faults separately. No operating release.");
        return Ok(());
    }
    if args.len() != 3 || !args[1].starts_with("/dev/cu.usbmodem") || args[1][5..].contains('/') {
        return Err(
            "usage: status /dev/cu.usbmodem… HISTORY.log or status --check-ntc HISTORY.log".into(),
        );
    }
    let port = &args[1];
    let mut dev = OpenOptions::new().read(true).write(true).open(port)?;
    let saved = Command::new("stty").args(["-f", port, "-g"]).output()?;
    if !saved.status.success() {
        return Err("cannot inspect serial port".into());
    }
    let _restore = Port(
        port.clone(),
        String::from_utf8(saved.stdout)?.trim().to_owned(),
    );
    if !Command::new("stty")
        .args([
            "-f", port, "raw", "-echo", "115200", "min", "0", "time", "2",
        ])
        .status()?
        .success()
    {
        return Err("serial setup failed".into());
    }
    // Discard stale responses. Append a NUL to invalidate any unfinished console command.
    let mut buf = [0; 1024];
    let start = Instant::now();
    while dev.read(&mut buf)? > 0 {
        if start.elapsed() > Duration::from_secs(2) {
            return Err("console busy".into());
        }
    }
    dev.write_all(b"\0\ndiag status\n")?;
    let mut snap = Snapshot::default();
    let mut line = Vec::new();
    let start = Instant::now();
    while start.elapsed() < Duration::from_secs(6) {
        let n = dev.read(&mut buf)?;
        for &ch in &buf[..n] {
            if ch != b'\n' {
                line.push(ch);
                if line.len() > 4096 {
                    return Err("overlong response".into());
                }
                continue;
            }
            let done = snap.add(&String::from_utf8_lossy(&line));
            line.clear();
            if done {
                let record = format!(
                    "--- {} UTC epoch seconds {} ---\n{}\n",
                    SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs(),
                    port,
                    snap.lines.join("\n")
                );
                let mut file = OpenOptions::new()
                    .create(true)
                    .append(true)
                    .open(&args[2])?;
                if !file.metadata()?.is_file() {
                    return Err("expected regular history file".into());
                }
                file.write_all(record.as_bytes())?;
                io::stdout().write_all(record.as_bytes())?;
                return Ok(());
            }
        }
    }
    Err(format!(
        "incomplete snapshot ({}/{}), no entry saved",
        snap.lines.len(),
        KEYS.len()
    )
    .into())
}
#[test]
fn snapshots() {
    let mut s = Snapshot::default();
    assert!(!s.add("diag: UI: stale"));
    assert!(!s.add("diag: state previous"));
    assert!(!s.add("unrelated"));
    for (i, k) in KEYS.iter().enumerate() {
        assert_eq!(s.add(&format!("I (200) diag: {k}test\x1b[0m")), i == 8)
    }
    assert_eq!(s.lines[0], "state test");
    assert!(!s.add("diag: state next"));
    assert!(!s.add("diag: UI: missing sensors"));
}
