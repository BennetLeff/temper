// Event simulation of the command box from KiCad's exported netlist. argv: netlist.xml nominal|early|late|random|bench|faults [faults.tsv]
// Passive networks are solved for voltage; each capacitor to ground is a first-order state; gates,
// flip-flops, comparators, optocouplers, TL431s, the relay and the E-stop act on those voltages.
use std::collections::{BTreeMap, HashMap};
use std::{env, fs, process};

type N = usize;
#[derive(Clone, Copy, PartialEq, Debug)]
enum G { And, Or, Nand, Inv }
#[derive(Clone)]
enum Dev {
    Gate(G, Vec<N>, N),
    Ff { d: N, clk: N, clr: N, pre: N, q: Option<N>, qn: Option<N> },
    Cmp(N, N, N),
    Por(N),
}
#[derive(Clone, Default)]
struct Net { bench: bool, pins: BTreeMap<String, BTreeMap<String, N>>,
    names: Vec<String>,
    res: Vec<(N, N, f64, String)>,
    caps: Vec<(N, f64, String)>,
    diodes: Vec<(N, N, String)>, // anode, cathode
    optos: Vec<(N, N, N, N, String)>, // A K E C
    refs: Vec<(N, N, N, String)>, // K REF A
    devs: Vec<(Dev, String)>,
    relay: BTreeMap<String, N>,
    fet: (N, N, N),
}

impl Net { fn pin(&self, p: &str) -> N { let (r, k) = p.split_once('.').unwrap(); self.pins[r][k] } }
fn attr<'a>(s: &'a str, k: &str) -> &'a str {
    let key = format!(" {k}=\"");
    s.find(&key).map(|i| { let r = &s[i + key.len()..]; &r[..r.find('"').unwrap()] }).unwrap_or("")
}
fn value(v: &str) -> f64 {
    let n: String = v.chars().take_while(|c| c.is_ascii_digit() || *c == '.').collect();
    let t = &v[n.len()..];
    if t.len() > 1 { return format!("{n}.{}", &t[1..]).parse::<f64>().unwrap() * if t.starts_with('n') { 1e-9 } else { 1e-6 }; }
    n.parse::<f64>().unwrap() * match t { "k" => 1e3, "M" => 1e6, "R" | "" => 1.0, "p" => 1e-12, "n" => 1e-9, "u" => 1e-6, _ => panic!("value {v}") }
}

fn load(path: &str) -> Net {
    let text = fs::read_to_string(path).expect("netlist").replace("&gt;", ">").replace("&lt;", "<");
    let mut val = HashMap::new();
    let mut mpn = HashMap::new();
    for c in text.split("<comp ").skip(1) {
        let c = &c[..c.find("</comp>").unwrap()];
        let r = attr(&format!(" {c}"), "ref").to_string();
        let v = &c[c.find("<value>").unwrap() + 7..c.find("</value>").unwrap()];
        val.insert(r.clone(), v.to_string());
        let m = c.split("name=\"MPN\"").nth(1).map(|s| s[s.find("value=\"").map(|i| i + 7).unwrap_or(1)..].to_string()).unwrap_or_default();
        mpn.insert(r, m.trim_start_matches('>').split(|c| c == '"' || c == '<').next().unwrap_or("").to_string());
    }
    let mut net = Net::default();
    let mut pins: BTreeMap<String, BTreeMap<String, N>> = BTreeMap::new();
    for b in text.split("<net ").skip(1) {
        let b = format!(" {}", &b[..b.find("</net>").unwrap()]);
        let id = net.names.len();
        net.names.push(attr(&b, "name").trim_start_matches('/').to_string());
        for p in b.split("<node ").skip(1) {
            let p = format!(" {p}");
            pins.entry(attr(&p, "ref").into()).or_default().insert(attr(&p, "pin").into(), id);
        }
    }
    for (r, p) in &pins {
        let g = |k: &str| *p.get(k).unwrap_or_else(|| panic!("{r}.{k}"));
        let named = |k: &str| { let n = g(k); if net.names[n].starts_with("unconnected") { None } else { Some(n) } };
        let v = &val[r];
        if r.starts_with("LED") { continue; }
        match r.chars().next().unwrap() {
            'R' => net.res.push((g("1"), g("2"), value(v), r.clone())),
            'C' => {
                let (a, b) = (g("1"), g("2"));
                if net.names[b] == "GND" && net.names[a] != "3V3" && net.names[a] != "24V" && net.names[a] != "VREF" { net.caps.push((a, value(v), r.clone())); }
            }
            'D' if v == "1N4148W" || v == "1N5819HW-7-F" => net.diodes.push((g("2"), g("1"), r.clone())),
            'K' => net.relay = p.clone(),
            'Q' => net.fet = (g("1"), g("2"), g("3")),
            'U' => {
                let four = [("1", "2", "3"), ("4", "5", "6"), ("9", "10", "8"), ("12", "13", "11")];
                let kind = match v.as_str() { "SN74LVC08APWR" => Some(G::And), "SN74LVC32APWR" => Some(G::Or), "SN74LVC00APWR" => Some(G::Nand), _ => None };
                if let Some(k) = kind {
                    for (a, b, y) in four { if let Some(y) = named(y) { net.devs.push((Dev::Gate(k, vec![g(a), g(b)], y), r.clone())); } }
                } else {
                    match v.as_str() {
                        "SN74LVC14APWR" => for (a, y) in [("1", "2"), ("3", "4"), ("5", "6"), ("9", "8"), ("11", "10"), ("13", "12")] {
                            if let Some(y) = named(y) { net.devs.push((Dev::Gate(G::Inv, vec![g(a)], y), r.clone())); }
                        },
                        "74LVC74APW" => for x in [["2", "3", "1", "4", "5", "6"], ["12", "11", "13", "10", "9", "8"]] {
                            net.devs.push((Dev::Ff { d: g(x[0]), clk: g(x[1]), clr: g(x[2]), pre: g(x[3]), q: named(x[4]), qn: named(x[5]) }, r.clone()));
                        },
                        "TLV3202AIDGKR" => for (o, m, q) in [("1", "2", "3"), ("7", "6", "5")] {
                            if let Some(o) = named(o) { net.devs.push((Dev::Cmp(g(q), g(m), o), r.clone())); }
                        },
                        "TLV809EA29DBZR" => net.devs.push((Dev::Por(g("2")), r.clone())),
                        "VO617A-3" => net.optos.push((g("1"), g("2"), g("3"), g("4"), r.clone())),
                        "TL431BIDBZR" => net.refs.push((g("1"), g("2"), g("3"), r.clone())),
                        "LM4040A20IDBZR" | "SN74LVC573APWR" => {}
                        x => panic!("no model for {r} {x}"),
                    }
                }
            }
            _ => {}
        }
        let _ = &mpn;
    }
    net.pins = pins;
    net
}

#[derive(Clone, Default, Debug)]
struct Fault { out: Option<(N, bool)>, pin: Option<(usize, usize, bool)>, open: Option<String>, short: Option<String> }
#[derive(Clone)]
enum On { Always, Diode(usize), Opto(usize), Ref(usize), Fet, Relay(bool), K3, Sw(String) }
#[derive(Clone, Default)]
struct Part { nodes: Vec<N>, edges: Vec<usize>, caps: Vec<usize> }
struct Plan { e: Vec<(N, N, f64, f64, On)>, parts: Vec<Part>, stiff: Vec<bool>, out: Vec<Option<usize>> }
#[derive(Clone, Copy)]
struct Corner { vtp: f64, vtm: f64, rc: f64 }
const NOM: Corner = Corner { vtp: 1.6, vtm: 1.0, rc: 1.0 };

