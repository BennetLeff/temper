// Renders PROCEDURE.md from procedure.tmpl.md and checks what it prints.
//
// Step actions and expected signatures come from the very stimuli and readings the model
// simulated. Connector pins and polarities come from netlist nets. Numbers are computed
// here from inventory values, or parsed from the other folders' files, or are constants
// below with a floor or ceiling in `check_values`. The template carries prose only;
// `lint` rejects a number, polarity, command state or signature name typed into it.

use super::*;

const DL_WAIT_S: f64 = 60.0;
const DL_PASS_V: f64 = 5.0;
const LATCH_OFF_S: f64 = 2.0;
const RING_PASS_US: f64 = 100.0;
const RING_STOP_US: f64 = 120.0;
const STOP_WAIT_US: f64 = 150.0;
const MIRROR_LATCH_MS: f64 = 150.0;
const BOX_SUPERVISOR_V: f64 = 3.08;
const BOX_SCOPE_V: f64 = 3.05;
const RELEASE_ACCEPT_MS: f64 = 40.0;
const RELEASE_REPORT_MS: f64 = 30.0;
const KEL_A: f64 = 5.0;
const KEL_V_LIMIT: f64 = 3.0;
const KEL_ON_S: f64 = 20.0;
const LIM_3V3_A: f64 = 0.2;
const LIM_FIELD_A: f64 = 0.5;
const FIELD_STOP_A: f64 = 0.3;
// Stages 4-5 add K3 and lamp H1 to the field supply.
const LIM_FIELD4_A: f64 = 0.6;
const FIELD4_STOP_A: f64 = 0.5;
const LIM_J414_A: f64 = 0.005;
const BUS_LIM_DC_A: f64 = 0.1;
const LOW_V: f64 = 12.0;
const LOW_LIM_A: f64 = 0.5;
const BUS_LIM_A: f64 = 4.0;
const HV_V: f64 = 170.0;
const HV_LIM_A: f64 = 2.0;
const PWM_HZ: f64 = 60e3;
const J1_LIMIT_A: f64 = 10.0; // ../sourcing
const START_MIN_V: f64 = 110.0; // measured line before a mains start; K3 is sure only from 106 V
const H1_DEADLINE_S: f64 = 0.5; // lamp still dark: abandon the start
const LOAD_STEPS_A: &[f64] = &[2.5, 5.0, 7.5, 9.5];
const HOLD_MIN: f64 = 15.0;
const TANK_RMS_A: f64 = 15.0; // ../margins, about 1 m/s of air
const TANK_RMS_FAST_A: f64 = 19.0; // ../margins, 3-5 m/s
const AIR_MIN_MS: f64 = 1.0;
const TANK_CREST_A: f64 = 30.0; // stage 5 peak stop: twice the RMS limit
const ISO_SMALL_VA: f64 = 100.0;
const BARRIER_MM: f64 = 4.0;
const OVERLAP_MM: f64 = 25.0;
const LUG_CLEAR_MM: f64 = 50.0;
const PE_MM2: f64 = 2.5;
const PE_OHM: f64 = 0.1;
const COIL_TEST_V: f64 = 1000.0;
const SINK_TEST_V: f64 = 500.0;
const INSUL_MOHM: f64 = 100.0;
const L1_PART_PITCH_MM: f64 = 19.5; // TDK B82726S22*3A020 pin rows
const LINE_MAX_V: f64 = 132.0;
const LIFT_MM: [f64; 2] = [5.0, 20.0];

// supply bands (low, high): PS and regulator data-sheet tolerances
const PS1: (f64, f64) = (14.7, 15.3);
const PS2: (f64, f64) = (23.5, 24.5);
const U26_RAIL: (f64, f64) = (16.575, 17.425);
const SPLIT: (f64, f64) = (1.95, 2.07);
const SPAN_ISO: (f64, f64) = (16.66, 17.16);
const HOT5: (f64, f64) = (4.9, 5.1);

// (spot, limit °C, note)
const TEMPS: &[(&str, f64, &str)] = &[
    ("L1 winding", 90.0, " (chosen)"),
    ("J2, J5, J13, J14, F1 clips", 100.0, " (chosen)"),
    ("C5, C6, C21-C23, C151, C152 case", 85.0, ""),
    ("BR1 case; Q2, Q3, Q5, Q6 body", 100.0, ""),
    ("R10, R12, R18, R20", 110.0, ""),
    ("T1; U26, U41, U42 case", 100.0, " (chosen)"),
    ("U3", 83.0, ""),
    ("air at PS1, PS2", 50.0, ""),
    ("air at K1, K2", 60.0, ""),
    ("coil, barrier plate, pan lug", 100.0, " (chosen)"),
];
const J1_RISE_K: f64 = 30.0;
const HOTSPOT_C: f64 = 105.0;

// Safety rules that must survive any edit of the template.
const REQUIRED: &[&str] = &[
    "Never touch pan, coil, water or thermocouple while J1 or the bus supply is live",
    "A GFCI gives no protection downstream of an isolation transformer",
    "Neither a GFCI nor a transformer protects against touching line and neutral, or bus plus and bus minus, together",
    "Neutral is never switched on this board",
    "Continuous attendance",
    "A second person",
    "Eye protection",
    "extinguisher",
    "Never short TP5 to TP25",
    "Never try a smaller value",
    "never on mains",
    "Do not defeat a GFCI",
    "at least 110 V RMS measured",
    "HOLD low, D&L, never PWM",
];

const SIGNALS: &[(&str, &str)] = &[
    ("pwm_ha", "PWM_HA"),
    ("pwm_la", "PWM_LA"),
    ("pwm_hb", "PWM_HB"),
    ("pwm_lb", "PWM_LB"),
    ("j11_window", "WINDOW"),
    ("j11_hold_a", "HOLD_A"),
    ("j11_hold_b", "HOLD_B"),
    ("permit", "PERMIT"),
    ("j11_fire_a", "FIRE_A"),
    ("j11_fire_b", "FIRE_B"),
];

pub struct Ctx<'a> {
    pub dir: String, // this folder
    pub nl: &'a Netlist,
    pub ohm: &'a HashMap<String, f64>,
    pub mpns: &'a HashMap<String, String>,
    pub steps: &'a [Step],
    pub good: &'a [Vec<(f64, bool)>],
    pub names: &'a [String],
    pub pads: &'a HashMap<String, (f64, f64)>,
    pub board: &'a HashMap<String, String>,
    pub undetected: Vec<String>,
    pub notes: String, // the board's Assembly-notes.md
}

// Values read from other folders, so that a change there fails check.sh.
struct Other {
    r1: f64,
    window: (f64, f64),
    k3_ms: [f64; 4], // limits (min, max), expected (low, high)
    permit_s: f64,
    min_line_v: f64,
    mirror_ms: f64,
    field_a: (f64, f64),
    field_rating: (f64, f64),
    bus: Vec<[f64; 6]>, // line, make at minimum K3 time, make later, after, peak at minimum, peak later
    peak: (f64, f64),   // x line, plus V
    tol: (f64, f64),    // bus after start: minus, plus
    line_peak_a: f64,
    ovp: (f64, f64),
    ring_cross_us: f64,
    ring_end_us: f64,
    l_pan: (f64, f64),
    l_none: f64,
    tank_sim_peak_v: f64,
}

// the RV1 lead pitch the assembly notes ask for
fn rv1_pitch(notes: &str, failures: &mut Vec<String>) -> f64 {
    let flat = notes.split_whitespace().collect::<Vec<_>>().join(" ");
    for phrase in [
        "U70 also fits reversed",
        "without stressing the disc seal",
        "J1 wire entry",
        "nylon standoffs only",
        "at least 4 mm clear of the board",
        "0.47 mm behind the FET tab plane",
        "separate insulator and shoulder bush on each",
    ] {
        if !flat.contains(phrase) {
            failures.push(format!("assembly notes no longer state: {phrase}"));
        }
    }
    let v = nums(flat.split("them to ").nth(1).and_then(|t| t.split(" mm").next()).unwrap_or(""));
    v.first().copied().unwrap_or_else(|| {
        failures.push("cannot read the RV1 forming pitch".into());
        f64::NAN
    })
}

fn nums(s: &str) -> Vec<f64> {
    s.split(|c: char| !(c.is_ascii_digit() || c == '.'))
        .filter_map(|w| w.trim_matches('.').parse().ok())
        .collect()
}