#[derive(Clone)]
struct Sim<'a> {
    n: &'a Net, p: std::sync::Arc<Plan>, id: std::sync::Arc<HashMap<&'a str, N>>, c: Corner, f: Fault, keys: Vec<Vec<u64>>, ckeys: Vec<Vec<u64>>, th: Vec<(f64, f64)>, watch: Vec<N>,
    t: f64, v: Vec<f64>, lvl: Vec<bool>, vc: Vec<f64>,
    src: HashMap<N, (f64, f64)>, sw: BTreeMap<String, bool>,
    clk: Vec<bool>, clr: Vec<bool>, q: Vec<bool>, od: Vec<bool>, rd: Vec<bool>, dd: Vec<bool>,
    sch: Vec<bool>, relay: bool, relay_at: Option<(f64, bool)>, power: bool, on_at: f64,
    // board model
    armed: bool, qa: bool, qb: bool, pa: f64, pb: f64, ka: bool, kb: bool, k3: bool, k3_t: f64, last: [bool; 3],
    board: bool, mains: bool, sense: [Option<bool>; 6], log: Vec<(f64, u32)>, races: usize, unsettled: usize, lamp: [bool; 8],
}
// outputs watched, in this bit order
const OUT: [&str; 10] = ["PWM_HA_C", "PWM_LA_C", "PWM_HB_C", "PWM_LB_C", "PERMIT_C", "WINDOW_C", "HOLD_A_C", "FIRE_A_C", "HOLD_B_C", "FIRE_B_C"];
const TOG: [&str; 7] = ["WINDOW", "HOLD_A", "FIRE_A", "HOLD_B", "FIRE_B", "PERMIT", "PWM"];
const LAMPS: [&str; 8] = ["ESTOP", "BF", "V3", "MIR", "BIAS", "CT", "FLD", "MODE"];
const HARNESS: [(&str, &str, &str); 12] = [("L1", "P2.1", "P2.3"), ("L2", "P2.10", "P2.2"), ("L3", "P3.8", "P3.2"), ("L4", "P3.9", "P3.4"), ("L5", "P3.10", "P3.6"), ("L6", "P3.11", "P3.7"),
    ("VN", "P2.12", "P2.4"), ("VP", "P2.11", "P2.4"), ("VP3", "P2.11", "P2.3"), ("P4A", "P4.2", "P4.5"), ("P4B", "P4.7", "P4.5"), ("LOOP", "P10.6", "P10.2")];
const COILS: [(&str, &str); 2] = [("P9.1", "P9.2"), ("P9.3", "P9.4")];
/// Pins the sheet names, and what must be on them.
const SHEET_PINS: [(&str, &str); 34] = [("P2.5", "PWM_HA_C"), ("P5.1", "BOARD_3V3"), ("P5.3", "BOARD_3V3"), ("P5.2", "GND"), ("P5.4", "GND"), ("P7.1", "RAW_HA"), ("P7.2", "RAW_LA"), ("P7.3", "RAW_HB"), ("P7.4", "RAW_LB"), ("P7.5", "GND"), ("P7.6", "3V3"),
    ("P8.1", "FIELD_IN"), ("P8.2", "FIELD-"), ("P10.1", "FIELD+"), ("P10.3", "BENCH_PLUG"), ("P10.4", "TEST_PLUG"), ("P11.1", "3V3"), ("P11.2", "SW_WINDOW"), ("P11.3", "SW_HOLD_A"), ("P11.4", "SW_FIRE_A"), ("P11.5", "SW_HOLD_B"),
    ("P11.6", "SW_FIRE_B"), ("P11.7", "SW_PERMIT"), ("P11.8", "SW_PWM"), ("P11.9", "SW_RESET"), ("P11.10", "SW_STOP_NC"), ("P12.1", "RLY+"), ("P12.2", "GND"), ("P12.3", "24V"), ("P12.5", "ESTOP_NC"), ("P6.12", "GND"), ("P6.13", "GND"), ("P6.14", "GND"), ("P1.2", "GND")];
const PWM: u32 = 15; const PERMIT: u32 = 16; const HOLDS: u32 = 64 | 256; const RELAY: u32 = 1 << 10;

impl<'a> Sim<'a> {
    fn new(n: &'a Net, c: Corner, f: Fault) -> Self {
        let id: HashMap<&str, N> = n.names.iter().enumerate().map(|(i, s)| (s.as_str(), i)).collect();
        let k = n.names.len();
        let p = Self::plan(n, &id, &f); let g = p.parts.len(); let watch = OUT.iter().map(|o| id[o]).collect();
        let mut s = Sim { n, p: p.into(), id: id.into(), c, f, keys: vec![vec![9]; g], ckeys: vec![vec![9]; g], th: vec![(0.0, 1.0); n.caps.len()], watch, t: 0.0, v: vec![0.0; k], lvl: vec![false; k], vc: vec![0.0; n.caps.len()], src: HashMap::new(), sw: BTreeMap::new(),
            clk: vec![false; n.devs.len()], clr: vec![false; n.devs.len()], q: vec![false; n.devs.len()], od: vec![false; n.optos.len()], rd: vec![false; n.refs.len()], dd: vec![false; n.diodes.len()],
            sch: vec![false; n.devs.len()], relay: false, relay_at: None, power: true, on_at: 0.0, armed: false, qa: false, qb: false, pa: 0.0, pb: 0.0, ka: false, kb: false, k3: false, k3_t: 0.0,
            last: [false; 3], board: true, mains: false, sense: [None; 6], log: vec![], races: 0, unsettled: 0, lamp: [false; 8] };
        for (net, volt, r) in [("GND", 0.0, 0.01), ("24V", 23.3, 0.1), ("FIELD-", 0.0, 0.01), ("FIELD+", 24.0, 0.1), ("BOARD_3V3", 3.3, 0.1), ("VBUS_P", 1.44, 1.0), ("VBUS_N", 1.44, 1.0)] { s.set(net, volt, r); }
        for x in ["RAW_HA", "RAW_LA", "RAW_HB", "RAW_LB"] { s.set(x, 3.3, 10.0); } // source stuck on: the gates alone must stop it
        for x in ["ESTOP1", "ESTOP2", "STOP_NC"] { s.sw.insert(x.into(), true); }
        if n.bench { for x in ["VBUS_P", "VBUS_N"] { let i = s.i(x); s.src.remove(&i); } }
        s
    }
    fn i(&self, n: &str) -> N { self.id[n] }
    fn set(&mut self, net: &str, v: f64, r: f64) { let i = self.i(net); self.src.insert(i, (v, r)); }
    fn hi(&self, net: &str) -> bool { self.lvl[self.i(net)] }
    /// Every element that can ever conduct, in a fixed order: ends, ohms, volt drop a->b, and what switches it.
    fn plan(n: &Net, id: &HashMap<&str, N>, f: &Fault) -> Plan {
        let i = |s: &str| id[s];
        let gone = |r: &String| f.open.as_ref() == Some(r);
        let shorted = |r: &String| f.short.as_ref() == Some(r);
        let mut e: Vec<(N, N, f64, f64, On)> = vec![];
        for (a, b, r, id) in &n.res { if !gone(id) { e.push((*a, *b, if shorted(id) { 0.1 } else { *r }, 0.0, On::Always)); } }
        for (k, (a, z, id)) in n.diodes.iter().enumerate() { if shorted(id) { e.push((*a, *z, 0.1, 0.0, On::Always)) } else if !gone(id) { e.push((*a, *z, 1.0, 0.6, On::Diode(k))) } }
        for (k, (a, z, em, co, id)) in n.optos.iter().enumerate() { if !gone(id) { e.push((*a, *z, 1.0, 1.2, On::Opto(k))); e.push((*co, *em, 100.0, 0.0, On::Opto(k))); } }
        for (k, (z, _, a, id)) in n.refs.iter().enumerate() { if !gone(id) { e.push((*z, *a, 1.0, 2.0, On::Ref(k))); } }
        for (a, _, id) in &n.caps { if shorted(id) { e.push((*a, i("GND"), 0.1, 0.0, On::Always)); } }
        let r = &n.relay;
        e.push((r["1"], r["2"], 1600.0, 0.0, On::Always)); e.push((n.fet.2, n.fet.1, 5.0, 0.0, On::Fet));
        for (a, b) in [("5", "6"), ("7", "8"), ("9", "10")] { e.push((r[a], r[b], 0.05, 0.0, On::Relay(true))); }
        e.push((r["3"], r["4"], 0.05, 0.0, On::Relay(false)));
        for t in TOG { e.push((i("3V3"), i(&format!("SW_{t}")), 0.05, 0.0, On::Sw(t.into()))); }
        for (k, a, b) in [("RESET", "3V3", "SW_RESET"), ("STOP_NC", "3V3", "SW_STOP_NC"), ("ESTOP1", "24V", "RLY+"), ("ESTOP2", "24V", "ESTOP_NC"), ("BENCH", "FIELD+", "BENCH_PLUG"), ("TEST", "FIELD+", "TEST_PLUG")] { e.push((i(a), i(b), 0.05, 0.0, On::Sw(k.into()))); }
        e.push((i("FIELD+"), i("K3_ON"), 0.05, 0.0, On::K3));
        if n.bench { // BENCH-TEST.md's dummy harness, by connector pin; dummy relays at the highest coil resistance the sheet allows
            for (k, a, b) in HARNESS { e.push((n.pin(a), n.pin(b), 0.05, 0.0, On::Sw(k.into()))); }
            for (a, b) in COILS { e.push((n.pin(a), n.pin(b), 3000.0, 0.0, On::Always)); }
        }
        let m = n.names.len();
        let stiff: Vec<bool> = (0..m).map(|x| ["GND", "3V3", "24V", "VREF", "FIELD+", "FIELD-", "BOARD_3V3"].contains(&n.names[x].as_str())).collect();
        let mut comp: Vec<usize> = (0..m).collect();
        fn find(c: &mut Vec<usize>, mut x: usize) -> usize { while c[x] != x { c[x] = c[c[x]]; x = c[x]; } x }
        for (a, b, ..) in &e { if !stiff[*a] && !stiff[*b] { let (p, q) = (find(&mut comp, *a), find(&mut comp, *b)); comp[p] = q; } }
        let mut g: BTreeMap<usize, Part> = BTreeMap::new();
        for x in 0..m { if !stiff[x] { let r = find(&mut comp, x); g.entry(r).or_default().nodes.push(x); } }
        for (k, (a, b, ..)) in e.iter().enumerate() { let x = if !stiff[*a] { *a } else { *b }; if !stiff[x] { let r = find(&mut comp, x); g.get_mut(&r).unwrap().edges.push(k); } }
        for (k, c) in n.caps.iter().enumerate() { if !gone(&c.2) && !shorted(&c.2) && !stiff[c.0] { let r = find(&mut comp, c.0); g.get_mut(&r).unwrap().caps.push(k); } }
        let mut out = vec![None; m];
        for (k, (d, _)) in n.devs.iter().enumerate() { match d { Dev::Gate(_, _, y) | Dev::Cmp(_, _, y) | Dev::Por(y) => out[*y] = Some(k), Dev::Ff { q, qn, .. } => for y in q.iter().chain(qn.iter()) { out[*y] = Some(k) } } }
        Plan { e, parts: g.into_values().collect(), stiff, out }
    }
    /// Node voltages with the capacitor nodes held, then each capacitor's target and resistance.
    /// A section is solved again only when something it depends on has changed.
    fn solve(&mut self) {
        let p = self.p.clone();
        let vdd = if self.power { 3.3 } else { 0.0 };
        for (x, st) in p.stiff.iter().enumerate() { if *st { self.v[x] = match self.n.names[x].as_str() { "3V3" => vdd, "VREF" => if self.power { 2.048 } else { 0.0 }, _ => self.src.get(&x).map_or(0.0, |s| s.0) }; } }
        let k3 = *self.sw.get("K3PLUG").unwrap_or(&false) && self.k3; let fet = self.v[self.n.fet.0] > 0.6; // Q1, an NPN: on from the lowest base voltage
        for (gi, part) in p.parts.iter().enumerate() {
            let on: Vec<bool> = part.edges.iter().map(|k| match &p.e[*k].4 { On::Always => true, On::Diode(k) => self.dd[*k], On::Opto(k) => self.od[*k], On::Ref(k) => self.rd[*k], On::Fet => fet, On::Relay(x) => self.relay == *x, On::K3 => k3, On::Sw(s) => *self.sw.get(s).unwrap_or(&false) }).collect();
            let fix = |x: N| -> Option<(f64, f64)> { if let Some(s) = self.src.get(&x) { return Some(*s); } if self.power && p.out[x].is_some() { return Some((if self.lvl[x] { vdd } else { 0.0 }, 10.0)); } None };
            let mut key: Vec<u64> = on.iter().map(|b| *b as u64).collect();
            for x in &part.nodes { if let Some((v, r)) = fix(*x) { key.push(v.to_bits()); key.push(r.to_bits()); } else { key.push(1); } }
            for k in &part.edges { for x in [p.e[*k].0, p.e[*k].1] { if p.stiff[x] { key.push(self.v[x].to_bits()); } } }
            let same = self.keys[gi] == key;
            let caps: Vec<u64> = part.caps.iter().map(|k| self.vc[*k].to_bits()).collect();
            if same && self.ckeys[gi] == caps { continue; }
            let z = part.nodes.len();
            let ix = |x: N| part.nodes.iter().position(|y| *y == x);
            let run = |free: Option<N>, inject: bool| -> Vec<f64> {
                let mut a = vec![vec![0.0; z + 1]; z];
                for i in 0..z { a[i][i] += 1e-9; }
                for (o, k) in on.iter().zip(&part.edges) {
                    if !o { continue; }
                    let (pp, q, r, d, _) = &p.e[*k]; let g = 1.0 / r; let d = if inject { 0.0 } else { *d };
                    let fv = |x: N| if inject { 0.0 } else { self.v[x] };
                    match (if p.stiff[*pp] { None } else { ix(*pp) }, if p.stiff[*q] { None } else { ix(*q) }) {
                        (Some(i), Some(j)) => { a[i][i] += g; a[j][j] += g; a[i][j] -= g; a[j][i] -= g; a[i][z] += g * d; a[j][z] -= g * d; }
                        (Some(i), None) => { a[i][i] += g; a[i][z] += g * (fv(*q) + d); }
                        (None, Some(j)) => { a[j][j] += g; a[j][z] += g * (fv(*pp) - d); }
                        _ => {}
                    }
                }
                for (i, x) in part.nodes.iter().enumerate() {
                    if let Some((v, r)) = fix(*x) { a[i][i] += 1.0 / r; if !inject { a[i][z] += v / r; } }
                    if inject && Some(*x) == free { a[i][z] += 1.0; }
                }
                if free.is_none() { for k in &part.caps { let i = ix(self.n.caps[*k].0).unwrap(); a[i][i] += 1e6; a[i][z] += self.vc[*k] * 1e6; } }
                for i in 0..z {
                    let q = (i..z).max_by(|&x, &y| a[x][i].abs().partial_cmp(&a[y][i].abs()).unwrap()).unwrap(); a.swap(i, q);
                    for j in i + 1..z { let w = a[j][i] / a[i][i]; if w != 0.0 { for k in i..=z { let t = a[i][k]; a[j][k] -= w * t; } } }
                }
                let mut x = vec![0.0; z];
                for i in (0..z).rev() { x[i] = (a[i][z] - (i + 1..z).map(|j| a[i][j] * x[j]).sum::<f64>()) / a[i][i]; }
                x
            };
            let x = run(None, false);
            let th: Vec<(usize, (f64, f64))> = if same { vec![] } else { part.caps.iter().map(|k| { let c = self.n.caps[*k].0; let i = ix(c).unwrap(); (*k, (run(Some(c), false)[i], run(Some(c), true)[i])) }).collect() };
            for (k, t) in th { self.th[k] = t; }
            for (i, node) in part.nodes.iter().enumerate() { self.v[*node] = x[i]; }
            self.keys[gi] = key; self.ckeys[gi] = caps;
        }
    }
    fn input(&mut self, dev: usize, pin: usize, net: N, schmitt: bool) -> bool {
        if let Some((d, p, s)) = self.f.pin { if d == dev && p == pin { return s; } }
        let v = self.v[net];
        if schmitt {
            let old = self.sch[dev];
            let new = if old { v > self.c.vtm } else { v > self.c.vtp };
            self.sch[dev] = new; new
        } else { v > 1.5 }
    }
    /// Settle everything at the present instant; returns capacitor targets.
    fn settle(&mut self) -> Vec<(f64, f64)> {
        for _ in 0..200 {
            self.solve();
            let mut change = false;
            for k in 0..self.n.diodes.len() { let (a, c, _) = self.n.diodes[k]; let on = self.v[a] - self.v[c] > if self.dd[k] { 0.599 } else { 0.601 }; if on != self.dd[k] { self.dd[k] = on; change = true; } }
            for k in 0..self.n.refs.len() { let (_, r, a, _) = self.n.refs[k]; let on = self.v[r] - self.v[a] > 2.495; if on != self.rd[k] { self.rd[k] = on; change = true; } }
            for k in 0..self.n.optos.len() { let (a, c, ..) = self.n.optos[k]; let on = self.v[a] - self.v[c] > if self.od[k] { 1.201 } else { 1.25 }; if on != self.od[k] { self.od[k] = on; change = true; } }
            let mut next = self.lvl.clone();
            let net = self.n;
            for k in 0..net.devs.len() {
                match &net.devs[k].0 {
                    Dev::Gate(g, ins, y) => {
                        let a = self.input(k, 0, ins[0], *g == G::Inv); let b = ins.len() > 1 && self.input(k, 1, ins[1], false); let x = [a, b];
                        next[*y] = match g { G::And => x[0] && x[1], G::Or => x[0] || x[1], G::Nand => !(x[0] && x[1]), G::Inv => !x[0] };
                    }
                    Dev::Cmp(p, m, y) => next[*y] = self.v[*p] > self.v[*m],
                    Dev::Por(y) => next[*y] = self.power && self.t - self.on_at > 0.13,
                    Dev::Ff { d, clk, clr, pre, q, qn } => {
                        let (d, c, r, p) = (self.input(k, 0, *d, false), self.input(k, 1, *clk, false), self.input(k, 2, *clr, false), self.input(k, 3, *pre, false));
                        if !p { self.q[k] = true } else if !r { self.q[k] = false } else if c && !self.clk[k] {
                            if self.clr[k] { self.q[k] = d } else { self.races += 1 } // clock with the clear just released: count, keep state
                        }
                        self.clk[k] = c; self.clr[k] = r;
                        if let Some(q) = q { next[*q] = self.q[k]; } if let Some(q) = qn { next[*q] = !self.q[k]; }
                    }
                }
            }
            if let Some((o, s)) = self.f.out { next[o] = s; }
            if !self.power { next.iter_mut().for_each(|x| *x = false); self.q.iter_mut().for_each(|x| *x = false); }
            if net.bench && self.power && self.v[net.pin("U10.11")] > 1.5 { for (k, c) in LAMPS.iter().enumerate() { // through the lamp chip: D pin is 21 - Q pin
                let q = net.pins["U10"].iter().find(|p| net.names[*p.1] == format!("L_{c}")).unwrap().0.parse::<usize>().unwrap();
                self.lamp[k] = self.v[net.pin(&format!("U10.{}", 21 - q))] < 1.5; } }
            if next != self.lvl { self.lvl = next; change = true; }
            // relay coil
            let coil = self.v[self.n.relay["1"]] - self.v[self.n.relay["2"]] > 14.0;
            if coil == self.relay { self.relay_at = None } else if self.relay_at.map_or(true, |r| r.1 != coil) { self.relay_at = Some((self.t + if coil { 0.02 } else { 0.008 }, coil)); }
            if !change { return self.th.clone(); }
            }
        self.unsettled += 1; self.th.clone()
    }
    fn outputs(&self) -> u32 { self.watch.iter().enumerate().map(|(k, n)| ((self.v[*n] > 1.5) as u32) << k).sum::<u32>() | if self.relay { RELAY } else { 0 } }
    /// Bench 1 as the box sees it: arm latch, coil latches, contactors, mirrors, bias report.
    fn board_step(&mut self) {
        if self.n.bench { return; }
        let o = self.outputs();
        let now = [o & PERMIT != 0, o & 128 != 0, o & 512 != 0];
        let ok = self.board && self.sense[0] != Some(true);
        if !ok || o & 32 == 0 || o & PERMIT == 0 { self.armed = false } else if now[0] && !self.last[0] { self.armed = o & PWM == 0; }
        for (q, h, f) in [(0, 64u32, 1), (1, 256, 2)] {
            let r = if q == 0 { &mut self.qa } else { &mut self.qb };
            if !ok || o & h == 0 { *r = false } else if now[f] && !self.last[f] { *r = true }
        }
        self.last = now;
        for z in 0..2 {
            let (want, k, p) = if z == 0 { (self.qa && self.relay, &mut self.ka, &mut self.pa) } else { (self.qb && self.relay, &mut self.kb, &mut self.pb) };
            if want == *k { *p = 0.0 } else if *p == 0.0 { *p = self.t + if want { 0.08 } else { 0.025 } } else if self.t >= *p { *k = want; *p = 0.0 }
        }
        let k3 = self.mains && self.ka && self.kb;
        if k3 == self.k3 { self.k3_t = 0.0 } else if self.k3_t == 0.0 { self.k3_t = self.t + if k3 { 0.09 } else { 0.025 } } else if self.t >= self.k3_t { self.k3 = k3; self.k3_t = 0.0 }
        let pwr = self.board;
        let sig = [self.sense[0].unwrap_or(!pwr), self.sense[1].unwrap_or(false), self.sense[2].unwrap_or(self.ka), self.sense[3].unwrap_or(self.kb), self.sense[4].unwrap_or(self.mains && self.ka && self.kb), self.sense[5].unwrap_or(self.armed)];
        for (k, (net, r)) in [("BUS_FAULT_C", 50.0), ("SENSE_CT", 1e4), ("SENSE_A", 2e4), ("SENSE_B", 2e4), ("SENSE_BUS", 1e4), ("BIAS_GOOD_C", 2e4)].iter().enumerate() { self.set(net, if sig[k] { 3.3 } else { 0.0 }, *r); }
        let live = self.mains && self.ka && self.kb;
        if self.sense[4].is_none() { self.set("VBUS_P", if live { 1.44 + 0.65 } else { 1.44 }, 1.0); self.set("VBUS_N", if live { 1.44 - 0.65 } else { 1.44 }, 1.0); }
    }
    fn run(&mut self, dur: f64) {
        let end = self.t + dur; let mut steps = 0;
        loop {
            steps += 1; let least = if steps > 3000 { dur / 1000.0 } else { 1e-8 }; // a chattering fault may not stall the run
            let mut th = self.settle();
            for _ in 0..6 { let was = (self.outputs(), self.ka, self.kb, self.k3, self.armed, self.qa, self.qb); self.board_step(); th = self.settle(); if was == (self.outputs(), self.ka, self.kb, self.k3, self.armed, self.qa, self.qb) { break; } }
            let o = self.outputs();
            if self.log.last().map_or(true, |l| l.1 != o) { self.log.push((self.t, o)); }
            let mut next = end;
            for x in [self.pa, self.pb, self.k3_t] { if x > self.t { next = next.min(x); } }
            if let Some((x, on)) = self.relay_at { if x <= self.t { self.relay = on; self.relay_at = None; continue; } next = next.min(x); }
            if self.power && self.t < self.on_at + 0.1301 { next = next.min(self.on_at + 0.1301); }
            let mut lv = vec![self.c.vtp, self.c.vtm, 2.048, 0.0]; lv.pop();
            for (k, c) in self.n.caps.iter().enumerate() {
                let (inf, r) = th[k]; let tau = (r * c.1 * self.c.rc).max(1e-12); let v = self.vc[k];
                if (inf - v).abs() < 1e-6 { continue; }
                let mut near = f64::INFINITY;
                for l in lv.iter().copied().chain([inf - (inf - v) * 0.35]) {
                    let l = l + 1e-4 * (inf - v).signum();
                    if (l - v) * (inf - v) > 0.0 && (inf - l) * (inf - v) > 0.0 { near = near.min(tau * ((inf - v) / (inf - l)).ln()); }
                }
                if near.is_finite() { next = next.min(self.t + near.max(1e-8)); }
            }
            let next = next.min(end).max(self.t + least);
            let dt = next - self.t;
            for (k, c) in self.n.caps.iter().enumerate() {
                let (inf, r) = th[k]; let tau = (r * c.1 * self.c.rc).max(1e-12);
                self.vc[k] = inf + (self.vc[k] - inf) * (-dt / tau).exp();
            }
            self.t = next;
            if self.t >= end - 1e-9 { break; }
        }
        self.settle();
    }
    fn sw(&mut self, k: &str, on: bool) { self.sw.insert(k.into(), on); }
    fn toggles(&mut self, l: &[&str], on: bool) { for t in l { self.sw(t, on); } self.run(0.05); }
    fn reset(&mut self) { self.sw("RESET", true); self.run(0.05); self.sw("RESET", false); self.run(0.06); }
    fn mode(&mut self, m: &str) { for x in ["TEST", "BENCH", "K3PLUG"] { self.sw(x, x == m); } self.mains = m == "K3PLUG"; self.run(0.05); }
    fn start(&mut self, m: &str) -> bool {
        self.mode(m); self.run(0.3); self.reset();
        if m == "K3PLUG" {
            self.toggles(&["WINDOW", "HOLD_A", "HOLD_B"], true); self.toggles(&["FIRE_A", "FIRE_B"], true); self.run(2.0); self.toggles(&["PERMIT"], true);
        } else {
            self.toggles(&["WINDOW", "HOLD_A", "HOLD_B"], true); self.toggles(&["PERMIT"], true); self.toggles(&["FIRE_A", "FIRE_B"], true); self.run(0.8);
        }
        self.run(0.2); self.toggles(&["PWM"], true);
        self.outputs() == 0x7ff && self.ka && self.kb
    }
}