fn read_other(dir: &str, failures: &mut Vec<String>) -> Other {
    let root = format!("{dir}/../..");
    let mut read = |f: &str| {
        fs::read_to_string(format!("{root}/{f}")).unwrap_or_else(|e| {
            failures.push(format!("cannot read {f}: {e}"));
            String::new()
        })
    };
    let pre = read("benchfix/precharge/INTERFACE.md");
    let sourcing = read("benchfix/sourcing/README.md");
    let margins = read("benchfix/margins/README.md");
    let ring = read("shutdown/ring.txt");
    let shut = read("shutdown/README.md");
    let pans = read("shutdown/pans.tsv");
    let boxmd = read("benchio/box.md");
    let copper = read("benchfix/copper/README.md");

    // figures used as constants here must still be stated where they came from
    let squash = |t: &str| t.split_whitespace().collect::<Vec<_>>().join(" ");
    for (name, text, phrase) in [
        ("sourcing", &sourcing, "**Limit 10 A RMS**"),
        ("margins", &margins, "tank <= 15 A rms with about 1 m/s air, <= 19 A with 3-5 m/s"),
        ("margins", &margins, "V(OCP_NODE) - V(OCP_THRESH) = 42.5 to 50 mV"),
        ("margins", &margins, "gate-source within -10 to +19 V including ringing; VDS below 20 V when VGS crosses 4 V"),
        ("margins", &margins, "case rise <= 20 K over adjacent board, peak <= 500 V"),
        ("margins", &margins, "low state spikes < 0.8 V and high state > 2.3 V, or excursions under 4 ns"),
        ("margins", &margins, "< 50 mVpp at the U26 pins"),
        ("margins", &margins, "U3 pass <= 83 C"),
        ("margins", &margins, "`sw_a` at (73,7) and (85,22); `hv_ret` (80,32); `rect_p` (98,27)"),
        ("box.md", &boxmd, "| 24 V, 240 Ω per coil | 227 mA |"),
        ("shutdown", &shut, "59.85–77 µH"),
        ("shutdown", &shut, "311.06–449.50 V"),
        ("copper", &copper, "Nothing is released or ordered"),
        ("precharge", &pre, "GFCI cord set (5 mA, manual reset) - lockable 2-pole disconnect - J1"),
        ("precharge", &pre, "Do not defeat the GFCI"),
    ] {
        if !squash(text).contains(&squash(phrase)) {
            failures.push(format!("{name} no longer states: {phrase}"));
        }
    }

    // the numbers in table cell `cell` of the row starting with `key`, or after `key` in running text
    let mut grab = |text: &str, key: &str, cell: Option<usize>, want: usize| -> Vec<f64> {
        let line = text.lines().find(|l| if cell.is_some() { l.starts_with(key) } else { l.contains(key) }).unwrap_or("");
        let part = match cell {
            Some(c) => line.split('|').nth(c).unwrap_or(""),
            None => line.split(key).nth(1).unwrap_or(""),
        };
        let v = nums(part);
        if v.len() < want {
            failures.push(format!("cannot read {want} number(s) at \"{key}\""));
            return vec![f64::NAN; want];
        }
        v
    };
    let r1 = grab(&pre, "[ R1 ", None, 1)[0];
    let w = grab(&pre, "| R1 resistance, K3 released", Some(2), 2);
    let k = grab(&pre, "| K2 aux (13-14) closing to K3 aux", Some(2), 4);
    let permit_s = grab(&pre, "| Earliest PERMIT / PWM", Some(2), 1)[0];
    let min_line_v = grab(&pre, "| Lowest line voltage", Some(2), 1)[0];
    let peak = grab(&pre, "| Bus peak during a start", Some(2), 2);
    let line_peak_a = grab(&pre, "| Peak line current at K3 make", Some(2), 1)[0];
    let tol = grab(&pre, "| Bus 0.5 s after start", Some(2), 3);
    let bus = ["120", "132"]
        .iter()
        .map(|v| {
            let key = format!("| {v} |");
            let mut row = [v.parse().unwrap(); 6];
            for c in 2..7 {
                row[c - 1] = grab(&pre, &key, Some(c), 1)[0];
            }
            row
        })
        .collect();
    let field_a = grab(&pre, "| FIELD_24 current with K1, K2, K3 and H1 on", Some(2), 2);
    let field_rating = grab(&pre, "| FIELD_24 supply rating", Some(2), 2);
    let mirror_ms = grab(&pre, "; allow ", None, 1)[0];
    let flat = squash(&pre);
    let ovp = nums(flat.split("OVP trips at ").nth(1).and_then(|t| t.split(" V").next()).unwrap_or(""));
    // the worst of every sweep the shutdown study ran
    let worst = |key: &str| {
        ring.lines().filter(|l| l.contains("2.91 A crossing")).filter_map(|l| nums(l.split(key).nth(1)?).first().copied()).fold(f64::NAN, f64::max)
    };
    let (ring_cross_us, ring_end_us) = (worst("A crossing "), worst("conduction end "));
    let ls: Vec<f64> = pans.lines().skip(1).filter_map(|l| l.split('\t').nth(2)?.parse().ok()).collect();
    if ovp.len() < 2 || ls.is_empty() || r1.is_nan() {
        failures.push("cannot read OVP band, pan inductances or R1".into());
    }
    Other {
        r1,
        window: (w[0], w[1]),
        k3_ms: [k[0], k[1], k[2], k[3]],
        permit_s,
        min_line_v,
        mirror_ms,
        field_a: (field_a[0], field_a[1]),
        field_rating: (field_rating[0], field_rating[1]),
        bus,
        peak: (peak[0], peak[1]),
        tol: (tol[1], tol[2]),
        line_peak_a,
        ovp: (ovp.first().copied().unwrap_or(f64::NAN), ovp.get(1).copied().unwrap_or(f64::NAN)),
        ring_cross_us,
        ring_end_us,
        l_pan: (
            ls.iter().copied().fold(f64::INFINITY, f64::min) * 1e-6,
            ls.iter().copied().fold(0.0, f64::max) * 1e-6,
        ),
        l_none: 77e-6,
        tank_sim_peak_v: 449.5,
    }
}

fn n(v: f64, d: usize) -> String {
    let v = if v.abs() < 5e-9 { 0.0 } else { v };
    format!("{v:.d$}").replace('-', "−")
}
// shortest form: 5, 2.5, 0.1
fn g(v: f64) -> String {
    format!("{v}").replace('-', "−")
}
pub fn kohm(r: f64) -> String {
    if r >= 1e6 {
        format!("{} MΩ", g((r / 1e4).round() / 100.0))
    } else if r >= 1e3 {
        format!("{} kΩ", g((r / 1e2).round() / 10.0))
    } else {
        format!("{} Ω", g(r.round()))
    }
}
fn cap(s: &str) -> String {
    let mut c = s.chars();
    match c.next() {
        Some(f) => f.to_uppercase().collect::<String>() + c.as_str(),
        None => String::new(),
    }
}