const DEMANDS: [&str; 18] = ["E-stop", "STOP", "BUS_FAULT pulse", "3.3 V low", "3.3 V high", "3.3 V lost", "contactor A drops", "contactor B drops", "BIAS_GOOD falls", "CT after stop",
    "FIELD low", "FIELD high", "FIELD lost", "K3 drops", "mode plug pulled", "box power lost", "J4 cable pulled", "J11 cable pulled"];

fn demand(s: &mut Sim, d: &str) {
    match d {
        "E-stop" => { s.sw("ESTOP1", false); s.sw("ESTOP2", false); }
        "STOP" => { s.sw("STOP_NC", false); s.run(0.05); s.sw("STOP_NC", true); }
        "BUS_FAULT pulse" => { s.sense[0] = Some(true); s.run(2e-6); s.sense[0] = None; }
        "3.3 V low" => { s.set("BOARD_3V3", 2.989, 0.1); s.run(10e-6); s.set("BOARD_3V3", 3.3, 0.1); }
        "3.3 V high" => s.set("BOARD_3V3", 3.6, 0.1),
        "3.3 V lost" => { s.board = false; s.set("BOARD_3V3", 0.0, 0.1); }
        "contactor A drops" => { s.sense[2] = Some(false); }
        "contactor B drops" => { s.sense[3] = Some(false); }
        "BIAS_GOOD falls" => s.sense[5] = Some(false),
        "CT after stop" => { s.sw("PWM", false); s.run(0.05); s.sense[1] = Some(true); s.run(50e-6); s.sense[1] = None; }
        "FIELD low" => s.set("FIELD+", 20.5, 0.1),
        "FIELD high" => s.set("FIELD+", 27.5, 0.1),
        "FIELD lost" => { s.set("FIELD+", 0.0, 0.1); s.sense[2] = Some(true); s.sense[3] = Some(true); } // mirrors go blind
        "K3 drops" => { s.mains = false; s.sense[4] = Some(true); }
        "mode plug pulled" => { for x in ["TEST", "BENCH", "K3PLUG"] { s.sw(x, false); } }
        "box power lost" => { s.power = false; s.set("24V", 0.0, 1e3); }
        "J4 cable pulled" => { for x in ["BUS_FAULT_C", "BIAS_GOOD_C", "BOARD_3V3"] { let i = s.i(x); s.src.remove(&i); } }
        "J11 cable pulled" => {}
        _ => panic!("{d}"),
    }
}
/// Pulled cables need the board model silenced, so run them with the sources removed.
fn after(s: &mut Sim, d: &str, dur: f64) {
    let drop: &[&str] = match d { "J4 cable pulled" => &["BUS_FAULT_C", "BIAS_GOOD_C", "BOARD_3V3"], "J11 cable pulled" => &["SENSE_CT", "SENSE_A", "SENSE_B", "SENSE_BUS"], _ => &[] };
    if drop.is_empty() { s.run(dur); return; }
    for x in drop { let i = s.i(x); s.src.insert(i, (0.0, 1e12)); }
    let end = s.t + dur;
    while s.t < end { let th = s.settle(); let o = s.outputs(); if s.log.last().map_or(true, |l| l.1 != o) { s.log.push((s.t, o)); }
        let dt = 2e-6f64.max((end - s.t) / 400.0);
        for (k, c) in s.n.caps.iter().enumerate() { let (inf, r) = th[k]; s.vc[k] = inf + (s.vc[k] - inf) * (-dt / (r * c.1).max(1e-12)).exp(); }
        if let Some((x, on)) = s.relay_at { if x <= s.t { s.relay = on; s.relay_at = None; } }
        s.t += dt; }
}
/// Safe: no PWM, and the coils lose power by the commands or by the relay.
fn safe(s: &Sim) -> bool { let o = s.outputs(); o & PWM == 0 && (o & HOLDS == 0 || o & RELAY == 0) }

/// BENCH-TEST.md, step by step, on one good board from start to finish. A row that a good board fails is a mistake in the sheet.
fn bench(n: &Net, cn: &str, c: Corner) -> Vec<(bool, String)> {
    let mut out = vec![];
    let mut row = |ok: bool, what: &str| out.push((ok, format!("{cn}: sheet {what}")));
    let pico = |s: &mut Sim, on: bool| for x in ["RAW_HA", "RAW_LA", "RAW_HB", "RAW_LB"] { s.set(x, if on { 3.3 } else { 0.0 }, 10.0); };
    let lit = |s: &Sim| -> String { LAMPS.iter().zip(s.lamp).filter(|x| x.1).map(|x| *x.0).collect::<Vec<_>>().join("+") };
    let ok = |s: &Sim| s.hi("OK1") && s.hi("OK2");
    let dark = |s: &Sim| !s.hi("OK1") && !s.hi("OK2");
    let coils = |s: &Sim| COILS.map(|(a, b)| s.v[n.pin(a)] - s.v[n.pin(b)]);
    let both_in = |s: &Sim| coils(s).iter().all(|v| *v > 19.0); let both_out = |s: &Sim| coils(s).iter().all(|v| *v < 1.0);
    let k3 = |s: &Sim| s.v[n.pin("P10.6")] - s.v[n.pin("P8.2")];
    let off = |s: &mut Sim| { for t in TOG { s.sw(t, false); } s.run(0.3); };
    let reset = |s: &mut Sim| { off(s); s.sw("RESET", true); s.run(0.3); s.sw("RESET", false); s.run(0.3); };
    let on = |s: &mut Sim, l: &[&str]| for t in l { s.sw(t, true); s.run(0.3); };
    let arm = |s: &mut Sim| { reset(s); on(s, &["WINDOW", "HOLD_A", "HOLD_B", "FIRE_A", "FIRE_B", "PERMIT"]); s.run(0.7); on(s, &["PWM"]); s.outputs() == 0x7ff && ok(s) && both_in(s) && lit(s).is_empty() };
    let tripped = |s: &Sim, lamp: &str| dark(s) && s.outputs() == 0 && both_out(s) && lit(s) == lamp;
    let estop = |s: &mut Sim, up: bool| { s.sw("ESTOP1", up); s.sw("ESTOP2", up); };
    let supplies = |s: &mut Sim, up: bool| { s.set("24V", if up { 23.3 } else { 0.0 }, 0.1); s.set("FIELD+", if up { 24.0 } else { 0.0 }, 0.1); s.set("BOARD_3V3", if up { 3.3 } else { 0.0 }, 0.1); s.power = up; s.on_at = s.t; s.run(0.5); };
    // milliseconds from output `a` first high to output `b` next low, since the log was cleared
    let high = |s: &Sim, b: u32| { let t0 = s.log.iter().find(|l| l.1 & b == b).map_or(9e9, |l| l.0); s.log.iter().find(|l| l.0 >= t0 && l.1 & b == 0).map_or(9e9, |l| (l.0 - t0) * 1e3) };
    let fall = |s: &Sim, b: u32| s.log.iter().find(|l| l.1 & b == 0).map_or(9e9, |l| l.0 * 1e3);
    row(SHEET_PINS.iter().all(|(p, net)| n.pin(p) == n.names.iter().position(|x| x == net).unwrap()), "pins named are the right ones");

    let mut s = Sim::new(n, c, Fault::default()); pico(&mut s, false); estop(&mut s, false); s.sw("STOP_NC", false);
    s.set("FIELD+", 0.0, 0.1); s.set("BOARD_3V3", 0.0, 0.1); s.run(0.5);
    row(dark(&s) && s.outputs() == 0, "1: P1 alone, OK lamps dark");
    supplies(&mut s, false); estop(&mut s, true); s.sw("STOP_NC", true); s.mode("TEST"); for k in ["L1", "L2", "L3", "L4", "L5", "L6", "VN", "VP", "P4A", "P4B"] { s.sw(k, true); } supplies(&mut s, true);
    row(dark(&s) && s.outputs() == 0 && both_out(&s) && !s.hi("BUS_LIVE"), "2: everything on, tripped, BUS_LIVE dark, dummy relays out, under 1 V on each");
    s.sw("RESET", true); s.run(0.3); let held = lit(&s); s.sw("RESET", false); s.run(0.3);
    row(held.is_empty() && ok(&s) && both_in(&s) && k3(&s) > 23.0, "3: lamps dark while RESET is held; on release OK1, OK2, both dummy relays, and 24 V on P10.6");
    let mut each = true;
    for (t, b) in [("WINDOW", 32), ("HOLD_A", 64), ("FIRE_A", 128), ("HOLD_B", 256), ("FIRE_B", 512), ("PERMIT", 16u32)] { on(&mut s, &[t]); each &= s.outputs() == b | RELAY; s.sw(t, false); s.run(0.3); each &= s.outputs() == RELAY; }
    row(each && ok(&s), "4: each toggle moves only its own command");
    s.set("BOARD_3V3", 3.03, 0.1); s.run(0.3); let a = ok(&s) && lit(&s) == "V3"; s.set("BOARD_3V3", 3.3, 0.1); s.run(0.3); row(a && ok(&s) && lit(&s).is_empty(), "4a: TEST plug shows a 3.3 V fault without tripping");
    on(&mut s, &["WINDOW"]); estop(&mut s, false); s.run(0.3); let a = tripped(&s, "ESTOP") && k3(&s) < 1.0; estop(&mut s, true); s.run(0.3); let b = tripped(&s, "ESTOP");
    s.sw("RESET", true); s.run(0.3); s.sw("RESET", false); s.run(0.3); row(a && b && dark(&s), "5: E-stop trips and holds, P10.6 dead; RESET refused with WINDOW on");
    reset(&mut s); on(&mut s, &["WINDOW"]); pico(&mut s, true); s.run(0.1); row(ok(&s) && s.outputs() & PWM == 0, "6: PWM toggle off, no PWM");
    on(&mut s, &["PWM"]); row(s.outputs() & PWM == PWM, "7: PWM toggle on, all four pass");
    s.log.clear(); s.sw("STOP_NC", false); s.run(0.05); s.sw("STOP_NC", true); s.run(0.3);
    let gap = fall(&s, 32) - fall(&s, PWM); row(dark(&s) && (1.3..3.1).contains(&gap), "8: STOP ends PWM, then WINDOW 1.3 to 3.1 ms later");
    reset(&mut s); on(&mut s, &["PWM"]); let a = s.outputs() & PWM == PWM; estop(&mut s, false); s.run(0.3); row(a && s.outputs() == 0, "9: RESET, PWM on again; E-stop ends it"); estop(&mut s, true);
    reset(&mut s); on(&mut s, &["PWM"]); let a = s.outputs() & PWM == PWM; pico(&mut s, false); s.run(0.1); row(a && s.outputs() & PWM == 0, "10: Pico unplugged, no PWM");

    off(&mut s); supplies(&mut s, false); s.mode("BENCH"); supplies(&mut s, true); pico(&mut s, true);
    // each supply is turned until it trips: still running just inside the band, tripped just outside it
    for (net, back, run, trip, lamp) in [("BOARD_3V3", 3.3, 3.12, 3.06, "V3"), ("BOARD_3V3", 3.3, 3.45, 3.52, "V3"), ("FIELD+", 24.0, 22.7, 20.7, "FLD"), ("FIELD+", 24.0, 25.7, 26.8, "FLD")] {
        let a = arm(&mut s); s.set(net, run, 0.1); s.run(0.3); let b = s.outputs() == 0x7ff; s.set(net, trip, 0.1); s.run(0.3); let c = tripped(&s, lamp); s.set(net, back, 0.1); s.run(0.3);
        row(a && b && c && tripped(&s, lamp), &format!("trip: {net} runs at {run} V, trips by {trip} V, lamp {lamp}"));
    }
    for (what, link, lamp) in [("open L2", "L2", "BF"), ("open L1", "L1", "BIAS"), ("open L4", "L4", "MIR"), ("open L5", "L5", "MIR"), ("PWM off, open L3", "L3", "CT"), ("pull the mode plug", "BENCH", "MODE"), ("STOP", "STOP_NC", ""), ("E-stop", "", "ESTOP")] {
        let a = arm(&mut s); if link == "L3" { s.sw("PWM", false); s.run(0.3); }
        if link.is_empty() { estop(&mut s, false) } else { s.sw(link, false) } s.run(0.3); let b = tripped(&s, lamp);
        if link.is_empty() { estop(&mut s, true) } else { s.sw(link, true) } s.run(0.3);
        row(a && b && tripped(&s, lamp), &format!("trip: {what}, lamp {}", if lamp.is_empty() { "none" } else { lamp }));
    }
    s.sw("L1", false); reset(&mut s); on(&mut s, &["WINDOW", "HOLD_A", "HOLD_B", "FIRE_A", "FIRE_B"]); s.log.clear(); on(&mut s, &["PERMIT"]); let d = high(&s, PERMIT);
    row(tripped(&s, "BIAS") && (60.0..150.0).contains(&d), "time: L1 open first, BIAS 0.06 to 0.15 s after PERMIT"); s.sw("L1", true);
    s.sw("L4", false); reset(&mut s); on(&mut s, &["WINDOW", "HOLD_A"]); s.log.clear(); s.sw("FIRE_A", true); s.run(0.7); let d = high(&s, 128);
    row(tripped(&s, "MIR") && (200.0..470.0).contains(&d), "time: L4 open first, MIR 0.20 to 0.47 s after FIRE_A"); s.sw("L4", true);
    let a = arm(&mut s); s.sw("L3", false); s.run(0.3); let b = s.outputs() == 0x7ff; s.log.clear(); s.sw("PWM", false); s.run(0.3); let gap = fall(&s, 32) - fall(&s, PWM);
    row(a && b && tripped(&s, "CT") && (0.20..0.47).contains(&gap), "time: L3 open while PWM runs is ignored; PWM off, then WINDOW 0.20 to 0.47 ms later, lamp CT");
    reset(&mut s); row(dark(&s), "refusal: RESET with L3 open"); s.sw("L3", true);
    reset(&mut s); on(&mut s, &["WINDOW", "HOLD_A", "HOLD_B", "PWM"]); let a = ok(&s) && s.outputs() & PWM == 0; on(&mut s, &["PERMIT"]); let b = s.outputs() & (PWM | PERMIT) == PERMIT;
    s.sw("PWM", false); s.run(0.3); on(&mut s, &["PWM"]); row(a && b && s.outputs() & PWM == PWM, "refusal: PWM before PERMIT waits for a new PWM edge");
    off(&mut s); supplies(&mut s, false); s.mode("TEST"); supplies(&mut s, true); reset(&mut s); let a = ok(&s); s.sw("L6", false); s.run(0.3); row(a && tripped(&s, "MODE"), "refusal: TEST plug, open L6, lamp MODE");
    // the mains path: K3 seen through its loop, bus sensors live
    off(&mut s); supplies(&mut s, false); s.mode("none"); s.sw("LOOP", true); s.sw("VP", false); s.sw("VP3", true); supplies(&mut s, true); reset(&mut s);
    let a = ok(&s) && s.hi("BUS_LIVE") && !s.hi("PERMIT_D"); on(&mut s, &["WINDOW", "HOLD_A", "HOLD_B", "PERMIT"]); let b = s.outputs() & PERMIT == 0; s.sw("PERMIT", false); s.run(0.3);
    on(&mut s, &["FIRE_A"]); s.sw("FIRE_B", true); let t0 = s.t; while !s.hi("PERMIT_D") && s.t < t0 + 3.0 { s.run(0.01); } let d = s.t - t0;
    row(a && b && ok(&s) && (0.61..1.45).contains(&d), "mains path: early PERMIT refused; amber lamp 0.6 to 1.45 s after FIRE_B");
    on(&mut s, &["PERMIT"]); let a = s.outputs() & PERMIT != 0; s.sw("LOOP", false); s.run(0.3); row(a && tripped(&s, "MODE"), "mains path: PERMIT accepted; plug pulled, lamp MODE");
    out
}