impl Ctx<'_> {
    // ---------------------------------------------------------------- netlist helpers
    fn net_of(&self, pad: &str) -> &str {
        let (r, p) = pad.split_once('.').unwrap();
        &self.nl.nets[self.nl.pins[&(r.to_string(), p.to_string())]]
    }
    // Connector pins on a net, e.g. "J8" for bus_p or "J4.9" for permit.
    fn jacks(&self, net: &str) -> Vec<String> {
        let id = self.nl.nets.iter().position(|x| x == net).unwrap_or_else(|| panic!("no net {net}"));
        let mut v: Vec<(u32, u32, String)> = self
            .nl
            .pins
            .iter()
            .filter(|((r, _), &k)| k == id && r.starts_with('J'))
            .map(|((r, p), _)| {
                let single = self.nl.pins.keys().filter(|(x, _)| x == r).count() == 1;
                let name = if single { r.clone() } else { format!("{r}.{p}") };
                (r[1..].parse().unwrap(), p.parse().unwrap(), name)
            })
            .collect();
        v.sort();
        v.into_iter().map(|x| x.2).collect()
    }
    fn jack(&self, net: &str) -> String {
        self.jacks(net).first().cloned().unwrap_or_else(|| panic!("no connector on {net}"))
    }

    // Resistance between two nets through fitted resistors only.
    fn resistance(&self, a: &str, b: &str, without: &[&str]) -> f64 {
        let id = |s: &str| self.nl.nets.iter().position(|x| x == s).unwrap_or_else(|| panic!("no net {s}"));
        let (a, b) = (id(a), id(b));
        let mut edges: Vec<(usize, usize, f64)> = self
            .ohm
            .iter()
            .filter(|(r, _)| r.starts_with('R') && r.as_str() != "R5" && !without.contains(&r.as_str()))
            .filter_map(|(r, &o)| {
                let p = |k: &str| self.nl.pins.get(&(r.clone(), k.to_string())).copied();
                Some((p("1")?, p("2")?, 1.0 / o.max(0.01)))
            })
            .collect();
        // the 1 milliohm shunt joins the hot ground to hv_ret
        let shunt: Vec<usize> = self.nl.pins.iter().filter(|((r, _), _)| r == "R5").map(|x| *x.1).collect();
        for w in shunt.windows(2) {
            if w[0] != w[1] {
                edges.push((w[0], w[1], 1e3));
            }
        }
        // node voltages with a = 1 V, b = 0 V
        let mut comp = vec![a];
        let mut k = 0;
        while k < comp.len() {
            let u = comp[k];
            k += 1;
            if u == b {
                continue;
            }
            for &(x, y, _) in &edges {
                for (p, q) in [(x, y), (y, x)] {
                    if p == u && !comp.contains(&q) {
                        comp.push(q);
                    }
                }
            }
        }
        comp.sort();
        let free: Vec<usize> = comp.iter().copied().filter(|&u| u != a && u != b).collect();
        let m = free.len();
        let mut mx = vec![0.0; m * (m + 1)];
        for (i, &u) in free.iter().enumerate() {
            for &(x, y, gg) in &edges {
                for (p, q) in [(x, y), (y, x)] {
                    if p != u || q == u {
                        continue;
                    }
                    mx[i * (m + 1) + i] += gg;
                    if q == a {
                        mx[i * (m + 1) + m] += gg;
                    } else if let Some(j) = free.iter().position(|&w| w == q) {
                        mx[i * (m + 1) + j] -= gg;
                    }
                }
            }
        }
        for c in 0..m {
            for r in 0..m {
                let piv = mx[c * (m + 1) + c];
                if r != c && piv != 0.0 {
                    let f = mx[r * (m + 1) + c] / piv;
                    for j in c..=m {
                        mx[r * (m + 1) + j] -= f * mx[c * (m + 1) + j];
                    }
                }
            }
        }
        let val = |w: usize| {
            if w == a {
                1.0
            } else if let Some(i) = free.iter().position(|&x| x == w) {
                let d = mx[i * (m + 1) + i];
                if d == 0.0 {
                    1.0
                } else {
                    mx[i * (m + 1) + m] / d
                }
            } else {
                0.0
            }
        };
        let mut current = 0.0;
        for &(x, y, gg) in &edges {
            for (p, q) in [(x, y), (y, x)] {
                if p == a && q != a {
                    current += gg * (1.0 - val(q));
                }
            }
        }
        // round away solver noise so the text does not depend on hash order
        (1.0 / current * 1e3).round() / 1e3
    }

    fn r(&self, name: &str) -> f64 {
        self.ohm[name]
    }
    fn vsense_ratio(&self) -> f64 {
        let top: f64 = ["R26", "R27", "R28", "R29"].iter().map(|r| self.r(r)).sum();
        self.r("R30") / (top + self.r("R30"))
    }
    fn ct_gain(&self) -> f64 {
        self.r("R39") / 100.0 // volts per amp of tank current, 1:100 CT
    }
    fn bus_uf(&self) -> f64 {
        2.0 * 9.0 + 4.0 * 0.1
    }
    fn tank_uf(&self) -> f64 {
        5.0 * 0.1
    }
    fn l1_pitch(&self) -> f64 {
        let (a, b) = (self.pads["L1.1"], self.pads["L1.4"]);
        ((a.0 - b.0).powi(2) + (a.1 - b.1).powi(2)).sqrt()
    }
    fn centre(&self, r: &str) -> (f64, f64) {
        let v: Vec<&(f64, f64)> = self.pads.iter().filter(|(k, _)| k.split('.').next() == Some(r)).map(|x| x.1).collect();
        let lo = v.iter().fold((f64::MAX, f64::MAX), |a, p| (a.0.min(p.0), a.1.min(p.1)));
        let hi = v.iter().fold((f64::MIN, f64::MIN), |a, p| (a.0.max(p.0), a.1.max(p.1)));
        ((lo.0 + hi.0) / 2.0, (lo.1 + hi.1) / 2.0)
    }
    fn coil_peak(&self, o: &Other) -> f64 {
        o.tank_sim_peak_v + LINE_MAX_V * 2f64.sqrt()
    }

    // ---------------------------------------------------------------- reading the simulation
    fn at(&self, id: &str) -> usize {
        self.steps.iter().position(|s| s.id == id).unwrap_or_else(|| panic!("no step {id}"))
    }
    fn stim(&self, id: &str) -> &Stim {
        &self.steps[self.at(id)].stim
    }
    fn sig(&self, id: &str) -> &str {
        let v = &self.names[self.at(id)];
        assert!(!v.is_empty(), "no signature for {id}");
        v
    }
    fn read(&self, id: &str, name: &str) -> f64 {
        let i = self.at(id);
        let j = self.steps[i].obs.iter().position(|o| o.name == name).unwrap_or_else(|| panic!("{id} has no {name}"));
        self.good[i][j].0
    }

    // The bench actions that turn one simulated stimulus into the next.
    fn describe(&self, a: &Stim, b: &Stim) -> String {
        let dv = |s: &Stim, k: &str| s.drive.get(k).map(|x| x.0);
        let high = |s: &Stim, k: &str| dv(s, k).unwrap_or(0.0) > 1.6;
        let (mut up, mut edge, mut down) = (Vec::new(), Vec::new(), Vec::new());
        for &(net, label) in SIGNALS {
            if high(a, net) && !high(b, net) {
                down.push(label);
            } else if !high(a, net) && high(b, net) {
                if label == "PERMIT" || label.starts_with("FIRE") {
                    edge.push(label);
                } else {
                    up.push(label);
                }
            }
        }
        let pwm_changed = SIGNALS.iter().take(4).any(|(net, _)| high(a, net) != high(b, net));
        let all_off = SIGNALS.iter().take(4).all(|(net, _)| !high(b, net));
        let mut lows = Vec::new();
        if all_off && down.iter().filter(|l| l.starts_with("PWM")).count() > 1 {
            lows.push("all PWM low together".to_string());
            down.retain(|l| !l.starts_with("PWM"));
        }
        if !down.is_empty() {
            lows.push(format!("{} low", down.join(", ")));
        }
        let mut highs = Vec::new();
        if !up.is_empty() {
            highs.push(format!("{} high", up.join(", ")));
        }
        if !edge.is_empty() {
            highs.push(format!("{} low→high", edge.join(", ")));
        }

        let mut adds = Vec::new(); // stimuli applied: these go before a command is dropped
        let mut after = Vec::new();
        let rail = |s: &Stim, k: &str| s.rails.get(k).copied().unwrap_or(0.0);
        for (net, label) in [("v3v3", "3.3 V supply"), ("field_24", "FIELD_24")] {
            if (rail(a, net) - rail(b, net)).abs() > 0.01 {
                adds.push(format!("{label} to {} V", n(rail(b, net), 1 + (net == "v3v3") as usize)));
            }
        }
        match (dv(a, "ct_mon"), dv(b, "ct_mon")) {
            (x, Some(v)) if x != Some(v) => {
                let jk = self.jack("ct_mon");
                if v >= 0.0 {
                    adds.push(format!("J4.14 supply **+ to {jk}**, − to TP56, {} V, toggle closed", n(v, 1)));
                } else {
                    adds.push(format!("J4.14 supply reversed: **− to {jk}**, + to TP56, {} V, toggle closed", n(-v, 1)));
                }
            }
            (Some(_), None) => after.push("open the J4.14 toggle".to_string()),
            _ => {}
        }
        for &(x, y, r) in &b.inject {
            if !a.inject.iter().any(|&(p, q, s)| (p, q, s) == (x, y, r)) {
                let (pa, pb) = self.inject_pads(x, y);
                adds.push(format!("close **{}** between {pa} and {pb}", kohm(r)));
            }
        }
        if a.inject.len() > b.inject.len() {
            after.push("open the resistor".to_string());
        }
        if dv(a, "ocp_kelvin_n") != dv(b, "ocp_kelvin_n") {
            let amps = dv(b, "ocp_kelvin_n").unwrap_or(0.0) / 0.001;
            if amps > 0.0 {
                adds.push(format!(
                    "floating bench supply **+ {}, − {}**, {} V and **{} A** limits, output on for at most {} s",
                    self.jack("hv_ret"),
                    self.jack("coil_feed"),
                    n(KEL_V_LIMIT, 0),
                    n(amps, 1),
                    n(KEL_ON_S, 0)
                ));
            }
        }
        let bus = |s: &Stim| dv(s, "bus_p").unwrap_or(0.0);
        if bus(a) != bus(b) && bus(b) != 0.0 {
            let (p, m) = (self.jack("bus_p"), self.jack("hv_ret"));
            let (p, m) = if bus(b) > 0.0 { (p, m) } else { (m, p) };
            adds.push(format!("floating bus supply **+ {p}, − {m}**, {} V", n(bus(b).abs(), 1)));
        }
        if a.ct_amps != b.ct_amps {
            if b.ct_amps != 0.0 {
                adds.push(format!("PWM running, {} A peak in the tank", n(b.ct_amps.abs(), 0)));
            } else if !pwm_changed {
                after.push("all PWM low together".to_string());
            }
        }
        let parts: Vec<String> = if adds.is_empty() {
            [lows, highs, after].concat()
        } else {
            [highs, adds, after, lows].concat()
        };
        parts.join("; ")
    }
    fn inject_pads(&self, a: &str, b: &str) -> (String, String) {
        for i in injections() {
            if (i.a, i.b) == (a, b) {
                return (i.pad_a.into(), i.pad_b.into());
            }
        }
        match (a, b) {
            ("v3v3", "ct_post") => ("TP13.1".into(), "R193.2".into()),
            ("ct_post", "selv_gnd") => ("R193.2".into(), "TP33.1".into()),
            _ => panic!("no pads for {a} {b}"),
        }
    }

    // The change at step `i`, with "ARM; " if the steps before it are an arm sequence.
    fn action(&self, i: usize) -> String {
        let armed = self.steps[i - 1].id.ends_with(".r3");
        let d = self.describe(&self.steps[i - 1].stim, &self.steps[i].stim);
        if armed {
            format!("ARM; {d}")
        } else {
            d
        }
    }
    fn change(&self, from: &str, to: &str) -> String {
        self.describe(self.stim(from), self.stim(to))
    }
    fn row(&self, id: &str) -> String {
        format!("| {id} | {} | {} |\n", self.action(self.at(id)), self.sig(id))
    }

    // ---------------------------------------------------------------- blocks
    fn board(&self) -> String {
        let pitch = self.l1_pitch();
        let l1 = if (pitch - L1_PART_PITCH_MM).abs() > 0.5 {
            format!(
                "**BLOCKED: stages 2-5.** L1's holes on this board are {} mm between rows, the part is {} mm (`../margins/README.md`). It needs a corrected board, or mechanical mounting with four short links. J1 feeds everything through L1",
                n(pitch, 1),
                n(L1_PART_PITCH_MM, 1)
            )
        } else {
            format!("L1 holes fit the part ({} mm between rows)", n(pitch, 1))
        };
        format!(
            "| Board | PCB SHA-256 `{}…` (`board.conf`). Pad positions: [taps.tsv](taps.tsv) |\n|---|---|\n\
             | Release | **HOLD candidate**: not released or ordered, none built (`../copper/README.md`) |\n\
             | L1 | {l1} |\n\
             | Stages 4-5 | **Do not run yet.** The precharge (`../precharge/INTERFACE.md`) is paper and simulation only: build, review and authorise it first |\n\
             | U71 | Stages 4-5 need it fitted; no confirmed stock on 2026-12-21 (`../sourcing/README.md`) |\n\
             | Above {} A RMS input | **Locked.** Stage 6 |\n",
            &self.board["BOARD_SHA"][..8],
            g(J1_LIMIT_A)
        )
    }

    fn isolation(&self) -> String {
        format!(
            "| Stage | J1 fed from, in this order | Bus | Why |\n|---|---|---|---|\n\
             | 0-1 | unplugged | none | Nothing on mains |\n\
             | 2 | GFCI outlet → **lockable two-pole disconnect** → isolation transformer (≥{} VA) → J1 | dead, links open | Hands work near the setup. One contact with a J1-side conductor passes only Y-capacitor current |\n\
             | 3 | same; the bus supply is fed from the same disconnect | floating DC supply | Same; the hot side stays off earth |\n\
             | 4-5 | GFCI cord set → disconnect → J1. **No transformer** (`../precharge/INTERFACE.md`) | rectified from J1 | R1 has no thermal cutoff: an element-to-case fault is cleared only by the GFCI, which a transformer would blind. Nothing is touched while powered: guard closed. The GFCI may trip on switching leakage (`estimates.md`): stop, and take it back to the precharge design |\n\n\
             At stages 2-3 the secondary must not be bonded to earth (measure each output to PE: open) while PE itself passes through.\n",
            g(ISO_SMALL_VA)
        )
    }

    fn dl(&self, o: &Other) -> String {
        let r = self.resistance("bus_p", "hv_ret", &[]);
        let slow = self.resistance("bus_p", "hv_ret", &["R3", "R4"]);
        let t = |r: f64| r * self.bus_uf() * 1e-6 * (o.ovp.1 / DL_PASS_V).ln();
        let tank = self.resistance("res_a", "sw_b", &[]) * self.tank_uf() * 1e-6;
        format!(
            "1. PWM off, all commands low.\n\
             2. **Open the two-pole disconnect, lock it and keep the key.** Bus supply off; take its leads off {}/{}.\n\
             3. Wait **{} s**. Bus bleed {} (τ {} s; {} V to {} V in {} s, {} s if R3/R4 are open). Tank τ {} s.\n\
             4. Prove the meter on a known source. Read **{}-{}, {}-TP30, J1.1-J1.2: each under {} V**. Prove the meter again. Only then touch.\n",
            self.jack("bus_p"),
            self.jack("hv_ret"),
            n(DL_WAIT_S, 0),
            kohm(r),
            n(r * self.bus_uf() * 1e-6, 1),
            n(o.ovp.1, 0),
            n(DL_PASS_V, 0),
            n(t(r), 0),
            n(t(slow), 0),
            n(tank, 2),
            self.jack("bus_p"),
            self.jack("hv_ret"),
            self.jack("res_a"),
            n(DL_PASS_V, 0)
        )
    }

    fn barrier(&self, o: &Other) -> String {
        format!(
            "| Item | Requirement |\n|---|---|\n\
             | Coil to pan | Unbroken glass-ceramic plate, **≥{} mm**, reaching **≥{} mm** beyond the winding on every side (chosen). Coil on an insulating base; leads sleeved and clamped; {} and {} covered |\n\
             | Guard | Closed insulating cover (or earthed mesh) over board, coil and pan whenever J1 or the bus supply is live. Leads leave through fixed holes. No hand openings |\n\
             | Pan to PE | One {} mm² wire bolted to the handle or rim, **≥{} mm outside the winding**, not crossing the coil, **one connection only**. Pan to J6 < {} Ω |\n\
             | Heatsink to PE | {} mm² green/yellow with ring lug and lock washer. Sink to J6 < {} Ω |\n\
             | Coil test, every session | Coil off {} and {}, ends joined. **{} V DC** insulation tester, coil to pan and coil to PE: **≥{} MΩ**. Working peak to PE can reach {} V |\n\
             | Sink test, every session | Links and contactor wires off; {}, {}, {}, {}, {}, {} joined. **{} V DC**, joined terminals to sink: **≥{} MΩ**. Worst tab voltage about {} V. The tester discharges; then read 0 V |\n",
            g(BARRIER_MM),
            g(OVERLAP_MM),
            self.jack("coil_feed"),
            self.jack("res_a"),
            g(PE_MM2),
            g(LUG_CLEAR_MM),
            g(PE_OHM),
            g(PE_MM2),
            g(PE_OHM),
            self.jack("coil_feed"),
            self.jack("res_a"),
            g(COIL_TEST_V),
            g(INSUL_MOHM),
            n(self.coil_peak(o), 0),
            self.jack("coil_feed"),
            self.jack("res_a"),
            self.jack("rect_p"),
            self.jack("bus_p"),
            self.jack("rect_n"),
            self.jack("hv_ret"),
            g(SINK_TEST_V),
            g(INSUL_MOHM),
            n(o.ovp.1, 0)
        )
    }

    fn box_pins(&self) -> String {
        let j = |net: &str| self.jack(net);
        let field = self.jacks("field_24");
        format!(
            "| Signal | Pins | Box part |\n|---|---|---|\n\
             | 3.3 V supply + / − | {} / {} | Bench supply; box switches take 3.3 V from this node |\n\
             | PWM_HA, LA, HB, LB | {}, {}, {}, {} | PWM source, with **one switch forcing all four low together** |\n\
             | PERMIT; WINDOW | {}; {} | Toggles |\n\
             | HOLD_A, FIRE_A, HOLD_B, FIRE_B | {}, {}, {}, {} | Toggles |\n\
             | FIELD_24 + / − | {} / {} | Floating supply; no bond to `selv_gnd` |\n\
             | K1 coil / mirror | {}-{} / {}-{} | Per `../../benchio/harness.tsv` |\n\
             | K2 coil / mirror | {}-{} / {}-{} | Each coil lamp: LED, resistor **and series diode** across the coil |\n",
            j("v3v3"),
            self.jacks("selv_gnd").iter().filter(|x| x.starts_with("J4")).cloned().collect::<Vec<_>>().join(", "),
            j("pwm_ha"),
            j("pwm_la"),
            j("pwm_hb"),
            j("pwm_lb"),
            j("permit"),
            j("j11_window"),
            j("j11_hold_a"),
            j("j11_fire_a"),
            j("j11_hold_b"),
            j("j11_fire_b"),
            field[1],
            j("field_ret"),
            field[0],
            j("sink_a"),
            field[0],
            j("nc_a"),
            field[2],
            j("sink_b"),
            field[2],
            j("nc_b"),
        )
    }

    fn commands(&self, o: &Other) -> String {
        let arm: Vec<String> = (1..4).map(|k| self.change(&format!("S2.3.r{}", k - 1), &format!("S2.3.r{k}"))).collect();
        format!(
            "- **ARM** (bus dead or on the bench DC supply, **never on mains**): all commands low → {}. Signatures: {}, {}, {}, {}.\n\
             - **STOP:** (1) {}; (2) **wait at least {} µs**; (3) {}; (4) {}; (5) {}; (6) J11.9 and J11.10 low within {} ms.\n\
             - **Never drop PERMIT or WINDOW while PWM runs** (it sets the CT latch). Last simulated current above the latch threshold: {} µs; ideal diode conduction ends {} µs. A shorted coil or bridge can ring for milliseconds: the latch then sets, as it should.\n\
             - **Fault stop:** drop PERMIT, PWM and HOLD at once. Never delay an emergency inhibit.\n",
            arm.join(" → "),
            self.sig("S2.3.r0"),
            self.sig("S2.3.r1"),
            self.sig("S2.3.r2"),
            self.sig("S2.3.r3"),
            self.change("S3.STOP.run", "S3.STOP.a"),
            n(STOP_WAIT_US, 0),
            self.change("S3.STOP.a", "S3.STOP.b"),
            self.change("S3.STOP.b", "S3.STOP.c"),
            self.change("S3.STOP.c", "S3.STOP.d"),
            n(o.mirror_ms, 0),
            n(o.ring_cross_us, 1),
            n(o.ring_end_us, 1),
        )
    }

    fn latches(&self) -> String {
        let board = 2.93 * 1.02;
        format!(
            "| Event | The board | To restart |\n|---|---|---|\n\
             | OCP, OVP, HOT5, CT overcurrent, bias fault, FIELD_24 low | disarms and drops both contactors; holds nothing else | Find the cause; ARM |\n\
             | CT latch (TP54 low) | the same, and refuses to re-arm | Find the cause; commands low; 3.3 V supply off {} s, on; TP54 high; ARM |\n\
             | 3.3 V dip below {} V | disarms **and erases the CT latch** | Treat as a CT latch fault |\n\
             | Mains dip or loss | bias monitors and contactors drop | STOP, D&L |\n\n\
             The external box latches these itself (own power, powers up tripped, manual reset; while latched PERMIT, HOLD, FIRE low and PWM off):\n\n\
             | Signal | Latch when |\n|---|---|\n\
             | {} BUS_FAULT | any rising edge |\n\
             | {}, {} mirrors | a commanded-in contactor still reads open {} ms after FIRE, or opens |\n\
             | {} BIAS_GOOD | falls while armed with PERMIT and WINDOW high |\n\
             | {} CT_ACTIVE | high more than {} µs after PWM stopped |\n\
             | {} (3.3 V) | below the box's own supervisor, threshold above **{} V** (for example a {} V part, {} V minimum) |\n\
             | FIELD_24, mains | lost or out of range |\n\n\
             `../box/README.md` describes that box: trip points, wiring and trip test. Before stage 1, box P6.8 must read below 0.6 V (reason there). Mode plug: TEST in stages 1-2, BENCH in stage 3, the K3 harness in stages 4-5. Run its trip test before each stage from 3 on. After any box trip: toggles off, RESET, then ARM.\n\n\
             **Until that box is built and tested:** scope on {} in single-shot, falling **{} V**, every powered session. If it fired and you did not cycle the supply, treat the CT latch as set.\n",
            g(LATCH_OFF_S),
            n(2.93, 2),
            self.jack("bus_fault"),
            self.jack("sense_a"),
            self.jack("sense_b"),
            n(MIRROR_LATCH_MS, 0),
            self.jack("bias_good"),
            self.jack("sense_ct"),
            n(STOP_WAIT_US, 0),
            self.jack("v3v3"),
            n(board, 3),
            n(BOX_SUPERVISOR_V, 2),
            n(BOX_SUPERVISOR_V * 0.98, 2),
            self.jack("v3v3"),
            n(BOX_SCOPE_V, 2),
        )
    }

    fn stage0(&self, rv1_mm: f64) -> String {
        let j = |net: &str| self.jack(net);
        let u70 = self.pads["U70.1"];
        let mut s = format!(
            "| Check | Expect |\n|---|---|\n\
             | F1 cartridge | **KLDR015** (stages 4-5); 5 A or less Class CC time-delay for stages 2-3. The archived inventory lists KLDR025 |\n\
             | R10, R12, R18, R20 | {} (`Candidate-BOM.csv`) or the sourcing folder's alternate, **not** the 0.25 W part in the older inventory |\n\
             | L1, Q2, Q3, Q5, Q6, J1, J12, U70, PS1, PS2 | each went into its holes **without force** (record at assembly). If one needs force, stop: do not ream or bend |\n\
             | U70 orientation (it also fits reversed) | pin 1 on the silk mark at board ({}, {}); module pin 1 matches |\n\
             | RV1 | leads hand-formed to {} mm in line, disc seal not stressed; body clear of the J1 wire entry (`assembly/Assembly-notes.md`) |\n\
             | U71 fitted? | record it |\n\
             | {} to the cord's earth pin; {} to TP56 | < {} Ω; < 1 Ω |\n\
             | J1.1 to J14.1 (F1 and L1 fitted); J1.2 to BR1 pin 3 | < 1 Ω each |\n\
             | J1.1, J1.2 to {}, to TP22, to {} | > 10 MΩ (meter check, not a hipot test) |\n\
             | TP22 to TP56; {} to TP56 | > 10 MΩ |\n\
             | {} (red) to {}, links open | {} ±5 % |\n\
             | {} to TP30 | {} ±5 % |\n\
             | {} to {}; {} to {}, links open | > 10 MΩ |\n\
             | TP25 to TP22; TP25 to {} | < 1 Ω (R5 sense pads soldered) |\n\
             | Each FET tab and BR1 face to the sink | > 10 MΩ; then the sink test above |\n\
             | Nylon screws, washers (7 mm or smaller), standoffs | at H2-H7 (live copper is 0.5 mm outside a 7 mm washer at H6, under mask only) |\n\
             | Heatsink gap to the board edge | 4 mm or more, or insulating film between (live copper is 0.6 mm from the top edge) |\n\
             | FET and BR1 mounting | separate insulator and shoulder bush on every FET tab; BR1 shimmed (its face is 0.47 mm behind the tabs) or on its own sink |\n\
             | L1 support; J3 plug beside PS2 | choke held mechanically, solder filled on 4 pins; plug seats without touching PS2 |\n",
            self.mpns["R10"],
            n(u70.0, 1),
            n(u70.1, 1),
            g(rv1_mm),
            j("pe"),
            j("pe"),
            g(PE_OHM),
            j("pe"),
            j("field_ret"),
            j("field_ret"),
            j("bus_p"),
            j("hv_ret"),
            kohm(self.resistance("bus_p", "hv_ret", &[])),
            j("res_a"),
            kohm(self.resistance("res_a", "sw_b", &[])),
            j("rect_p"),
            j("bus_p"),
            j("rect_n"),
            j("hv_ret"),
            j("hv_ret"),
        );
        s.push_str("\nThese single faults change no powered reading (`undetected.tsv`). Probe the pin **lead**, not the pad:\n\n| Fault | Measure | Good |\n|---|---|---|\n");
        for f in &self.undetected {
            s.push_str(&self.unpowered_check(f));
        }
        s
    }
    // A meter check for one fault that no powered step can see.
    fn unpowered_check(&self, f: &str) -> String {
        let words: Vec<&str> = f.split(' ').collect();
        if let [r, "open"] = words[..] {
            if let Some((r, p)) = r.split_once('.') {
                let net = self.net_of(&format!("{r}.{p}"));
                let other = match net {
                    "v3v3" => "TP13",
                    "a" | "leg_a-driver_dis" => "TP49",
                    "b" | "leg_b-driver_dis" => "TP50",
                    "field_bad" => "U82 pin 4",
                    _ => panic!("no probe point for {f} on {net}"),
                };
                return format!("| {f} | {r} pin {p} lead to {other} | < 1 Ω |\n");
            }
            let (x, y) = (self.net_of(&format!("{r}.1")), self.net_of(&format!("{r}.2")));
            let other = if x == "v3v3" { y } else { x };
            let (part, pin) = match other {
                "leg_a-dis" => ("U22", "1"),
                "leg_b-dis" => ("U23", "1"),
                "field_bad" => ("U82", "4"),
                _ => panic!("no probe point for {f} on {other}"),
            };
            assert_eq!(self.net_of(&format!("{part}.{pin}")), other);
            return format!("| {f} | TP13 (red) to {part} pin {pin} | {} ±3 % |\n", kohm(self.resistance("v3v3", other, &[])));
        }
        if let [r, "bridge", pins] = words[..] {
            let (a, b) = pins.split_once('-').unwrap();
            return format!("| {f} | {r} pin {a} to pin {b} | > 100 Ω |\n");
        }
        panic!("no unpowered check for {f}");
    }

    fn stage1(&self) -> String {
        format!(
            "| Supply | Setting | Current limit | Expect |\n|---|---|---|---|\n\
             | 3.3 V on {} | 3.30 ±0.02 V | {} mA (chosen) | record it |\n\
             | FIELD_24 on {} / {} | 24.0 ±0.1 V | {} A | ≤ 40 mA |\n\n\
             | Step | Do | Signature |\n|---|---|---|\n\
             | S1.1 | both supplies on, all commands low | {} |\n\
             | S1.2 | {} | {}: **nothing may change** |\n",
            self.jack("v3v3"),
            n(LIM_3V3_A * 1000.0, 0),
            self.jacks("field_24")[1],
            self.jack("field_ret"),
            g(LIM_FIELD_A),
            self.sig("S1.1"),
            self.change("S1.1", "S1.2"),
            self.sig("S1.2"),
        )
    }

    fn stage2_supplies(&self) -> String {
        format!(
            "Current limits: 3.3 V **{} mA**, FIELD_24 **{} A** (about 230 mA with both coils in; stop above {} A). J1: F1 only. Order: PE, J1 on, 3.3 V, FIELD_24; reverse to power down.\n",
            n(LIM_3V3_A * 1000.0, 0),
            g(LIM_FIELD_A),
            g(FIELD_STOP_A)
        )
    }

    // S2.0: supply bands from datasheet tolerances, then the simulated reference readings.
    fn stage2_readings(&self, failures: &mut Vec<String>) -> String {
        let mut s = String::from("| S2.0 read | Expect |\n|---|---|\n");
        for (label, (lo, hi)) in [
            ("TP12 − TP56 (PS1)", PS1),
            ("TP4 − TP2 (PS2)", PS2),
            ("TP3 − TP2 (U26)", U26_RAIL),
            ("TP22 − TP2, TP28 − TP8, TP30 − TP10 (negative rails)", SPLIT),
            ("TP9 − TP8, TP11 − TP10", SPAN_ISO),
            ("TP6 − TP25 (hot 5 V)", HOT5),
            ("C136.1 − TP8 (U38 5 V), C140.1 − TP10 (U39 5 V)", HOT5),
        ] {
            s.push_str(&format!("| {label} | {} to {} V |\n", n(lo, 2), n(hi, 2)));
        }
        let i = self.at("S2.0");
        for (j, o) in self.steps[i].obs.iter().enumerate() {
            if o.logic.is_some() || o.name.starts_with("J12") {
                continue;
            }
            let v = self.good[i][j].0;
            let tol = if o.name == "R49.1 HOT5_SENSE - TP25" { 0.009 } else { o.tol };
            s.push_str(&format!("| {} | {} ±{} V |\n", o.name.replace(" - ", " − "), n(v, 3), n(tol, 3)));
        }
        let margin = (self.read("S2.0", "TP5 OCP_NODE - TP25") - self.read("S2.0", "R35.1 OCP_THRESH - TP25")) * 1000.0;
        if !(42.5..=50.0).contains(&margin) {
            failures.push(format!("OCP margin {margin} mV outside the margins folder's band"));
        }
        s.push_str("| TP5 − R35.1 | 42.5 to 50 mV |\n");
        s.push_str(&format!("\nSignature: {}. **Stop** on any reading outside its band.\n", self.sig("S2.0")));
        s
    }

    fn stage2_arm(&self, failures: &mut Vec<String>) -> String {
        let mut s = String::from("| Step | Do | Signature |\n|---|---|---|\n");
        for id in ["S2.1a", "S2.1", "S2.2a", "S2.2"] {
            s.push_str(&self.row(id));
        }
        s.push_str(&format!(
            "| S2.3 | ARM | {}, {}, {}, {} |\n",
            self.sig("S2.3.r0"),
            self.sig("S2.3.r1"),
            self.sig("S2.3.r2"),
            self.sig("S2.3.r3")
        ));
        // gate voltage = rail span minus the split, on either supply type
        let on = (SPAN_ISO.0.min(U26_RAIL.0) - SPLIT.1, SPAN_ISO.1.max(U26_RAIL.1) - SPLIT.0);
        let on = ((on.0 * 10.0).floor() / 10.0, (on.1 * 10.0).ceil() / 10.0);
        let off = (-SPLIT.1, -SPLIT.0);
        for (id, tp) in [("S2.4ha", "TP14"), ("S2.4la", "TP15"), ("S2.4hb", "TP16"), ("S2.4lb", "TP48")] {
            let i = self.at(id);
            let mut high = Vec::new();
            for (j, o) in self.steps[i].obs.iter().enumerate() {
                let v = self.good[i][j].0;
                if o.name.starts_with('Q') {
                    let q = &o.name[..2];
                    if v > 0.0 {
                        high.push(q);
                    }
                    let (lo, hi) = if v > 0.0 { on } else { off };
                    if v < lo || v > hi {
                        failures.push(format!("{id} {q} gate {v} outside printed band"));
                    }
                }
            }
            if high.len() != 1 {
                failures.push(format!("{id}: {} gates on", high.len()));
            }
            s.push_str(&format!(
                "| {id} | {} | {}; {tp} high; {} gate on, the other three off |\n",
                self.describe(&self.steps[i - 1].stim, &self.steps[i].stim),
                self.sig(id),
                high.join(" ")
            ));
        }
        for id in ["S2.5", "S2.5b", "S2.6a", "S2.6b", "S2.6c", "S2.7.a", "S2.7.b", "S2.7.c"] {
            s.push_str(&self.row(id));
        }
        s.push_str(&format!(
            "\nGate voltage (meter, FET pin 1 to): Q2→TP28, Q3→TP22, Q5→TP30, Q6→TP22. **On: +{} to +{} V. Off: {} to {} V.** S2.7 is the start order used on mains.\n",
            n(on.0, 1),
            n(on.1, 1),
            n(off.0, 2),
            n(off.1, 2)
        ));
        s
    }

    fn stage2_trips(&self, failures: &mut Vec<String>) -> String {
        let first = injections()[0].id;
        let (run, ready) = (self.sig(&format!("{first}n.a")), self.sig(&format!("{first}.b")));
        let mut s = format!(
            "For each row: (1) ARM, close the **no-trip** resistor: stays {run}; open it. (2) ARM, close the **trip** resistor: the row's signature; open it. (3) With toggles still held: {ready}, and it stays.\n\n\
             | Test | From | To | No-trip | Trip | Trip signature |\n|---|---|---|---|---|---|\n"
        );
        for i in injections() {
            let (na, b) = (self.sig(&format!("{}n.a", i.id)), self.sig(&format!("{}.b", i.id)));
            if na != run || b != ready {
                failures.push(format!("{}: no-trip {na} / release {b} differ from the common text", i.id));
            }
            s.push_str(&format!(
                "| {} | {} | {} | {} | {} | {} |\n",
                i.id,
                i.pad_a,
                i.pad_b,
                kohm(i.hold),
                kohm(i.trip),
                self.sig(&format!("{}.a", i.id))
            ));
        }
        s.push_str("\n1 % resistors. **Stop** if a trip resistor does not trip or a no-trip resistor does. **Never try a smaller value.**\n");
        s
    }

    fn stage2_other(&self) -> String {
        let mut s = format!(
            "J4.14 supply: floating, **current limit {} mA**, through a toggle.\n\n| Step | Do | Signature |\n|---|---|---|\n",
            n(LIM_J414_A * 1000.0, 0)
        );
        for id in ["S2.CTPn", "S2.CTP", "S2.CTNn", "S2.CTN", "S2.FLDn", "S2.FLD", "S2.DIP"] {
            let a = self.at(&format!("{id}.a"));
            let mut d = self.action(a);
            let mut e = self.sig(&format!("{id}.a")).to_string();
            if id.starts_with("S2.CT") && id.ends_with('n') {
                e = format!("{e}; TP20 {} V", n(self.read(&format!("{id}.a"), "TP20 CT_MON"), 2));
            }
            if self.steps.iter().any(|x| x.id == format!("{id}.b")) {
                let b = self.at(&format!("{id}.b"));
                d = format!("{d}. Then: {}", self.describe(&self.steps[a].stim, &self.steps[b].stim));
                e = format!("{e}; then {}", self.sig(&format!("{id}.b")));
            }
            s.push_str(&format!("| {id} | {d} | {e} |\n"));
        }
        s
    }

    fn stage2_kel(&self) -> String {
        let on = self.stim("S2.KEL.a");
        let mut off = on.clone();
        off.drive.insert("ocp_kelvin_n", (0.0, 0.001));
        let rest = self.read("S2.0", "TP5 OCP_NODE - TP25");
        let rise = (self.read("S2.KEL.a", "TP5 OCP_NODE - TP25") - rest) * 1000.0;
        format!(
            "All commands low. {}. Current path: {} → R5 → Q3 body diode → T1 → {}.\n\n\
             TP5 − TP25 must **rise {} ±1.0 mV** from its output-off value. Falls: sense pads swapped. No change: open or bridged. Either way **stop**. Then supply off, 3.3 V off {} s and on: {}.\n",
            cap(&self.describe(&off, on)),
            self.jack("hv_ret"),
            self.jack("coil_feed"),
            n(rise, 1),
            g(LATCH_OFF_S),
            self.sig("S2.LATP.on")
        )
    }

    fn stage2_lat(&self, failures: &mut Vec<String>) -> String {
        let mut s = format!("Each run starts with 3.3 V off {} s, on, commands low: {}.\n\n| Step | Do | Signature |\n|---|---|---|\n", g(LATCH_OFF_S), self.sig("S2.LATP.on"));
        for id in ["S2.LATPn.a", "S2.LATP.a", "S2.LATP.b", "S2.LATP.c"] {
            s.push_str(&self.row(id));
        }
        s.push_str(&format!("| S2.LATPx | ARM | {} at every sub-step |\n", self.sig("S2.LATPx.r3")));
        for (p, m) in [("S2.LATPn.a", "S2.LATNn.a"), ("S2.LATP.a", "S2.LATN.a"), ("S2.LATP.b", "S2.LATN.b"), ("S2.LATP.c", "S2.LATN.c"), ("S2.LATPx.r3", "S2.LATNx.r3")] {
            if self.sig(p) != self.sig(m) {
                failures.push(format!("{m} differs from {p}"));
            }
        }
        let (a, b) = self.inject_pads("ct_post", "selv_gnd");
        s.push_str(&format!("\n**S2.LATN:** the same with the resistors between {a} and {b}.\n\n"));
        let i = self.at("S2.ERASE.b");
        s.push_str(&format!(
            "**S2.ERASE:** with the latch set, 3.3 V supply to {} V and back to {} V: TP54 high again, {}. This is the known defect, seen on purpose.\n",
            n(self.steps[i - 1].stim.rails["v3v3"], 2),
            n(self.steps[i].stim.rails["v3v3"], 2),
            self.sig("S2.ERASE.b")
        ));
        s
    }

    fn stage2_timed(&self) -> String {
        format!(
            "| Step | Do | Pass | Stop |\n|---|---|---|---|\n\
             | S2.DT | PWM_HA and PWM_LA exact complements, **no dead time**, {} kHz; ARM with PWM off, then enable. Differential probes on Q2 and Q3 gate-source. Repeat for HB/LB on Q5, Q6. STOP | 400 to 490 ns between one gate falling through 6 V and the other rising through it | under 350 ns, or both above 6 V |\n\
             | S2.RIP | all four PWM at {} kHz (HA with LB, LA with HB, ≥500 ns source dead time), 30 min | TP9−TP8, TP11−TP10 ≤ 170 mV p-p (chosen); U26 pins < 50 mV p-p, no oscillation; U38/U39 rails alike | above 300 mV p-p |\n\
             | S2.RIP 5 V | same run: U38 and U39 outputs, C136.1 − TP8 and C140.1 − TP10 (C108 moved away from U39's input) | {} to {} V, < 50 mV p-p (chosen), no oscillation | outside, or oscillation |\n\
             | S2.RIP temps | at the end | U3 ≤ 83 °C and ≤ 40 K over local air; U26, U41, U42 ≤ 100 °C; air at PS1/PS2 ≤ 50 °C | any limit |\n\
             | S2.REL | K1 power pole (mains off it) with its own 24 V and 2.4 kΩ; differential probes on {}-{} and across the resistor; ARM; HOLD_A low; five times. Repeat for K2 | opens ≤ {} ms after the coil pin rises (report over {} ms) | longer |\n",
            n(PWM_HZ / 1e3, 0),
            n(PWM_HZ / 1e3, 0),
            n(HOT5.0, 2),
            n(HOT5.1, 2),
            self.jack("sink_a"),
            self.jack("field_ret"),
            n(RELEASE_ACCEPT_MS, 0),
            n(RELEASE_REPORT_MS, 0)
        )
    }

    // Peak tank current of the first harmonic for a square wave of `volts` at `hz`.
    fn tank_peak(&self, volts: f64, hz: f64, l: f64, r: f64) -> f64 {
        let x = 2.0 * std::f64::consts::PI * hz * l - 1.0 / (2.0 * std::f64::consts::PI * hz * self.tank_uf() * 1e-6);
        4.0 / std::f64::consts::PI * volts / (r * r + x * x).sqrt()
    }
    fn f0_khz(&self, l: f64) -> f64 {
        1.0 / (2.0 * std::f64::consts::PI * (l * self.tank_uf() * 1e-6).sqrt()) / 1e3
    }
    fn bus_v(&self) -> f64 {
        self.stim("S3.BUS").drive["bus_p"].0
    }
    fn ctg_a(&self) -> f64 {
        self.stim("S3.CTG+").ct_amps
    }

    fn stage3(&self, o: &Other) -> String {
        let vs = self.vsense_ratio();
        let gain = self.ct_gain();
        let (bus_v, ctg) = (self.bus_v(), self.ctg_a());
        let zero = self.read("S2.0", "TP20 CT_MON");
        let stop_i = TANK_RMS_A * 2f64.sqrt();
        let lo = self.tank_peak(bus_v, PWM_HZ, o.l_pan.1, 1.2);
        let hi = self.tank_peak(bus_v, PWM_HZ, o.l_pan.0, 1.2);
        let on = self.stim("S3.BUS");
        let mut off = on.clone();
        off.drive.insert("bus_p", (0.0, 10.0));
        let mut s = format!(
            "| Step | Supply / limit | Do | Expect |\n|---|---|---|---|\n\
             | S3.BUS | {} V / {} mA | commands low; {} | R30.1 − TP25 **{} ±0.006 V**; J4.11 − J4.12 **{} ±0.010 V**; J11.11 high; TP18 low |\n",
            n(bus_v, 1),
            n(BUS_LIM_DC_A * 1000.0, 0),
            self.describe(&off, on),
            n(self.read("S3.BUS", "R30.1 VSENSE_IN - TP25"), 3),
            n(bus_v * vs, 3),
        );
        s.push_str(&format!(
            "| S3.f0 | {} V / {} A, then {} V / {} A | ARM; bursts of 20 cycles at {} kHz, PWM off together, PERMIT held; f0 from TP20 | {} to {} kHz with the studied pans, about {} kHz with none |\n",
            n(LOW_V, 0),
            g(LOW_LIM_A),
            n(bus_v, 0),
            g(BUS_LIM_A),
            n(PWM_HZ / 1e3, 0),
            n(self.f0_khz(o.l_pan.1), 0),
            n(self.f0_khz(o.l_pan.0), 0),
            n(self.f0_khz(o.l_none), 0),
        ));
        s.push_str(&format!(
            "| S3.CTG+ / S3.CTG- | {} V / {} A, pan | run at {} kHz, then lower until the current probe shows {} A peak; **never below 1.15 × f0** | TP20 swings {} to {} V (±5 %); at {} kHz expect {} to {} A peak |\n",
            n(bus_v, 0),
            g(BUS_LIM_A),
            n(PWM_HZ / 1e3, 0),
            n(ctg, 0),
            n(self.read("S3.CTG-", "TP20 CT_MON"), 2),
            n(self.read("S3.CTG+", "TP20 CT_MON"), 2),
            n(PWM_HZ / 1e3, 0),
            n(lo, 0),
            n(hi, 0),
        ));
        s.push_str(&format!(
            "| S3.RING | same | stop the PWM only (PERMIT held); trigger on the last edge; ten times each: pan; no pan ({} kHz only); pan raised {} mm on insulating blocks | TP20 within ±{} mV of {} V after **≤ {} µs**; **stop over {} µs** |\n",
            n(PWM_HZ / 1e3, 0),
            n(LIFT_MM[0], 0),
            n(2.91 * gain * 1000.0, 0),
            n(zero, 2),
            n(RING_PASS_US, 0),
            n(RING_STOP_US, 0),
        ));
        s.push_str(&format!(
            "| S3.STOP | same | ten STOPs from {} A | {} at the end; TP54 stays high |\n",
            n(ctg, 0),
            self.sig("S3.STOP.d")
        ));
        s.push_str(&format!(
            "| S3.LATP / S3.LATN | same | from {} A, **{}** while PWM runs (wrong on purpose), then PWM off; cycle 3.3 V; five times | {} then {} every time |\n",
            n(ctg, 0),
            "PERMIT low",
            self.sig("S3.LATP.a"),
            self.sig("S3.LATP.b"),
        ));
        s.push_str(&format!(
            "| S3.PAN | same | bursts at {} kHz: no pan, each pan, aluminium, raised {} and {} mm; three each | pan and no-pan differ by more than the repeat scatter (threshold is firmware's) |\n",
            n(PWM_HZ / 1e3, 0),
            n(LIFT_MM[0], 0),
            n(LIFT_MM[1], 0),
        ));
        s.push_str(&format!(
            "\n**S3.SW, before any higher voltage** ({} V, {} A; probes and ground springs fitted dead):\n\n\
             | Measure | Pass |\n|---|---|\n\
             | each FET gate-source, ringing included | −10 to +19 V |\n\
             | each FET drain-source as its gate crosses 4 V at turn-on | below 20 V (needs about 8 A at the switching instant) |\n\
             | U1, U2 pins 1, 2, 5 to pin 4 | low < 0.8 V, high > 2.3 V, or excursion < 4 ns |\n\
             | C12, C13, C19, C20 | case rise ≤ 20 K; peak ≤ 500 V |\n\n\
             With no pan never go below {} kHz. **Stop** if TP20 leaves {} ±{} V ({} A peak), a supply limits, or a temperature limit is reached.\n\n\
             **S3.HV** (optional, hazardous; U71 fitted, guard closed): S3.BUS, then S3.RING bursts, pan on, from a floating **{} V, {} A** supply. R30.1 and J4.11 − J4.12 {} ±0.02 V.\n",
            n(bus_v, 0),
            n(ctg, 0),
            n(PWM_HZ / 1e3, 0),
            n(zero, 2),
            n(gain * stop_i, 2),
            n(stop_i, 0),
            n(HV_V, 0),
            g(HV_LIM_A),
            n(HV_V * vs, 3),
        ));
        s
    }

    fn stage4(&self, o: &Other) -> String {
        let vs = self.vsense_ratio();
        assert!(self.stim("S2.7.b").drive["permit"].0 == 0.0, "mains start order must keep PERMIT low");
        let close = format!("{} → {}", self.change("S2.3.r0", "S2.7.a"), self.change("S2.7.a", "S2.7.b"));
        let mut s = format!(
            "| Step | Do | Expect | Stop if |\n|---|---|---|---|\n\
             | S4.0 | D&L; every row of INTERFACE.md \"Unpowered checks\"; then links {}-{}, {}-{} and the power wiring | as tabled there (R1 {} Ω; K3 released, 1/L1 to 2/T1: **{} to {} Ω**) | any row fails |\n\
             | S4.1 | GFCI test button; J1 on, controls on, commands low; **measure the line at J1** | GFCI trips and resets; J4.11 − J4.12 < 0.05 V; H1 off; {} | line below {} V, or bus voltage with contactors open |\n\
             | S4.2 | {close}. **PERMIT and PWM stay low** | {}; J11.11 high; K3 closes and H1 lights {} to {} ms after the second contactor (limits {} to {} ms); after {} s the table below; line current peak ≤ {} A | **H1 dark {} s after the second contactor: HOLD low, D&L, never PWM.** Same for BUS_FAULT or bus outside the table |\n\
             | S4.3 | HOLD low, then FIRE low | J11.9, J11.10 low within {} ms; J4.11 − J4.12 under {} V within 30 s | a mirror stays high |\n\
             | S4.4 | INTERFACE.md \"Powered checks\" (K2-to-K3 time and bus peak, 20 starts each; both K4 fault rows) | bus peak ≤ {} × line + {} V; the rest as tabled there | any row fails |\n",
            self.jack("rect_p"),
            self.jack("bus_p"),
            self.jack("rect_n"),
            self.jack("hv_ret"),
            g(o.r1),
            g(o.window.0),
            g(o.window.1),
            self.sig("S2.0"),
            g(START_MIN_V),
            self.sig("S2.7.b"),
            g(o.k3_ms[2]),
            g(o.k3_ms[3]),
            g(o.k3_ms[0]),
            g(o.k3_ms[1]),
            g(o.permit_s),
            g(o.line_peak_a),
            g(H1_DEADLINE_S),
            n(o.mirror_ms, 0),
            n(DL_PASS_V * vs, 3),
            g(o.peak.0),
            g(o.peak.1),
        );
        s.push_str(&format!("\nStart only with **at least {} V RMS measured** at J1: K3 is sure to close only from {} V. K3 voltages and peaks are the precharge folder's simulation (\"early\" is the {} ms limit):\n\n", g(START_MIN_V), g(o.min_line_v), g(o.k3_ms[0])));
        s.push_str("| Line at J1 | Bus when K3 makes, lowest (early / normal) | Start peak, highest (early / normal) | Bus 0.5 s after | **J4.11 − J4.12 after** |\n|---|---|---|---|---|\n");
        let band = |after: f64| format!("**{} to {} V**", n((after - o.tol.0) * vs, 2), n((after + o.tol.1) * vs, 2));
        let low = START_MIN_V * o.peak.0;
        s.push_str(&format!("| {} V | not simulated | not simulated | {} V | {} |\n", g(START_MIN_V), n(low, 0), band(low)));
        for &[line, make_early, make, after, peak_early, peak] in &o.bus {
            s.push_str(&format!(
                "| {} V | {} / {} V | {} / {} V | {} V | {} |\n",
                g(line),
                g(make_early),
                g(make),
                g(peak_early),
                g(peak),
                g(after),
                band(after)
            ));
        }
        s.push_str(&format!(
            "\nFIELD_24 for stages 4-5: a floating supply rated at least {} W, {} A, current limit **{} A**. K3 and H1 are now on it: about {} A with everything pulled in, at most {} A. Stop above {} A. The {} A stop of stage 2 does not apply here.\n",
            g(o.field_rating.0),
            g(o.field_rating.1),
            g(LIM_FIELD4_A),
            g(o.field_a.0),
            g(o.field_a.1),
            g(FIELD4_STOP_A),
            g(FIELD_STOP_A)
        ));
        s.push_str("\nLeave with STOP, D&L. **If F1 ever blows, treat BR1 as destroyed** (fuse I²t 2,248 A²s against BR1's 510 A²s): replace it and find the short first.\n");
        s
    }

    fn stage5(&self, o: &Other) -> String {
        let gain = self.ct_gain();
        let zero = self.read("S2.0", "TP20 CT_MON");
        let mut s = format!(
            "- **Tank current ≤ {} A RMS** (≤ {} A only with 3 to 5 m/s of air). The input limit does not bound it. Current probe, scope RMS over ≥100 ms; also stop if TP20 leaves {} ±{} V ({} A crest).\n\
             - **Air ≥ {} m/s** measured at the board before power. Never closed up without forced air, never in still air. Fan stops: STOP.\n\
             - **Start order every time:** line at least {} V, S4.2, then **wait ≥ {} s with H1 lit** and the bus in band, then {}, then PWM. H1 dark at {} s: HOLD low, D&L, never PWM. The board does not check H1.\n\
             - Start at {} kHz, lower to the current, stay above 1.15 × f0. Repeat S3.RING once per step. Record ripple and U3 rise again (retires them with R5/HV_RET heating).\n\n\
             | Step | Input RMS (true-RMS meter on the line) | Hold |\n|---|---|---|\n",
            n(TANK_RMS_A, 0),
            n(TANK_RMS_FAST_A, 0),
            n(zero, 2),
            n(gain * TANK_CREST_A, 2),
            n(TANK_CREST_A, 0),
            g(AIR_MIN_MS),
            g(START_MIN_V),
            g(o.permit_s),
            self.change("S2.7.b", "S2.7.c"),
            g(H1_DEADLINE_S),
            n(PWM_HZ / 1e3, 0),
        );
        for (k, a) in LOAD_STEPS_A.iter().enumerate() {
            s.push_str(&format!("| S5.{} | {} A | ≥{} min, until no spot moves 1 K in 5 min |\n", k + 1, g(*a), g(HOLD_MIN)));
        }
        s.push_str(&format!(
            "\n**Stop:** input over **{} A**; tank over its limit; a temperature limit; contactor drop or BUS_FAULT; fan stop; smoke, smell or arcing. Then D&L and find the cause. F1 does not hold the input limit.\n",
            n(J1_LIMIT_A, 1)
        ));
        s
    }

    fn temps(&self) -> String {
        let at = |r: &str| {
            let c = self.centre(r);
            format!("({}, {})", n(c.0, 0), n(c.1, 0))
        };
        let mut s = format!(
            "| Spot (board x, y mm) | Limit °C |\n|---|---|\n\
             | {}; C126 {} | {} |\n\
             | R5 {} | 90 |\n\
             | C38 {} | 100 |\n",
            self.board["HOTSPOTS"],
            at("C126"),
            n(HOTSPOT_C, 0),
            at("R5"),
            at("C38"),
        );
        for &(spot, c, note) in TEMPS {
            s.push_str(&format!("| {spot} | {}{note} |\n", n(c, 0)));
        }
        s.push_str(&format!("| J1 clamp | rise ≤ {} K over local air |\n", n(J1_RISE_K, 0)));
        s
    }

    fn stage6(&self) -> String {
        format!(
            "Above **{} A RMS** input needs both the owner's written decision and a J1 temperature-rise measurement at the intended current, held to equilibrium (under 1 K in 5 min): **rise ≤ {} K over local air**, thermocouple fitted dead, read without touching. 1,440 W needs about 12.6 A at 120 V.\n",
            g(J1_LIMIT_A),
            n(J1_RISE_K, 0)
        )
    }

    // ---------------------------------------------------------------- checks
    fn check_values(&self, o: &Other, failures: &mut Vec<String>) {
        let mut must = |ok: bool, what: &str| {
            if !ok {
                failures.push(format!("value check: {what}"));
            }
        };
        must(o.ring_cross_us >= 99.0 && o.ring_end_us >= 107.0, "worst ring-down case is the lift sweep");
        must(RING_PASS_US >= o.ring_cross_us, "ring pass limit covers the simulated crossing");
        must(RING_STOP_US > RING_PASS_US && STOP_WAIT_US >= 1.25 * RING_STOP_US, "stop wait is above the ring-down stop limit with margin");
        must(STOP_WAIT_US >= 1.35 * o.ring_end_us, "stop wait covers diode conduction with margin");
        let slow = self.resistance("bus_p", "hv_ret", &["R3", "R4"]);
        must(DL_WAIT_S >= slow * self.bus_uf() * 1e-6 * (o.ovp.1 / DL_PASS_V).ln(), "discharge wait covers a failed bleed pair");
        must(DL_WAIT_S >= 10.0 * self.resistance("res_a", "sw_b", &[]) * self.tank_uf() * 1e-6, "discharge wait covers the tank");
        must(DL_PASS_V <= 5.0, "discharged threshold");
        must((self.resistance("bus_p", "hv_ret", &[]) - 254e3).abs() < 2e3, "bus bleed is the value derived from R3/R4 and the dividers");
        for (r, mpn) in [("C5", "B32676G1905K000"), ("C6", "B32676G1905K000"), ("C38", "B32652A0104K000"), ("C21", "B32654A1104K000"), ("C151", "B32654A1104K000"), ("L1", "B82726S2203A020"), ("BR1", "GBJ2510-F")] {
            must(self.mpns.get(r).map(String::as_str) == Some(mpn), &format!("{r} is still {mpn}"));
        }
        for r in ["R10", "R12", "R18", "R20"] {
            must(self.mpns.get(r).map(String::as_str) == Some("CRCW12063R90FKEAHP"), "gate resistors are the pulse-rated part");
        }
        let five = |net: &str, neg: &str| self.stim("S2.0").rails[net] - self.stim("S2.0").rails[neg];
        must(
            (HOT5.0..=HOT5.1).contains(&five("bias_ha.monitor-v5", "n_ha")) && (HOT5.0..=HOT5.1).contains(&five("bias_hb.monitor-v5", "n_hb")),
            "model monitor rails sit in the printed band",
        );
        // precharge figures must be self-consistent
        must(o.window.0 >= 0.9 * o.r1 && o.window.0 <= 0.96 * o.r1 && o.window.1 >= 1.04 * o.r1 && o.window.1 <= 1.1 * o.r1, "K3 resistance window brackets R1");
        must(o.k3_ms[0] < o.k3_ms[2] && o.k3_ms[2] < o.k3_ms[3] && o.k3_ms[3] < o.k3_ms[1], "K3 time limits bracket the expected times");
        must(o.permit_s >= 0.5 && o.permit_s * 1000.0 >= 3.0 * o.k3_ms[1], "PERMIT wait covers K3 closing");
        must(o.min_line_v > 96.0 && START_MIN_V >= 110.0 && START_MIN_V >= o.min_line_v + 4.0, "mains start line floor is above K3's sure-close voltage");
        must(H1_DEADLINE_S <= 0.5 && H1_DEADLINE_S <= o.permit_s && H1_DEADLINE_S * 1000.0 >= 3.0 * o.k3_ms[1], "lamp deadline");
        for b in &o.bus {
            must((b[3] - b[0] * o.peak.0).abs() <= 2.0 && b[1] < b[2] && b[2] < b[3], "bus-at-K3 table matches the line voltage");
            must(b[4] >= b[5] && b[4] < o.ovp.0 - 30.0, "start peak stays below OVP");
        }
        must(o.mirror_ms >= 100.0 && MIRROR_LATCH_MS >= 88.55, "mirror times cover contactor release and closing");
        must(LATCH_OFF_S >= 1.0, "latch power-off is longer than the supervisor delay");
        must(BOX_SUPERVISOR_V * 0.98 > 2.93 * 1.02 && BOX_SCOPE_V > 2.93 * 1.02 && BOX_SCOPE_V < 3.3 * 0.95, "box supervisor sits above the board's");
        must(RELEASE_ACCEPT_MS <= 40.0 && RELEASE_REPORT_MS <= 30.0, "release limits against the 20-30 ms data sheet");
        must(KEL_A <= 5.0 && KEL_V_LIMIT <= 3.0 && KEL_ON_S <= 20.0, "sense check stays inside its thermal assumption");
        must((self.stim("S2.KEL.a").drive["ocp_kelvin_n"].0 / 0.001 - KEL_A).abs() < 1e-6, "model simulates the printed sense current");
        must(LIM_3V3_A <= 0.2, "3.3 V limit");
        must((1.5 * 0.227..=0.5).contains(&LIM_FIELD_A) && (1.2 * 0.227..=LIM_FIELD_A).contains(&FIELD_STOP_A), "FIELD limits against the coil load");
        must(
            o.field_a.0 < o.field_a.1 && o.field_a.1 < FIELD4_STOP_A && FIELD4_STOP_A < LIM_FIELD4_A && LIM_FIELD4_A <= o.field_rating.1,
            "stage 4 FIELD limits against the load with K3 and H1",
        );
        must(LIM_J414_A >= 2.0 * (4.0 - 1.65) / (self.r("R47") + self.r("R42")) && LIM_J414_A <= 0.01, "J4.14 limit");
        let bus_v = self.bus_v();
        must(bus_v <= 48.0, "first DC bus voltage");
        must(BUS_LIM_DC_A >= 2.0 * bus_v / self.resistance("bus_p", "hv_ret", &[]) && BUS_LIM_DC_A <= 0.1, "bus DC limit");
        let worst = self.tank_peak(bus_v, PWM_HZ, o.l_pan.0, 3.0).powi(2) / 2.0 * 3.0;
        must(bus_v * BUS_LIM_A >= worst && BUS_LIM_A <= 4.0, "48 V limit covers the worst studied pan and no more than 4 A");
        must(HV_LIM_A <= 2.0 && HV_V <= 170.0 && LOW_LIM_A <= 0.5 && LOW_V <= 12.0, "bus supply ceilings");
        must(self.ctg_a() >= 2.0 * 3.5 && self.ctg_a() <= 10.0, "gain check current");
        must(J1_LIMIT_A <= 10.0 && LOAD_STEPS_A.iter().all(|&a| a < J1_LIMIT_A) && LOAD_STEPS_A.windows(2).all(|w| w[1] > w[0]), "load steps stay under the J1 limit");
        must(TANK_RMS_A <= 15.0 && TANK_RMS_FAST_A <= 19.0 && TANK_CREST_A <= 2.0 * TANK_RMS_A && AIR_MIN_MS >= 1.0, "tank limits");
        must(ISO_SMALL_VA >= 100.0, "transformer rating");
        must(BARRIER_MM >= 4.0 && OVERLAP_MM >= 25.0 && LUG_CLEAR_MM >= 50.0 && PE_MM2 >= 2.5 && PE_OHM <= 0.1 && INSUL_MOHM >= 100.0, "barrier and bonding floors");
        must(COIL_TEST_V >= 1.5 * self.coil_peak(o), "coil test voltage");
        must(SINK_TEST_V >= 1.7 * o.ovp.1 && SINK_TEST_V <= 500.0, "sink test voltage");
        must(PS1 == (14.7, 15.3) && SPLIT.0 >= 1.9 && SPLIT.1 <= 2.1 && SPAN_ISO.0 >= 16.5 && SPAN_ISO.1 <= 17.5 && U26_RAIL.0 >= 16.5 && U26_RAIL.1 <= 17.5 && HOT5.0 >= 4.9 && HOT5.1 <= 5.1, "supply bands");
        must(J1_RISE_K <= 30.0 && HOTSPOT_C <= 105.0 && TEMPS.iter().all(|t| t.1 <= 110.0), "temperature ceilings");
    }

    // Estimates behind the bonding and supply decisions.
    fn estimates(&self, o: &Other) -> String {
        let pi = std::f64::consts::PI;
        let c_tab = 100e-12; // upper end: 13 x 16 mm tab on 0.2 mm silicone is about 46 pF
        let c_pan = 8.85e-12 * 6.0 * 0.025 / (BARRIER_MM * 1e-3);
        let cy = 4.4e-9; // C3 + C4, DE1E3RA222
        let lcm = 1.6e-3; // L1 nominal, -30/+50 %
        let f = 40e3;
        let node = 2.0 * pi * PWM_HZ * c_tab * (2f64.sqrt() * HV_V / pi);
        let coil_rms = TANK_RMS_A / (2.0 * pi * f * self.tank_uf() * 1e-6) / 2.0;
        let pan = 2.0 * pi * f * c_pan * coil_rms;
        let res = |l: f64| 1.0 / (2.0 * pi * (l * cy).sqrt()) / 1e3;
        let zy = 1.0 / (2.0 * pi * f * cy);
        let share = zy / (zy - 2.0 * pi * f * lcm).abs();
        let fault = coil_rms * 2.0 * pi * f * cy;
        format!(
            "# Estimates (generated by doc.rs; assumptions in brackets, nothing measured)\n\n\
             | Quantity | Value |\n|---|---|\n\
             | Capacitance per FET tab to sink [at most] | {:.0} pF |\n\
             | Current to PE from one switching node, {:.0} kHz, {:.0} V bus, fundamental. The two legs are antiphase and partly cancel | {:.1} mA RMS |\n\
             | Coil-to-pan capacitance [glass, relative permittivity 6, 0.025 m², {:.0} mm] | {:.0} pF |\n\
             | Coil common-mode voltage at {} A tank, 40 kHz [half the capacitor voltage] | {:.0} V RMS |\n\
             | Current to the bonded pan | {:.1} mA RMS |\n\
             | L1 with C3+C4 (4.4 nF) resonance, L1 nominal and its -30/+50 % ends | {:.0} kHz ({:.0} to {:.0} kHz) |\n\
             | Share of an earth current seen by a GFCI directly on J1 at 40 kHz; higher near the resonance | ×{:.1} |\n\
             | 60 Hz current through C3+C4 at 60 V | {:.2} mA |\n\
             | Coil shorted to the bonded pan, behind a transformer: current limited by C3+C4 | {:.2} A RMS at 40 kHz |\n\
             | Voltage that puts on the pan through 0.3 Ω of bond wire | {:.0} mV |\n\
             | Worst coil-to-PE peak [simulated tank peak {} V + {:.0} V line crest] | {:.0} V |\n\
             | Coil shorted to the bonded pan, J1 direct (stages 4-5) | an earth fault from the rectified mains: the GFCI opens; BR1 or F1 may be lost. A 2.5 mm² bond carries more than F1 passes |\n\
             | Pan heating by the bond | none: one connection closes no loop through the field |\n\n\
             **Why bond the pan:** left floating, a pan behind a failed barrier sits at tank potential with nothing to open any protection, and the next person to touch it is the path. Bonded, it stays within millivolts of earth behind a transformer, and trips the GFCI without one. The bond does not make a damaged barrier safe to use.\n\n\
             So a 5 mA GFCI directly on J1 (stages 4-5) sees an earth current of several mA at the switching frequency, close to the L1/C3+C4 resonance. **It may trip.** Its response at these frequencies is not given by its 60 Hz rating, and nothing here was measured. Behind an isolation transformer (stages 2-3) the current returns through C3/C4 and the question does not arise. Stages 4-5 keep the GFCI without a transformer because it is the only thing that clears an R1-element-to-case short.\n",
            c_tab * 1e12,
            PWM_HZ / 1e3,
            HV_V,
            node * 1e3,
            BARRIER_MM,
            c_pan * 1e12,
            TANK_RMS_A,
            coil_rms,
            pan * 1e3,
            res(lcm),
            res(lcm * 1.5),
            res(lcm * 0.7),
            share,
            2.0 * pi * 60.0 * cy * 60.0 * 1e3,
            fault,
            fault * 0.3 * 1e3,
            o.tank_sim_peak_v,
            LINE_MAX_V * 2f64.sqrt(),
            self.coil_peak(o)
        )
    }
}

// Numbers, polarities, command states and signatures may not be typed into the template.
fn lint(template: &str, failures: &mut Vec<String>) {
    for (k, line) in template.lines().enumerate().filter(|(_, l)| !l.starts_with('#')) {
        let mut text = line.to_string();
        while let Some(a) = text.find("{{") {
            let b = text[a..].find("}}").map(|b| a + b + 2).unwrap_or(text.len());
            text.replace_range(a..b, " ");
        }
        let text = text.replace("3.3 V", " ").replace("FIELD_24", " ").replace("TP5 to TP25", " ");
        // list numbering and stage references are not values
        let body = text
            .trim_start()
            .split_once(". ")
            .filter(|(a, _)| !a.is_empty() && a.chars().all(|c| c.is_ascii_digit()))
            .map(|x| x.1.to_string())
            .unwrap_or(text.clone());
        let mut previous = String::new();
        for word in body.split(|c: char| c.is_whitespace() || "/,;:()[]`*|→".contains(c)).filter(|w| !w.is_empty()) {
            let stage = previous.to_lowercase().starts_with("stage");
            previous = word.to_string();
            if stage || !word.chars().any(|c| c.is_ascii_digit()) {
                continue;
            }
            // designators (J4.14, TP56, R38), ranges of them, step ids
            let ok = word.trim_end_matches('.').split('-').all(|w| {
                let letters = w.chars().take_while(|c| c.is_ascii_uppercase()).count();
                let tail = &w[letters..];
                w == "CO2"
                    || (letters > 0
                        && tail.starts_with(|c: char| c.is_ascii_digit())
                        && (tail.chars().all(|c| c.is_ascii_digit() || c == '.') || w.starts_with('S')))
            });
            if !ok {
                failures.push(format!("template line {}: number \"{word}\" must come from the source", k + 1));
            }
        }
        for bad in ["+ J", "− J", "+J", "−J", "PERMIT low", "PERMIT high", "PWM low", "PWM high", "PWM on", "FIRE low", "FIRE high", "HOLD low", "HOLD high", "WINDOW low", "WINDOW high"] {
            if text.contains(bad) && !text.contains("Never drop") {
                failures.push(format!("template line {}: \"{bad}\" must come from the source", k + 1));
            }
        }
        for s in SIGNATURES {
            if text.split(|c: char| !(c.is_ascii_uppercase() || c == '-' || c == '+')).any(|w| w == s.0) {
                failures.push(format!("template line {}: signature {} must come from the source", k + 1, s.0));
            }
        }
    }
}