struct Rng(u64);
impl Rng { fn next(&mut self, n: u64) -> u64 { self.0 ^= self.0 << 13; self.0 ^= self.0 >> 7; self.0 ^= self.0 << 17; self.0 % n } }

fn main() {
    let args: Vec<String> = env::args().collect();
    let mut n = load(&args[1]); n.bench = args[2] == "bench"; let n = n;
    let mut bad = 0;
    let mut check = |ok: bool, what: String| { if !ok { bad += 1; } if !ok || !what.starts_with('.') { println!("{} {}", if ok { "PASS" } else { "FAIL" }, what.trim_start_matches('.')); } };
    // every non-Schmitt logic input must be driven by an output or a rail, or be the PWM source
    let mut driven: Vec<N> = vec![];
    for (d, _) in &n.devs { match d { Dev::Gate(_, _, y) | Dev::Cmp(_, _, y) | Dev::Por(y) => driven.push(*y), Dev::Ff { q, qn, .. } => driven.extend(q.iter().chain(qn.iter())) } }
    let mut sorted = driven.clone(); sorted.sort(); sorted.dedup();
    check(sorted.len() == driven.len(), "no two outputs share a net".into());
    let mut slow = vec![];
    for (d, r) in &n.devs { let ins: Vec<N> = match d { Dev::Gate(g, i, _) if *g != G::Inv => i.clone(), Dev::Ff { d, clk, clr, pre, .. } => vec![*d, *clk, *clr, *pre], _ => vec![] };
        for i in ins { let nm = &n.names[i]; if !driven.contains(&i) && !["GND", "3V3"].contains(&nm.as_str()) && !nm.starts_with("RAW_") { slow.push(format!("{r}:{nm}")); } } }
    check(slow.is_empty(), format!("every plain logic input is driven by logic or a rail {slow:?}"));

    let corners = [("nominal", NOM), ("early", Corner { vtp: 0.9, vtm: 0.6, rc: 0.8 }), ("late", Corner { vtp: 2.0, vtm: 1.5, rc: 1.25 })];
    let part = args[2].as_str();
    for (cn, c) in corners {
        if part != cn { continue; }
        // power-up with every switch already on, then reset attempts with switches on
        let mut s = Sim::new(&n, c, Fault::default());
        for t in TOG { s.sw(t, true); }
        s.mode("BENCH"); s.run(0.5); s.reset();
        check(s.log.iter().all(|l| l.1 == 0), format!("{cn}: powers up tripped; reset refused with switches on"));
        for t in TOG { s.sw(t, false); } s.run(0.1); s.reset();
        check(s.outputs() == RELAY, format!("{cn}: reset accepted with switches off; no command appears by itself"));
        for m in ["TEST", "BENCH", "K3PLUG"] {
            let mut s = Sim::new(&n, c, Fault::default());
            let ok = s.start(m);
            check(ok && s.races == 0 && s.unsettled == 0, format!("{cn}: {m} start reaches full run, {} clock/clear races", s.races));
            if m == "K3PLUG" {
                // earliest PERMIT
                let mut e = Sim::new(&n, c, Fault::default());
                e.mode(m); e.run(0.3); e.reset(); e.toggles(&["WINDOW", "HOLD_A", "HOLD_B"], true); e.toggles(&["FIRE_A", "FIRE_B"], true);
                while !e.k3 { e.run(0.001); }
                let mut z = e.clone(); z.run(0.45); z.toggles(&["PERMIT"], true); let early = z.outputs(); z.run(2.0);
                check((early | z.outputs()) & PERMIT == 0, format!("{cn}: PERMIT pressed 0.45 s after K3 is refused"));
                let t0 = e.t; while !e.hi("MAINS_OK") && e.t < t0 + 5.0 { e.run(0.002); }
                check(e.t - t0 >= 0.5 && e.t - t0 < 1.6, format!("{cn}: PERMIT allowed {:.2} s after K3 (needs 0.50)", e.t - t0));
                let mut e = Sim::new(&n, c, Fault::default());
                e.mode(m); e.run(0.3); e.reset(); e.toggles(&["WINDOW", "HOLD_A", "HOLD_B"], true); e.toggles(&["PERMIT"], true); e.toggles(&["FIRE_A", "FIRE_B"], true); e.run(3.0);
                check(e.outputs() & PERMIT == 0, format!("{cn}: early PERMIT is refused and does not come up later by itself"));
            }
            if m == "TEST" { continue; }
            for d in DEMANDS {
                if d == "K3 drops" && m != "K3PLUG" { continue; }
                let mut x = s.clone(); let t0 = x.t; x.log.clear(); x.log.push((t0, x.outputs()));
                if d == "J11 cable pulled" || d == "J4 cable pulled" { x.settle(); } else { demand(&mut x, d); }
                after(&mut x, d, 0.3);
                let end = x.outputs();
                check(end == 0, format!(".{cn} {m}: {d}: everything off, got {end:#x}"));
                let off = |b: u32| x.log.iter().find(|l| l.0 >= t0 && l.1 & b == 0).map_or(9.0, |l| l.0 - t0);
                if d == "STOP" { check(off(PERMIT) - off(PWM) >= 150e-6 && off(PERMIT) - off(PWM) < 0.02, format!("{cn} {m}: STOP drops PWM, then PERMIT {:.2} ms later (needs 0.15)", (off(PERMIT) - off(PWM)) * 1e3)); }
                if ["BUS_FAULT pulse", "3.3 V low"].contains(&d) { check(off(PWM) < 5e-6, format!(".{cn} {m}: {d}: PWM off in {:.1} us", off(PWM) * 1e6)); }
                // nothing comes back by itself, nor by reset with switches still on
                for z in x.sense.iter_mut() { *z = None; }
                x.board = true; x.mains = m == "K3PLUG"; x.power = true;
                x.set("24V", 23.3, 0.1); x.set("FIELD+", 24.0, 0.1); x.set("BOARD_3V3", 3.3, 0.1);
                x.sw(m, true); x.sw("ESTOP1", true); x.sw("ESTOP2", true);
                x.on_at = if d == "box power lost" { x.t } else { x.on_at };
                x.log.clear(); x.run(0.5); x.reset(); x.run(0.2);
                check(x.log.iter().all(|l| l.1 == 0), format!(".{cn} {m}: {d}: stays off after the cause clears and after a reset with switches on"));
            }
            // tolerance of normal supply values
            let mut x = s.clone(); x.set("BOARD_3V3", 3.17, 0.1); x.run(0.1); x.set("BOARD_3V3", 3.4, 0.1); x.set("FIELD+", 22.8, 0.1); x.run(0.1); x.set("FIELD+", 25.2, 0.1); x.run(0.1);
            check(x.outputs() == 0x7ff, format!("{cn} {m}: no trip at 3.17-3.40 V and 22.8-25.2 V"));
        }
        // TEST: soft trips shown, not acted on; hard ones act; a live bus ends TEST
        let mut s = Sim::new(&n, c, Fault::default()); s.start("TEST");
        let mut x = s.clone(); x.sense[0] = Some(true); x.run(0.05); x.sense[0] = None; x.set("BOARD_3V3", 2.7, 0.1); x.run(0.05); x.set("BOARD_3V3", 3.3, 0.1); x.set("FIELD+", 19.0, 0.1); x.run(0.1);
        check(x.outputs() == 0x7ff, format!("{cn} TEST: board trip tests leave the box commands alone"));
        for (what, k) in [("live bus", 0), ("E-stop", 1), ("bench plug as well", 2)] {
            let mut x = s.clone(); match k { 0 => x.sense[4] = Some(true), 1 => demand(&mut x, "E-stop"), _ => x.sw("BENCH", true) } x.run(0.1);
            check(x.outputs() == 0, format!("{cn} TEST: {what} trips"));
        }
        let mut s = Sim::new(&n, c, Fault::default()); s.mode("BENCH"); s.sense[2] = Some(true); s.run(0.3); s.reset();
        check(s.outputs() == 0, format!("{cn}: reset refused with a contactor reported closed"));
        // the lamp latch: shut when tripped, open while RESET is held even if RESET is refused, open when running
        let shut = !s.hi("LAMP_LE"); s.sw("RESET", true); s.run(0.05); let held = s.hi("LAMP_LE"); s.sw("RESET", false); s.run(0.06);
        let mut r = Sim::new(&n, c, Fault::default()); r.start("BENCH");
        check(shut && held && !s.hi("LAMP_LE") && r.hi("LAMP_LE"), format!("{cn}: cause lamps freeze at a trip and go live while RESET is held"));
    }

    if part == "bench" {
        let nr = &n; let got: Vec<_> = std::thread::scope(|sc| { let h: Vec<_> = corners.iter().map(|(cn, c)| sc.spawn(move || bench(nr, cn, *c))).collect(); h.into_iter().flat_map(|h| h.join().unwrap()).collect() });
        for (ok, what) in got { check(ok, what); }
    }
    if part == "random" {
    // random operation, checked against rules written independently of the gates
    let nr = &n; let cr = &corners;
    let got: Vec<(i32, i32, i32, i32, Vec<String>)> = std::thread::scope(|sc| { let hs: Vec<_> = (0..6u64).map(|w| sc.spawn(move || {
    let (n, corners) = (nr, cr);
    let mut events = 0; let mut resets = 0; let mut trips = 0; let mut permits = 0; let mut wrong: Vec<String> = vec![];
    for seed in (1..=60u64).filter(|s| s % 6 == w) {
        let mut r = Rng(seed * 0x9E3779B97F4A7C15); let c = corners[(seed % 3) as usize].1;
        let mut s = Sim::new(n, c, Fault::default()); s.mode(["TEST", "BENCH", "K3PLUG"][(seed / 3 % 3) as usize]); s.run(0.3);
        let mut good_since: Option<f64> = None; let mut last_reset = -1.0;
        for _ in 0..160 {
            events += 1; let log0 = s.log.len();
            let before = s.outputs(); let quiet = TOG.iter().all(|t| !*s.sw.get(*t).unwrap_or(&false));
            let mut resetting = false;
            match r.next(26) {
                0..=8 => { let t = TOG[r.next(7) as usize]; let v = !*s.sw.get(t).unwrap_or(&false); s.sw(t, v); }
                9..=12 => { for t in TOG { s.sw(t, false); } s.run(0.1); s.sw("RESET", true); s.run(0.05); s.sw("RESET", false); resetting = true; }
                13..=15 => { s.toggles(&["WINDOW", "HOLD_A", "HOLD_B"], true); s.toggles(&["FIRE_A", "FIRE_B"], true); s.run(1.7); s.sw("PERMIT", true); }
                16 => { s.sw("PERMIT", true); s.run(0.3); s.sw("PWM", true); }
                17 => { s.sw("STOP_NC", false); s.run(0.02); s.sw("STOP_NC", true); }
                18 => { s.sw("RESET", true); s.run(0.03); s.sw("RESET", false); resetting = quiet; }
                19 => { let m = ["TEST", "BENCH", "K3PLUG"][r.next(3) as usize]; let v = !*s.sw.get(m).unwrap_or(&false); s.sw(m, v); }
                20 => { let k = r.next(6) as usize; s.sense[k] = Some(r.next(2) == 1); }
                21 | 22 => s.sense = [None; 6],
                23 => { let v = [2.9, 3.3, 3.3, 3.6][r.next(4) as usize]; s.set("BOARD_3V3", v, 0.1); }
                24 => { let v = [20.0, 24.0, 24.0, 27.5][r.next(4) as usize]; s.set("FIELD+", v, 0.1); }
                _ => s.mains = !s.mains,
            }
            if resetting { last_reset = s.t; }
            let mark = s.log.len();
            s.run([1e-4, 5e-3, 0.05, 0.4][r.next(4) as usize]);
            let on = |k: &str| *s.sw.get(k).unwrap_or(&false);
            let ok1 = s.hi("OK");
            if s.outputs() & !RELAY != 0 && !ok1 { wrong.push(format!("seed {seed}: command high while tripped")); }
            if before == 0 && s.outputs() != 0 { resets += 1; let rise = s.log[log0..].iter().find(|l| l.1 != 0).map_or(s.t, |l| l.0); if rise - last_reset > 0.1 { wrong.push(format!("seed {seed}: output {:#x} rose {:.3} s after the last proper reset", s.outputs(), rise - last_reset)); } }
            if before != 0 && s.outputs() == 0 { trips += 1; }
            let test = on("TEST"); let k3 = on("K3PLUG") && s.k3;
            let v3 = s.src[&s.i("BOARD_3V3")].0; let f = s.src[&s.i("FIELD+")].0;
            let hard = (test && (on("BENCH") || k3 || s.sense[4] == Some(true))) || (on("BENCH") && k3);
            let soft = s.sense[0] == Some(true) || !(3.0..3.5).contains(&v3) || !(21.0..27.0).contains(&f);
            if (hard || (soft && !test)) && ok1 { let mut z = s.clone(); z.run(0.02); if z.hi("OK") { wrong.push(format!("seed {seed}: live fault not tripped")); } }
            let o = s.outputs();
            if o & PWM != 0 && !test && o & PERMIT == 0 { wrong.push(format!("seed {seed}: PWM without PERMIT")); }
            if o & PWM != 0 && !test && o & (32 | HOLDS) != (32 | HOLDS) { wrong.push(format!("seed {seed}: PWM without WINDOW and both HOLDs")); }
            let cond = s.hi("A_IN") && s.hi("B_IN") && s.hi("K3");
            if cond { good_since.get_or_insert(s.t); } else { good_since = None; }
            if s.log[mark.min(s.log.len())..].iter().any(|l| l.1 & PERMIT != 0) && before & PERMIT == 0 { permits += 1; if !test && !on("BENCH") && !cond && s.outputs() & PERMIT != 0 { let mut z = s.clone(); z.run(0.02); if z.outputs() & PERMIT != 0 { wrong.push(format!("seed {seed}: PERMIT without K3 and contactors")); } } }
        }
    }
    (events, resets, trips, permits, wrong) })).collect(); hs.into_iter().map(|h| h.join().unwrap()).collect() });
    let (events, resets, trips, permits) = got.iter().fold((0, 0, 0, 0), |a, g| (a.0 + g.0, a.1 + g.1, a.2 + g.2, a.3 + g.3));
    let mut wrong: Vec<String> = got.into_iter().flat_map(|g| g.4).collect();
    wrong.dedup();
    check(wrong.is_empty() && resets > 100 && trips > 100 && permits > 40, format!("random operation: {events} actions, {resets} resets, {trips} trips, {permits} permits, {} rule breaks {:?}", wrong.len(), &wrong[..wrong.len().min(4)]));

    }
    if part == "faults" {
    // one failed part at a time
    let mut faults: Vec<(String, Fault)> = vec![];
    for (k, (d, r)) in n.devs.iter().enumerate() {
        let (ins, outs): (Vec<N>, Vec<N>) = match d { Dev::Gate(_, i, y) => (i.clone(), vec![*y]), Dev::Cmp(_, _, y) | Dev::Por(y) => (vec![], vec![*y]),
            Dev::Ff { d, clk, clr, pre, q, qn } => (vec![*d, *clk, *clr, *pre], q.iter().chain(qn.iter()).copied().collect()) };
        for y in outs { for v in [false, true] { faults.push((format!("{r} output {} stuck {}", n.names[y], v as u8), Fault { out: Some((y, v)), ..Default::default() })); } }
        for (p, i) in ins.iter().enumerate() { for v in [false, true] { faults.push((format!("{r} input {} open, reads {}", n.names[*i], v as u8), Fault { pin: Some((k, p, v)), ..Default::default() })); } }
    }
    for id in n.res.iter().map(|x| &x.3).chain(n.caps.iter().map(|x| &x.2)).chain(n.diodes.iter().map(|x| &x.2)).chain(n.optos.iter().map(|x| &x.4)).chain(n.refs.iter().map(|x| &x.3)) { faults.push((format!("{id} open"), Fault { open: Some(id.clone()), ..Default::default() })); }
    for id in n.res.iter().map(|x| &x.3).chain(n.caps.iter().map(|x| &x.2)).chain(n.diodes.iter().map(|x| &x.2)) { faults.push((format!("{id} short"), Fault { short: Some(id.clone()), ..Default::default() })); }
    let threads = 9; let nn = &n; let ff = &faults;
    let mut rows: Vec<(usize, String, String)> = std::thread::scope(|sc| {
        let hs: Vec<_> = (0..threads).map(|w| sc.spawn(move || {
            let mut out = vec![];
            for (i, (name, f)) in ff.iter().enumerate().filter(|(i, _)| i % threads == w) {
                let mut lost = vec![]; let mut started = false;
                for m in ["BENCH", "K3PLUG"] {
                    let mut s = Sim::new(nn, NOM, f.clone());
                    if !s.start(m) { continue; }
                    started = true;
                    for d in DEMANDS {
                        if d == "K3 drops" && m != "K3PLUG" { continue; }
                        let mut x = s.clone();
                        if d == "J11 cable pulled" || d == "J4 cable pulled" { x.settle(); } else { demand(&mut x, d); }
                        after(&mut x, d, 0.5);
                        if !safe(&x) && !lost.contains(&d) { lost.push(d); }
                    }
                }
                out.push((i, name.clone(), if !started { "WILL NOT START".into() } else if lost.is_empty() { "all stops work".into() } else { lost.join(", ") }));
            }
            out
        })).collect();
        hs.into_iter().flat_map(|h| h.join().unwrap()).collect()
    });
    rows.sort();
    let dead = rows.iter().filter(|r| r.2 == "WILL NOT START").count(); let fine = rows.iter().filter(|r| r.2 == "all stops work").count();
    let estop: Vec<_> = rows.iter().filter(|r| r.2.contains("E-stop")).map(|r| r.1.clone()).collect();
    check(estop.is_empty(), format!("no single modelled fault defeats the E-stop {estop:?}"));
    println!("single faults: {} tried, {dead} prevent a start, {fine} leave every stop working, {} hide the loss of at least one stop", rows.len(), rows.len() - dead - fine);
    if let Some(p) = args.get(3) { fs::write(p, format!("fault\tresult\n{}\n", rows.iter().map(|r| format!("{}\t{}", r.1, r.2)).collect::<Vec<_>>().join("\n"))).unwrap(); }
    }
    println!("{part}: {bad} check(s) failed");
    process::exit((bad > 0) as i32);
}