const BEGIN: &str = "<!-- uncovered:begin (written by check.sh --write) -->";
const END: &str = "<!-- uncovered:end -->";

pub fn render(ctx: &Ctx, outdir: &str, failures: &mut Vec<String>) {
    let o = read_other(&ctx.dir, failures);
    ctx.check_values(&o, failures);
    let template = fs::read_to_string(format!("{}/procedure.tmpl.md", ctx.dir)).expect("procedure.tmpl.md");
    lint(&template, failures);
    let mut doc = template.clone();
    let blocks: Vec<(&str, String)> = vec![
        ("board", ctx.board()),
        ("isolation", ctx.isolation()),
        ("dl", ctx.dl(&o)),
        ("barrier", ctx.barrier(&o)),
        ("box_pins", ctx.box_pins()),
        ("commands", ctx.commands(&o)),
        ("latches", ctx.latches()),
        ("stage0", ctx.stage0(rv1_pitch(&ctx.notes, failures))),
        ("stage1", ctx.stage1()),
        ("stage2_supplies", ctx.stage2_supplies()),
        ("stage2_readings", ctx.stage2_readings(failures)),
        ("stage2_arm", ctx.stage2_arm(failures)),
        ("stage2_trips", ctx.stage2_trips(failures)),
        ("stage2_other", ctx.stage2_other()),
        ("stage2_kel", ctx.stage2_kel()),
        ("stage2_lat", ctx.stage2_lat(failures)),
        ("stage2_timed", ctx.stage2_timed()),
        ("stage3", ctx.stage3(&o)),
        ("stage4", ctx.stage4(&o)),
        ("stage5", ctx.stage5(&o)),
        ("temps", ctx.temps()),
        ("stage6", ctx.stage6()),
    ];
    for (name, text) in &blocks {
        let key = format!("{{{{{name}}}}}");
        if doc.matches(&key).count() != 1 {
            failures.push(format!("template must use {key} exactly once"));
        }
        doc = doc.replace(&key, text.trim_end());
    }
    if doc.contains("{{") {
        failures.push("template has an unknown block".into());
    }
    for phrase in REQUIRED {
        if !doc.contains(phrase) {
            failures.push(format!("safety rule missing from the procedure: {phrase}"));
        }
    }
    fs::write(format!("{outdir}/PROCEDURE.md"), doc).unwrap();
    fs::write(format!("{outdir}/estimates.md"), ctx.estimates(&o)).unwrap();

    // README.md lists every line whose truth no check covers: the typed prose.
    let mut loose = String::from("```text\n");
    for line in template.lines() {
        let t = line.trim();
        if !t.is_empty() && !t.starts_with('#') && !(t.starts_with("{{") && t.ends_with("}}")) && !t.starts_with("|---") {
            loose.push_str(t);
            loose.push('\n');
        }
    }
    loose.push_str("```\n");
    let readme = fs::read_to_string(format!("{}/README.md", ctx.dir)).expect("README.md");
    match (readme.find(BEGIN), readme.find(END)) {
        (Some(a), Some(b)) if a < b => {
            let out = format!("{}{BEGIN}\n{loose}{}", &readme[..a], &readme[b..]);
            fs::write(format!("{outdir}/README.md"), out).unwrap();
        }
        _ => failures.push("README.md lacks the uncovered-lines markers".into()),
    }
}
