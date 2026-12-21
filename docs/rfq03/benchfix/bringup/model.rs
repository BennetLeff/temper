// Bench 1 interlock and protection model, built from the netlist.
//
// It solves the DC network (netlist connections, inventory resistor values) with a small
// behavioural model per part, then:
//   1. runs the bench procedure's steps on the good circuit and writes expected.tsv;
//   2. injects one fault at a time (adjacent-pad bridges, stuck outputs, open pins,
//      open/short passives) and asks: does it hide a trip, and does any bench step see it?
//
// Usage: model <default.net> <Full-inventory.csv> <Candidate-BOM.csv> <section.kicad_pcb>
//              <outdir> <thisdir> <Assembly-notes.md>
// doc.rs then renders PROCEDURE.md, estimates.md and the README list from the same data.
// taps.tsv locates every pad the procedure touches (positions from the PCB) and fails if a
// pad is on the wrong net or the PCB and netlist disagree.
// necessity.tsv shows what coverage each group of bench steps alone provides.
//
// Scope of the model: steady DC states and flip-flop edges. It has no timing, no noise,
// no tolerances beyond the observation windows, and no partial (resistive) shorts.

use std::collections::{BTreeMap, BTreeSet, HashMap};
use std::env;
use std::fs;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::Mutex;
use std::thread;

mod doc;

// ------------------------------------------------------------------ netlist

#[derive(Debug)]
enum Sx {
    A(String),
    L(Vec<Sx>),
}

fn sexp(text: &str) -> Sx {
    let mut stack: Vec<Vec<Sx>> = vec![Vec::new()];
    let b = text.as_bytes();
    let mut i = 0;
    while i < b.len() {
        match b[i] {
            b'(' => {
                stack.push(Vec::new());
                i += 1;
            }
            b')' => {
                let done = stack.pop().expect("unbalanced");
                stack.last_mut().expect("unbalanced").push(Sx::L(done));
                i += 1;
            }
            b'"' => {
                let mut j = i + 1;
                while b[j] != b'"' {
                    if b[j] == b'\\' {
                        j += 1;
                    }
                    j += 1;
                }
                stack.last_mut().unwrap().push(Sx::A(text[i + 1..j].to_string()));
                i = j + 1;
            }
            c if c.is_ascii_whitespace() => i += 1,
            _ => {
                let mut j = i;
                while j < b.len() && !b[j].is_ascii_whitespace() && b[j] != b'(' && b[j] != b')' {
                    j += 1;
                }
                stack.last_mut().unwrap().push(Sx::A(text[i..j].to_string()));
                i = j;
            }
        }
    }
    Sx::L(stack.pop().unwrap())
}

fn list(s: &Sx) -> &[Sx] {
    match s {
        Sx::L(v) => v,
        Sx::A(_) => &[],
    }
}
fn head(s: &Sx) -> &str {
    match list(s).first() {
        Some(Sx::A(a)) => a,
        _ => "",
    }
}
fn child<'a>(s: &'a Sx, k: &str) -> Option<&'a Sx> {
    list(s).iter().find(|c| head(c) == k)
}
fn atom(s: Option<&Sx>) -> String {
    match s.map(list).and_then(|v| v.get(1)) {
        Some(Sx::A(a)) => a.clone(),
        _ => String::new(),
    }
}

struct Netlist {
    parts: BTreeMap<String, String>,
    nets: Vec<String>,
    pins: BTreeMap<(String, String), usize>,
}

fn netlist(path: &str) -> Netlist {
    let root = sexp(&fs::read_to_string(path).expect("netlist"));
    let export = &list(&root)[0];
    let mut parts = BTreeMap::new();
    for c in list(child(export, "components").expect("components")).iter().skip(1) {
        parts.insert(atom(child(c, "ref")), atom_at(child(c, "libsource"), "part"));
    }
    let mut nets = Vec::new();
    let mut pins = BTreeMap::new();
    for n in list(child(export, "nets").expect("nets")).iter().skip(1) {
        let id = nets.len();
        nets.push(atom(child(n, "name")));
        for node in list(n).iter().filter(|c| head(c) == "node") {
            pins.insert((atom(child(node, "ref")), atom(child(node, "pin"))), id);
        }
    }
    Netlist { parts, nets, pins }
}
fn atom_at(s: Option<&Sx>, k: &str) -> String {
    atom(s.and_then(|s| child(s, k)))
}

fn csv_fields(line: &str) -> Vec<String> {
    let mut out = vec![String::new()];
    let mut quoted = false;
    for c in line.chars() {
        match c {
            '"' => quoted = !quoted,
            ',' if !quoted => out.push(String::new()),
            _ => out.last_mut().unwrap().push(c),
        }
    }
    out
}

fn ohms(v: &str) -> Option<f64> {
    let v = v.trim();
    let (num, mul) = if let Some(n) = v.strip_suffix("kohm") {
        (n, 1e3)
    } else if let Some(n) = v.strip_suffix("Mohm") {
        (n, 1e6)
    } else if let Some(n) = v.strip_suffix("mohm") {
        (n, 1e-3)
    } else if let Some(n) = v.strip_suffix("ohm") {
        (n, 1.0)
    } else {
        return None;
    };
    num.parse::<f64>().ok().map(|x| x * mul)
}

// Returns (resistor values, manufacturer part numbers) by designator. The netlist's own
// libsource part names are reused labels (U5 reads "AO3400A"), so they are never used.
fn inventory(path: &str) -> (HashMap<String, f64>, HashMap<String, String>) {
    let mut vals = HashMap::new();
    let mut mpns = HashMap::new();
    let text = fs::read_to_string(path).expect("inventory");
    for line in text.lines().skip(1) {
        let f = csv_fields(line);
        if f.len() < 5 {
            continue;
        }
        for d in f[4].split(',') {
            mpns.insert(d.trim().to_string(), f[2].clone());
            if let Some(r) = ohms(&f[3]) {
                vals.insert(d.trim().to_string(), r);
            }
        }
    }
    (vals, mpns)
}

// ------------------------------------------------------------------ part models

#[derive(Clone, Copy, PartialEq, Debug)]
enum Kind {
    Buf,
    And2,
    Or2,
    Nand2,
    And3,
    Nand3,
    Nor3,
    Or3,
    Dff,
    Sup,
    Cmp,
    Tps3700,
    Lm339,
    Tl431,
    Lm4040,
    Iso,
    Opto,
    Fet(u8),
    Npn,
    Diode,
    Res,
    Cap,
    Drv,
    Amc3311,
    Other,
}

fn kind(mpn: &str, r: &str) -> Kind {
    use Kind::*;
    let has = |s: &str| mpn.contains(s);
    if has("1G17") {
        Buf
    } else if has("1G08") {
        And2
    } else if has("1G332") {
        Or3
    } else if has("1G32") {
        Or2
    } else if has("1G132") {
        Nand2
    } else if has("1G11") {
        And3
    } else if has("1G10") {
        Nand3
    } else if has("1G27") {
        Nor3
    } else if has("1G74") {
        Dff
    } else if has("TLV809") {
        Sup
    } else if has("TLV3201") {
        Cmp
    } else if has("TPS3700") {
        Tps3700
    } else if has("LM339") {
        Lm339
    } else if has("TL431A") {
        Tl431
    } else if has("LM4040") {
        Lm4040
    } else if has("ISO7710") {
        Iso
    } else if has("VO617") || has("VOL628") {
        Opto
    } else if has("AO3400") {
        Fet(0)
    } else if has("DMN10H220") {
        Fet(1)
    } else if has("MMBT3904") {
        Npn
    } else if has("BAS116") || has("1N4148") {
        Diode
    } else if has("UCC21550") {
        Drv
    } else if has("AMC3311") {
        Amc3311
    } else if r.starts_with('R') && !r.starts_with("RV") {
        Res
    } else if r.starts_with('C') {
        Cap
    } else {
        Other
    }
}

// (output pins, input pins) for the stuck and open faults
fn io(k: Kind) -> (&'static [&'static str], &'static [&'static str]) {
    use Kind::*;
    match k {
        Buf => (&["4"], &["2"]),
        And2 | Or2 | Nand2 => (&["4"], &["1", "2"]),
        And3 | Nand3 | Nor3 | Or3 => (&["4"], &["1", "3", "6"]),
        Dff => (&["5"], &["1", "2", "6", "7"]),
        Sup => (&["2"], &["3"]),
        Cmp => (&["1"], &["3", "4"]),
        Tps3700 => (&["1"], &["3"]),
        Lm339 => (&["1", "2", "13", "14"], &["4", "5", "6", "7", "8", "9", "10", "11"]),
        Iso => (&["13"], &["4"]),
        Opto => (&["4"], &["1", "2"]),
        Fet(_) => (&["3"], &["1"]),
        Npn => (&["3"], &["1"]),
        Drv => (&["10", "15"], &["1", "2", "5"]),
        _ => (&[], &[]),
    }
}

// Physically adjacent pads. SOT-23-5 pins 4 and 5 are 1.9 mm apart but are included
// (a solder blob can reach). SOT-23-3 parts have no adjacent pad pair and are left out.
fn adjacent(k: Kind) -> Vec<(u8, u8)> {
    use Kind::*;
    let run = |a: u8, b: u8| (a..b).map(|i| (i, i + 1)).collect::<Vec<_>>();
    match k {
        Buf | And2 | Or2 | Nand2 | Cmp => vec![(1, 2), (2, 3), (4, 5)],
        And3 | Nand3 | Nor3 | Or3 | Tps3700 => vec![(1, 2), (2, 3), (4, 5), (5, 6)],
        Dff => [run(1, 4), run(5, 8)].concat(),
        Lm339 => [run(1, 7), run(8, 14)].concat(),
        Iso => [run(1, 8), run(9, 16)].concat(),
        Opto => vec![(1, 2), (3, 4)],
        // UCC21550 DWK: pins 12 and 13 are absent
        Drv => [run(1, 8), run(9, 11), run(14, 16)].concat(),
        _ => vec![],
    }
}

// ------------------------------------------------------------------ faults

#[derive(Clone, Debug, PartialEq)]
enum Fault {
    None,
    Bridge(String, String, String),
    Stuck(String, String, u8),
    Open(String, String),
    ROpen(String),
    Short(String),
}

impl Fault {
    fn name(&self) -> String {
        match self {
            Fault::None => "none".into(),
            Fault::Bridge(r, a, b) => format!("{r} bridge {a}-{b}"),
            Fault::Stuck(r, p, v) => format!("{r}.{p} stuck {}", if *v == 1 { "high" } else { "low" }),
            Fault::Open(r, p) => format!("{r}.{p} open"),
            Fault::ROpen(r) => format!("{r} open"),
            Fault::Short(r) => format!("{r} short"),
        }
    }
}

// ------------------------------------------------------------------ stimuli

#[derive(Clone, Default)]
struct Stim {
    rails: BTreeMap<&'static str, f64>,
    drive: BTreeMap<&'static str, (f64, f64)>, // net -> (volts, ohms)
    inject: Vec<(&'static str, &'static str, f64)>, // extra resistor between two nets
    ct_amps: f64,                                   // T1 primary current
}

// Supply rails in the fully powered, bus-dead state. Ground of each domain is stated in
// the value: hot domain is referenced to leg_ret = 0.
fn powered() -> Stim {
    let mut s = Stim::default();
    for (n, v) in [
        ("selv_gnd", 0.0),
        ("pe", 0.0),
        ("v3v3", 3.3),
        ("leg_ret", 0.0),
        ("ocp_kelvin_p", 0.0),
        ("hv_ret", 0.0),
        ("sw_a", 0.0),
        ("sw_b", 0.0),
        ("hot5", 5.0),
        ("n_ls", -2.0),
        ("v15_ls", 14.9),
        ("monitor_ls-v5", 3.0),
        ("n_ha", -2.0),
        ("p_ha", 14.9),
        ("bias_ha.monitor-v5", 3.0),
        ("n_hb", -2.0),
        ("p_hb", 14.9),
        ("bias_hb.monitor-v5", 3.0),
        ("obs_3v3", 3.3),
        ("field_24", 24.0),
        ("field_ret", 0.0),
    ] {
        s.rails.insert(n, v);
    }
    for n in ["pwm_ha", "pwm_la", "pwm_hb", "pwm_lb", "permit"] {
        s.drive.insert(n, (0.0, 50.0));
    }
    for n in ["j11_window", "j11_hold_a", "j11_fire_a", "j11_hold_b", "j11_fire_b"] {
        s.drive.insert(n, (0.0, 100.0));
    }
    s.drive.insert("ocp_kelvin_n", (0.0, 0.001));
    s.drive.insert("bus_p", (0.0, 10.0));
    s
}

// 3.3 V and FIELD_24 only: PS1 and PS2 are not powered.
fn logic_only() -> Stim {
    let mut s = powered();
    for n in [
        "hot5", "n_ls", "v15_ls", "monitor_ls-v5", "n_ha", "p_ha", "bias_ha.monitor-v5", "n_hb", "p_hb",
        "bias_hb.monitor-v5", "obs_3v3",
    ] {
        s.rails.insert(n, 0.0);
    }
    s
}

// ------------------------------------------------------------------ circuit

struct Ckt<'a> {
    nl: &'a Netlist,
    ohm: &'a HashMap<String, f64>,
    pins: BTreeMap<(String, String), usize>,
    node_of_net: Vec<usize>,
    nodes: usize,
    res: Vec<(usize, usize, f64)>,
    devs: Vec<(String, Kind, BTreeMap<u8, usize>)>,
    stuck: Vec<(usize, u8)>,
    net_id: HashMap<String, usize>,
    xval: u8,
    // state
    v: Vec<f64>,
    q: HashMap<String, u8>,
    clk: HashMap<String, u8>,
    mature: bool,
    rail_short: bool,
}

const GOUT: f64 = 1.0 / 30.0;

impl<'a> Ckt<'a> {
    fn new(nl: &'a Netlist, ohm: &'a HashMap<String, f64>, fault: &Fault, xval: u8) -> Self {
        let mut pins = nl.pins.clone();
        let mut nodes = nl.nets.len();
        let mut parent: Vec<usize> = (0..nodes).collect();
        let key = |r: &str, p: &str| (r.to_string(), p.to_string());
        match fault {
            Fault::Open(r, p) => {
                if let Some(n) = pins.get_mut(&key(r, p)) {
                    *n = nodes;
                    parent.push(nodes);
                    nodes += 1;
                }
            }
            Fault::ROpen(r) => {
                pins.insert(key(r, "1"), nodes);
                parent.push(nodes);
                nodes += 1;
            }
            _ => {}
        }
        fn find(p: &mut Vec<usize>, i: usize) -> usize {
            let mut i = i;
            while p[i] != i {
                p[i] = p[p[i]];
                i = p[i];
            }
            i
        }
        let join: Vec<(usize, usize)> = match fault {
            Fault::Bridge(r, a, b) => match (pins.get(&key(r, a)), pins.get(&key(r, b))) {
                (Some(&x), Some(&y)) => vec![(x, y)],
                _ => vec![],
            },
            Fault::Short(r) => vec![(pins[&key(r, "1")], pins[&key(r, "2")])],
            _ => vec![],
        };
        for (x, y) in join {
            let (a, b) = (find(&mut parent, x), find(&mut parent, y));
            parent[a] = b;
        }
        let root: Vec<usize> = (0..nodes).map(|i| find(&mut parent, i)).collect();
        for v in pins.values_mut() {
            *v = root[*v];
        }
        let mut devs = Vec::new();
        let mut res = Vec::new();
        for (r, mpn) in &nl.parts {
            let k = kind(mpn, r);
            let mut p = BTreeMap::new();
            for ((pr, pp), &n) in pins.range((r.clone(), String::new())..) {
                if pr != r {
                    break;
                }
                if let Ok(num) = pp.parse::<u8>() {
                    p.insert(num, n);
                }
            }
            match k {
                // R5 is the four-terminal shunt and is modelled as a driven Kelvin node.
                Kind::Res if r == "R5" => {}
                Kind::Res => {
                    let val = *ohm.get(r).unwrap_or_else(|| panic!("no value for {r}"));
                    res.push((p[&1], p[&2], 1.0 / val.max(0.01)));
                }
                Kind::Other | Kind::Cap => {}
                _ => devs.push((r.clone(), k, p)),
            }
        }
        let mut stuck = Vec::new();
        if let Fault::Stuck(r, p, v) = fault {
            stuck.push((pins[&key(r, p)], *v));
        }
        let net_id = nl.nets.iter().enumerate().map(|(i, n)| (n.clone(), i)).collect();
        Ckt {
            nl,
            ohm,
            pins,
            node_of_net: root,
            nodes,
            res,
            devs,
            stuck,
            net_id,
            xval,
            v: vec![f64::NAN; nodes],
            q: HashMap::new(),
            clk: HashMap::new(),
            mature: false,
            rail_short: false,
        }
    }

    // Back to the freshly built state, so one faulted circuit serves every run.
    fn reset(&mut self, xval: u8) -> &mut Self {
        self.xval = xval;
        self.v = vec![f64::NAN; self.nodes];
        self.q.clear();
        self.clk.clear();
        self.mature = false;
        self.rail_short = false;
        self
    }

    fn net(&self, name: &str) -> usize {
        // Nets are addressed by netlist name; a bridge or short maps the name to its group.
        let id = *self.net_id.get(name).unwrap_or_else(|| panic!("no net {name}"));
        debug_assert!(id < self.nl.nets.len());
        self.node_of_net[id]
    }
    fn pin(&self, r: &str, p: u8) -> usize {
        self.pins[&(r.to_string(), p.to_string())]
    }

    fn volts(&self, n: usize) -> f64 {
        self.v[n]
    }

    // 0, 1 or the ambiguity value
    fn logic(&self, n: usize, vdd: f64, gnd: f64) -> u8 {
        let v = self.v[n] - gnd;
        if v.is_nan() {
            self.xval
        } else if v > 0.6 * vdd {
            1
        } else if v < 0.32 * vdd {
            0
        } else {
            self.xval
        }
    }

    fn solve(
        &mut self,
        fixed: &[Option<f64>],
        g: &[(usize, usize, f64)],
        drv: &[(usize, f64, f64)],
        cur: &[(usize, f64)],
    ) {
        let n = self.nodes;
        // edge list per node, in one allocation: at[u] .. at[u + 1] in `of`
        let mut at = vec![0usize; n + 1];
        for &(a, b, _) in g {
            if a != b {
                at[a + 1] += 1;
                at[b + 1] += 1;
            }
        }
        for u in 0..n {
            at[u + 1] += at[u];
        }
        let mut of = vec![0usize; at[n]];
        let mut fill = at.clone();
        for (i, &(a, b, _)) in g.iter().enumerate() {
            if a != b {
                of[fill[a]] = i;
                fill[a] += 1;
                of[fill[b]] = i;
                fill[b] += 1;
            }
        }
        let mut own_g = vec![0.0; n];
        let mut own_i = vec![0.0; n];
        for &(node, volts, gg) in drv {
            own_g[node] += gg;
            own_i[node] += gg * volts;
        }
        for &(node, amps) in cur {
            own_i[node] += amps;
        }
        let mut next = vec![f64::NAN; n];
        for i in 0..n {
            if let Some(v) = fixed[i] {
                next[i] = v;
            }
        }
        let mut seen = vec![false; n];
        let mut idx = vec![usize::MAX; n];
        for s in 0..n {
            if seen[s] || fixed[s].is_some() {
                continue;
            }
            let mut comp = vec![s];
            seen[s] = true;
            let mut anchored = false;
            let mut k = 0;
            while k < comp.len() {
                let u = comp[k];
                k += 1;
                if own_g[u] > 0.0 {
                    anchored = true;
                }
                for &e in &of[at[u]..at[u + 1]] {
                    let (a, b, _) = g[e];
                    let w = if a == u { b } else { a };
                    if fixed[w].is_some() {
                        anchored = true;
                    } else if !seen[w] {
                        seen[w] = true;
                        comp.push(w);
                    }
                }
            }
            if !anchored {
                continue;
            }
            let m = comp.len();
            for (i, &u) in comp.iter().enumerate() {
                idx[u] = i;
            }
            let mut a = vec![0.0; m * (m + 1)];
            for (i, &u) in comp.iter().enumerate() {
                let row = i * (m + 1);
                a[row + i] += own_g[u];
                a[row + m] += own_i[u];
                for &e in &of[at[u]..at[u + 1]] {
                    let (x, y, gg) = g[e];
                    let w = if x == u { y } else { x };
                    a[row + i] += gg;
                    match fixed[w] {
                        Some(vw) => a[row + m] += gg * vw,
                        None => a[row + idx[w]] -= gg,
                    }
                }
            }
            for c in 0..m {
                let piv = a[c * (m + 1) + c];
                if piv.abs() < 1e-15 {
                    continue;
                }
                // circuit matrices are sparse: only the pivot row's non-zeros change anything
                let nz: Vec<usize> = (c..=m).filter(|&j| a[c * (m + 1) + j] != 0.0).collect();
                for r in c + 1..m {
                    let f = a[r * (m + 1) + c] / piv;
                    if f != 0.0 {
                        for &j in &nz {
                            a[r * (m + 1) + j] -= f * a[c * (m + 1) + j];
                        }
                    }
                }
            }
            for r in (0..m).rev() {
                let mut acc = a[r * (m + 1) + m];
                for j in r + 1..m {
                    acc -= a[r * (m + 1) + j] * next[comp[j]];
                }
                next[comp[r]] = acc / a[r * (m + 1) + r];
            }
        }
        self.v = next;
    }

    fn settle(&mut self, s: &Stim) {
        let n = self.nodes;
        let mut fixed: Vec<Option<f64>> = vec![None; n];
        self.rail_short = false;
        for (&name, &volts) in &s.rails {
            let u = self.net(name);
            if let Some(old) = fixed[u] {
                if (old - volts).abs() > 0.5 {
                    self.rail_short = true;
                    fixed[u] = Some(old.min(volts));
                    continue;
                }
            }
            fixed[u] = Some(volts);
        }
        for &(u, val) in &self.stuck {
            let hi = self.stuck_high_volts(u, s);
            fixed[u] = Some(if val == 1 { hi.1 } else { hi.0 });
        }
        for _round in 0..40 {
            let mut g: Vec<(usize, usize, f64)> = self.res.clone();
            let mut drv: Vec<(usize, f64, f64)> = Vec::new();
            let mut cur: Vec<(usize, f64)> = Vec::new();
            for (&name, &(volts, ohms)) in &s.drive {
                // the shunt voltage is produced at R5's sense pad, so a broken pad loses it
                let node = if name == "ocp_kelvin_n" { self.pin("R5", 3) } else { self.net(name) };
                drv.push((node, volts, 1.0 / ohms));
            }
            for &(a, b, ohms) in &s.inject {
                g.push((self.net(a), self.net(b), 1.0 / ohms));
            }
            if s.ct_amps != 0.0 {
                let (p, m) = (self.pin("T1", 3), self.pin("T1", 4));
                cur.push((p, s.ct_amps / 100.0));
                cur.push((m, -s.ct_amps / 100.0));
            }
            let q_before = self.q.clone();
            self.devices(s, &mut g, &mut drv, &mut cur);
            let before = self.v.clone();
            self.solve(&fixed, &g, &drv, &cur);
            let same = before
                .iter()
                .zip(&self.v)
                .all(|(a, b)| (a.is_nan() && b.is_nan()) || (a - b).abs() < 1e-7);
            if same && q_before == self.q {
                break;
            }
        }
    }

    // Stuck outputs use the rail levels of the domain that owns the node.
    fn stuck_high_volts(&self, node: usize, s: &Stim) -> (f64, f64) {
        for (r, k, p) in &self.devs {
            let (outs, _) = io(*k);
            for o in outs {
                let num: u8 = o.parse().unwrap();
                if p.get(&num) == Some(&node) {
                    let hot = matches!(r.as_str(), "U6" | "U7" | "U8" | "U14" | "U15");
                    if hot {
                        return (0.0, *s.rails.get("hot5").unwrap_or(&5.0));
                    }
                    if *k == Kind::Lm339 || *k == Kind::Npn {
                        return (-2.0, 3.0);
                    }
                    if *k == Kind::Drv {
                        return (-2.0, 14.9);
                    }
                    if *k == Kind::Fet(1) {
                        return (0.0, 24.0);
                    }
                    return (0.0, 3.3);
                }
            }
        }
        (0.0, 3.3)
    }

    fn devices(
        &mut self,
        s: &Stim,
        g: &mut Vec<(usize, usize, f64)>,
        drv: &mut Vec<(usize, f64, f64)>,
        cur: &mut Vec<(usize, f64)>,
    ) {
        use Kind::*;
        let devs = std::mem::take(&mut self.devs);
        for (r, k, p) in &devs {
            let get = |i: u8| *p.get(&i).unwrap_or(&usize::MAX);
            let vat = |c: &Ckt, i: u8| c.volts(get(i));
            // push-pull output between the device's own supply pins
            let mut out = |c: &Ckt, pin: u8, vcc: u8, gnd: u8, level: u8, od: bool| {
                let (hi, lo) = (c.volts(get(vcc)), c.volts(get(gnd)));
                if hi.is_nan() || lo.is_nan() || hi - lo < 1.6 {
                    return;
                }
                if level == 1 {
                    if !od {
                        drv.push((get(pin), hi, GOUT));
                    }
                } else {
                    drv.push((get(pin), lo, GOUT));
                }
            };
            let lg = |c: &Ckt, i: u8, vcc: u8, gnd: u8| {
                let (hi, lo) = (c.volts(get(vcc)), c.volts(get(gnd)));
                c.logic(get(i), hi - lo, lo)
            };
            match k {
                Buf => {
                    let a = lg(self, 2, 5, 3);
                    out(self, 4, 5, 3, a, false);
                }
                And2 | Or2 | Nand2 => {
                    let (a, b) = (lg(self, 1, 5, 3), lg(self, 2, 5, 3));
                    let y = match k {
                        And2 => a & b,
                        Or2 => a | b,
                        _ => 1 - (a & b),
                    };
                    out(self, 4, 5, 3, y, false);
                }
                And3 | Nand3 | Nor3 | Or3 => {
                    let (a, b, c) = (lg(self, 1, 5, 2), lg(self, 3, 5, 2), lg(self, 6, 5, 2));
                    let y = match k {
                        And3 => a & b & c,
                        Nand3 => 1 - (a & b & c),
                        Nor3 => 1 - (a | b | c),
                        _ => a | b | c,
                    };
                    out(self, 4, 5, 2, y, false);
                }
                Dff => {
                    let vdd = vat(self, 8) - vat(self, 4);
                    if vdd.is_nan() || vdd < 1.6 {
                        self.q.insert(r.clone(), self.xval);
                        self.clk.insert(r.clone(), 0);
                        continue;
                    }
                    let clk = lg(self, 1, 8, 4);
                    let d = lg(self, 2, 8, 4);
                    let clr = lg(self, 6, 8, 4);
                    let pre = lg(self, 7, 8, 4);
                    let prev = *self.clk.get(r).unwrap_or(&clk);
                    let mut q = *self.q.get(r).unwrap_or(&self.xval);
                    if clr == 0 {
                        q = 0;
                    } else if pre == 0 {
                        q = 1;
                    } else if prev == 0 && clk == 1 {
                        q = d;
                    }
                    self.q.insert(r.clone(), q);
                    self.clk.insert(r.clone(), clk);
                    // /CLR and /PRE both low drives Q and /Q high
                    let q_pin = if clr == 0 && pre == 0 { 1 } else { q };
                    out(self, 5, 8, 4, q_pin, false);
                    let qn = if clr == 0 && pre == 0 { 1 } else { 1 - q };
                    out(self, 3, 8, 4, qn, false);
                }
                Sup => {
                    let vdd = vat(self, 3) - vat(self, 1);
                    let level = u8::from(self.mature && vdd > 2.93);
                    out(self, 2, 3, 1, level, false);
                }
                Cmp => {
                    let (p_, m) = (vat(self, 3), vat(self, 4));
                    let y = if p_.is_nan() || m.is_nan() { self.xval } else { u8::from(p_ > m) };
                    out(self, 1, 5, 2, y, false);
                }
                Tps3700 => {
                    let gnd = vat(self, 2);
                    let (a, b) = (vat(self, 3) - gnd, vat(self, 4) - gnd);
                    let vdd = vat(self, 5) - gnd;
                    if vdd > 1.8 {
                        let a_low = if a.is_nan() { self.xval == 0 } else { a < 0.3945 };
                        if a_low {
                            drv.push((get(1), gnd, GOUT));
                        }
                        if b > 0.4 {
                            drv.push((get(6), gnd, GOUT));
                        }
                    }
                }
                Lm339 => {
                    let gnd = vat(self, 12);
                    let vcc = vat(self, 3) - gnd;
                    if !vcc.is_nan() && vcc > 2.0 {
                        for (o, m, pl) in [(2u8, 4u8, 5u8), (1, 6, 7), (14, 8, 9), (13, 10, 11)] {
                            let (vm, vp) = (vat(self, m), vat(self, pl));
                            let low = if vm.is_nan() || vp.is_nan() { self.xval == 0 } else { vm > vp };
                            if low {
                                drv.push((get(o), gnd, GOUT));
                            }
                        }
                    }
                }
                Tl431 => {
                    let (c_, rf, a) = (get(1), get(2), get(3));
                    let va = self.volts(a);
                    if c_ == rf {
                        // shunt reference (cathode tied to ref): sinks only, so it needs a feed
                        if self.volts(c_) - va > 2.495 {
                            g.push((c_, a, 5.0));
                            cur.push((c_, 2.495 * 5.0));
                            cur.push((a, -2.495 * 5.0));
                        }
                    } else if self.volts(rf) - va > 2.495 {
                        g.push((c_, a, 1.0 / 30.0));
                        cur.push((c_, 2.0 / 30.0));
                        cur.push((a, -2.0 / 30.0));
                    }
                }
                Lm4040 => {
                    if vat(self, 1) - vat(self, 2) > 2.5 {
                        g.push((get(1), get(2), 5.0));
                        cur.push((get(1), 2.5 * 5.0));
                        cur.push((get(2), -2.5 * 5.0));
                    }
                }
                Iso => {
                    let vcc1 = vat(self, 3) - vat(self, 1);
                    // unpowered input side or open IN: default high (ISO7710 function table)
                    let driven = !vcc1.is_nan() && vcc1 > 2.2 && !vat(self, 4).is_nan();
                    let y = if driven { lg(self, 4, 3, 1) } else { 1 };
                    out(self, 13, 14, 9, y, false);
                }
                Opto => {
                    let (a, c_) = (vat(self, 1), vat(self, 2));
                    let (e, col) = (get(3), get(4));
                    if a - c_ > 1.05 {
                        g.push((get(1), get(2), 1.0 / 60.0));
                        cur.push((get(1), 1.1 / 60.0));
                        cur.push((get(2), -1.1 / 60.0));
                        // the transistor follows LED current, not LED voltage
                        if (a - c_ - 1.1) / 60.0 > 0.5e-3 {
                            g.push((col, e, 1.0 / 150.0));
                        }
                    }
                }
                Fet(t) => {
                    let (gate, src, drn) = (get(1), get(2), get(3));
                    let vth = if *t == 0 { 1.5 } else { 2.5 };
                    if self.volts(gate) - self.volts(src) > vth {
                        g.push((drn, src, 10.0));
                    }
                }
                Npn => {
                    let (b, e, col) = (get(1), get(2), get(3));
                    let ve = self.volts(e);
                    if self.volts(b) - ve > 0.55 {
                        g.push((b, e, 1.0 / 100.0));
                        cur.push((b, 0.6 / 100.0));
                        cur.push((e, -0.6 / 100.0));
                        g.push((col, e, 1.0 / 60.0));
                    }
                }
                Diode => {
                    // pin 1 cathode, pin 2 anode
                    let (k_, a) = (get(1), get(2));
                    if self.volts(a) - self.volts(k_) > 0.55 {
                        g.push((a, k_, 1.0 / 40.0));
                        cur.push((a, 0.55 / 40.0));
                        cur.push((k_, -0.55 / 40.0));
                    }
                }
                Drv => {
                    // DIS pin internal pull-up to VCCI (50-185 kohm); IN pins pulled down
                    g.push((get(5), get(3), 1.0 / 90e3));
                    g.push((get(1), get(4), 1.0 / 200e3));
                    g.push((get(2), get(4), 1.0 / 200e3));
                    let vcci = vat(self, 3) - vat(self, 4);
                    if !vcci.is_nan() && vcci > 2.7 {
                        let dis = lg(self, 5, 3, 4);
                        let (ia, ib) = (lg(self, 1, 3, 4), lg(self, 2, 3, 4));
                        // dead-time resistor on DT also forbids both outputs high
                        let oa = if dis == 0 && ia == 1 && ib == 0 { 1 } else { 0 };
                        let ob = if dis == 0 && ib == 1 && ia == 0 { 1 } else { 0 };
                        for (pin, vdd, vss, level) in [(15u8, 16u8, 14u8, oa), (10, 11, 9, ob)] {
                            let (hi, lo) = (vat(self, vdd), vat(self, vss));
                            if hi - lo > 8.5 {
                                drv.push((get(pin), if level == 1 { hi } else { lo }, GOUT));
                            }
                        }
                    }
                }
                Amc3311 => {
                    let vdd = vat(self, 12) - vat(self, 9);
                    if vdd > 3.0 {
                        let d = vat(self, 6) - vat(self, 7);
                        let d = if d.is_nan() { 0.0 } else { d.clamp(-1.2, 1.2) };
                        drv.push((get(11), 1.44 + d / 2.0, 1.0 / 50.0));
                        drv.push((get(10), 1.44 - d / 2.0, 1.0 / 50.0));
                    }
                }
                Res | Cap | Other => {}
            }
        }
        self.devs = devs;
        // Off-board contactor coils and NC mirrors, as harnessed at J12.
        for (k, sink, nc) in [("K1", "sink_a", "nc_a"), ("K2", "sink_b", "nc_b")] {
            let _ = k;
            let (f, sk, nc) = (self.net("field_24"), self.net(sink), self.net(nc));
            g.push((f, sk, 1.0 / 240.0));
            let pulled = self.volts(f) - self.volts(sk) > 16.0;
            if !pulled {
                g.push((f, nc, 1.0));
            }
        }
        let _ = s;
        let _ = self.ohm;
    }

    // A change of stimulus, then enough time for the 200 ms supervisor delay.
    fn step(&mut self, s: &Stim) {
        let rail = s.rails.get("v3v3").copied().unwrap_or(0.0);
        if rail < 2.93 {
            self.mature = false;
        }
        self.settle(s);
        if rail >= 2.96 && !self.mature {
            self.mature = true;
            self.settle(s);
        }
    }

    fn read(&self, o: &Obs) -> f64 {
        let n = self.net(o.net.0);
        let v = self.v[n];
        // A high-impedance meter on a floating node reads near zero.
        let v = if v.is_nan() { 0.0 } else { v };
        let v = match o.rel {
            Some(name) => {
                let r = self.v[self.net(name)];
                v - if r.is_nan() { 0.0 } else { r }
            }
            None => v,
        };
        match o.logic {
            Some(vdd) => {
                if v > 0.6 * vdd {
                    1.0
                } else if v < 0.32 * vdd {
                    0.0
                } else {
                    0.5
                }
            }
            None => v,
        }
    }
}

// ------------------------------------------------------------------ observations and steps

#[derive(Clone, Copy)]
struct Probe(&'static str);

#[derive(Clone, Copy)]
struct Obs {
    name: &'static str,
    net: Probe,
    rel: Option<&'static str>,
    logic: Option<f64>,
    tol: f64,
}

const fn lo(name: &'static str, net: &'static str) -> Obs {
    Obs { name, net: Probe(net), rel: None, logic: Some(3.3), tol: 0.1 }
}
const fn hot(name: &'static str, net: &'static str) -> Obs {
    Obs { name, net: Probe(net), rel: Some("ocp_kelvin_p"), logic: Some(5.0), tol: 0.1 }
}
const fn an(name: &'static str, net: &'static str, rel: &'static str, tol: f64) -> Obs {
    Obs { name, net: Probe(net), rel: Some(rel), logic: None, tol }
}
const fn coil(name: &'static str, net: &'static str) -> Obs {
    Obs { name, net: Probe(net), rel: Some("field_ret"), logic: None, tol: 2.0 }
}

const DISA: Obs = lo("TP49 DIS_A", "a");
const DISB: Obs = lo("TP50 DIS_B", "b");
const COILA: Obs = coil("J12.2 coil A sink V", "sink_a");
const COILB: Obs = coil("J12.7 coil B sink V", "sink_b");
const CTCLEAN: Obs = lo("TP54 CT_CLEAN", "ct_clean");

fn base_obs() -> Vec<Obs> {
    vec![
        DISA,
        DISB,
        lo("TP17 PERMIT_SAFE", "permit_safe"),
        lo("TP18 BIAS_BAD", "bias_bad"),
        lo("TP19 BUS_FAULT", "bus_fault"),
        hot("TP7 BUS_FAULT_HOT", "bus_fault_hot"),
        CTCLEAN,
        lo("J4.1 BIAS_GOOD", "bias_good"),
        COILA,
        COILB,
        lo("J11.8 CT_ACTIVE", "sense_ct"),
        lo("J11.9 OPEN_A_N", "sense_a"),
        lo("J11.10 OPEN_B_N", "sense_b"),
        lo("J11.11 BUS_PRESENT", "sense_bus"),
    ]
}

fn gate_obs() -> Vec<Obs> {
    let mut v = base_obs();
    v.extend([
        lo("TP14 G_HA", "g_ha"),
        lo("TP15 G_LA", "g_la"),
        lo("TP16 G_HB", "g_hb"),
        lo("TP48 G_LB", "g_lb"),
        an("Q2 gate - TP28 SW_A", "leg_a-gate_h", "sw_a", 0.8),
        an("Q3 gate - TP22 LEG_RET", "leg_a-gate_l", "leg_ret", 0.8),
        an("Q5 gate - TP30 SW_B", "leg_b-gate_h", "sw_b", 0.8),
        an("Q6 gate - TP22 LEG_RET", "leg_b-gate_l", "leg_ret", 0.8),
    ]);
    v
}

fn dc_obs() -> Vec<Obs> {
    vec![
        an("TP5 OCP_NODE - TP25", "ocp_node", "ocp_kelvin_p", 0.004),
        an("R32.1 REF25 - TP25", "ref25", "ocp_kelvin_p", 0.006),
        an("R35.1 OCP_THRESH - TP25", "ocp_thresh", "ocp_kelvin_p", 0.004),
        an("R37.1 OVP_THRESH - TP25", "ovp_thresh", "ocp_kelvin_p", 0.006),
        an("R30.1 VSENSE_IN - TP25", "vsense_in", "ocp_kelvin_p", 0.004),
        an("R49.1 HOT5_SENSE - TP25", "hot5_uv_sense", "ocp_kelvin_p", 0.008),
        an("TP20 CT_MON", "ct_mon", "selv_gnd", 0.04),
    ]
}

struct Step {
    id: String,
    what: String,
    stim: Stim,
    obs: Vec<Obs>,
}

struct Bench {
    s: Stim,
    steps: Vec<Step>,
}

impl Bench {
    fn go(&mut self, id: &str, what: &str, obs: Vec<Obs>) {
        self.steps.push(Step { id: id.into(), what: what.into(), stim: self.s.clone(), obs });
    }
    fn set(&mut self, net: &'static str, v: f64) {
        let ohms = self.s.drive.get(net).map(|d| d.1).unwrap_or(50.0);
        self.s.drive.insert(net, (v, ohms));
    }
    fn rail(&mut self, net: &'static str, v: f64) {
        self.s.rails.insert(net, v);
    }
    // Release every command, then arm and pull in both contactors.
    fn arm(&mut self, id: &str) {
        for n in ["permit", "j11_fire_a", "j11_fire_b", "j11_hold_a", "j11_hold_b", "j11_window"] {
            self.set(n, 0.0);
        }
        self.go(&format!("{id}.r0"), "all commands low", base_obs());
        for n in ["j11_window", "j11_hold_a", "j11_hold_b"] {
            self.set(n, 3.3);
        }
        self.go(&format!("{id}.r1"), "WINDOW, HOLD_A, HOLD_B high", base_obs());
        self.set("permit", 3.3);
        self.go(&format!("{id}.r2"), "PERMIT rising", base_obs());
        self.set("j11_fire_a", 3.3);
        self.set("j11_fire_b", 3.3);
        self.go(&format!("{id}.r3"), "FIRE_A, FIRE_B rising: armed, contactors in", base_obs());
    }
    // Arm, apply an injection, read, remove it with every command still held, read again.
    fn trip(&mut self, id: &str, what: &str, obs: Vec<Obs>, apply: impl Fn(&mut Stim), remove: impl Fn(&mut Stim)) {
        self.arm(id);
        apply(&mut self.s);
        self.go(&format!("{id}.a"), what, obs);
        remove(&mut self.s);
        self.go(&format!("{id}.b"), "injection removed, commands still held", base_obs());
    }
}

struct Inj {
    id: &'static str,
    a: &'static str,
    b: &'static str,
    trip: f64,
    hold: f64,
    pad_a: &'static str,
    pad_b: &'static str,
}

const fn inj(
    id: &'static str,
    a: &'static str,
    b: &'static str,
    trip: f64,
    hold: f64,
    pad_a: &'static str,
    pad_b: &'static str,
) -> Inj {
    Inj { id, a, b, trip, hold, pad_a, pad_b }
}

fn injections() -> Vec<Inj> {
    vec![
        inj("S2.OCP", "ocp_node", "ocp_kelvin_p", 100e3, 220e3, "TP5.1", "TP25.1"),
        inj("S2.OVP", "hot5", "vsense_in", 15e3, 22e3, "TP6.1", "R30.1"),
        inj("S2.HOT5", "hot5_uv_sense", "ocp_kelvin_p", 47e3, 470e3, "R49.1", "TP25.1"),
        inj("S2.LS_UV", "monitor_ls-uv", "n_ls", 10e3, 100e3, "R82.1", "TP2.1"),
        inj("S2.LS_OV", "monitor_ls-ref", "monitor_ls-ov", 22e3, 220e3, "R79.1", "R84.1"),
        inj("S2.LS_SUV", "monitor_ls-spanuv", "n_ls", 100e3, 1e6, "R86.1", "TP2.1"),
        inj("S2.LS_SOV", "monitor_ls-ref", "monitor_ls-spanov", 68e3, 680e3, "R79.1", "R88.1"),
        inj("S2.HA_UV", "bias_ha.monitor-uv", "n_ha", 10e3, 100e3, "R100.1", "TP8.1"),
        inj("S2.HA_OV", "bias_ha.monitor-ref", "bias_ha.monitor-ov", 22e3, 220e3, "R97.1", "R102.1"),
        inj("S2.HA_SUV", "bias_ha.monitor-spanuv", "n_ha", 100e3, 1e6, "R104.1", "TP8.1"),
        inj("S2.HA_SOV", "bias_ha.monitor-ref", "bias_ha.monitor-spanov", 68e3, 680e3, "R97.1", "R106.1"),
        inj("S2.HB_UV", "bias_hb.monitor-uv", "n_hb", 10e3, 100e3, "R115.1", "TP10.1"),
        inj("S2.HB_OV", "bias_hb.monitor-ref", "bias_hb.monitor-ov", 22e3, 220e3, "R112.1", "R117.1"),
        inj("S2.HB_SUV", "bias_hb.monitor-spanuv", "n_hb", 100e3, 1e6, "R119.1", "TP10.1"),
        inj("S2.HB_SOV", "bias_hb.monitor-ref", "bias_hb.monitor-spanov", 68e3, 680e3, "R112.1", "R121.1"),
    ]
}

fn sequence() -> Vec<Step> {
    let mut b = Bench { s: logic_only(), steps: Vec::new() };

    // Stage 1: 3.3 V and FIELD_24 only.
    let mut off = logic_only();
    off.rails.insert("v3v3", 0.0);
    off.rails.insert("field_24", 0.0);
    b.s = off;
    b.go("S1.0", "everything off", vec![]);
    b.s = logic_only();
    b.go("S1.1", "3.3 V and FIELD_24 on, all commands low", base_obs());
    for n in ["j11_window", "j11_hold_a", "j11_hold_b"] {
        b.set(n, 3.3);
    }
    b.set("permit", 3.3);
    b.set("j11_fire_a", 3.3);
    b.set("j11_fire_b", 3.3);
    b.go("S1.2", "every command asserted: must stay disabled with hot side off", base_obs());

    // Stage 3: J1 powered, bus links open.
    let mut off = b.s.clone();
    off.rails.insert("v3v3", 0.0);
    b.s = off;
    b.go("S2.off", "3.3 V off before J1", vec![]);
    b.s = powered();
    let mut o = base_obs();
    o.extend(dc_obs());
    b.go("S2.0", "all supplies on, all commands low", o);

    b.set("pwm_ha", 3.3);
    b.set("j11_window", 3.3);
    b.go("S2.1a", "PWM_HA high before PERMIT", base_obs());
    b.set("permit", 3.3);
    b.go("S2.1", "PERMIT rising while PWM high: must not arm", base_obs());
    b.set("permit", 0.0);
    b.set("pwm_ha", 0.0);
    b.set("j11_window", 0.0);
    b.go("S2.2a", "release", base_obs());
    b.set("permit", 3.3);
    b.go("S2.2", "PERMIT rising without WINDOW: must not arm", base_obs());

    b.arm("S2.3");
    for (n, id) in [("pwm_ha", "S2.4ha"), ("pwm_la", "S2.4la"), ("pwm_hb", "S2.4hb"), ("pwm_lb", "S2.4lb")] {
        b.set(n, 3.3);
        b.go(id, "one PWM input high", gate_obs());
        b.set(n, 0.0);
    }
    b.set("j11_window", 0.0);
    b.go("S2.5", "WINDOW low: gates disabled, contactors stay in", base_obs());
    b.set("j11_window", 3.3);
    b.go("S2.5b", "WINDOW high again: must stay disabled without a new PERMIT edge", base_obs());
    b.set("j11_hold_a", 0.0);
    b.go("S2.6a", "HOLD_A low: only contactor A drops", base_obs());
    b.set("j11_hold_a", 3.3);
    b.go("S2.6b", "HOLD_A high again: stays out without a new FIRE edge", base_obs());
    b.set("j11_hold_b", 0.0);
    b.go("S2.6c", "HOLD_B low: contactor B drops", base_obs());

    // Order used with mains on the bus: contactors first, PERMIT only after precharge.
    for n in ["permit", "j11_fire_a", "j11_fire_b"] {
        b.set(n, 0.0);
    }
    b.set("j11_hold_a", 3.3);
    b.set("j11_hold_b", 3.3);
    b.go("S2.7.a", "WINDOW and HOLD high, PERMIT low", base_obs());
    b.set("j11_fire_a", 3.3);
    b.set("j11_fire_b", 3.3);
    b.go("S2.7.b", "FIRE with PERMIT low: contactors in, gates disabled", base_obs());
    b.set("permit", 3.3);
    b.go("S2.7.c", "PERMIT rising afterwards: armed", base_obs());

    for i in injections() {
        let (a, c, hold, trip) = (i.a, i.b, i.hold, i.trip);
        b.arm(&format!("{}n", i.id));
        b.s.inject.push((a, c, hold));
        b.go(&format!("{}n.a", i.id), &format!("{} to {} {}: must NOT trip", i.pad_a, i.pad_b, res(hold)), base_obs());
        b.s.inject.pop();
        b.trip(
            i.id,
            &format!("{} to {} {}: must trip", i.pad_a, i.pad_b, res(trip)),
            base_obs(),
            move |s| s.inject.push((a, c, trip)),
            |s| {
                s.inject.pop();
            },
        );
    }

    // CT overcurrent comparators through J4.14 (R47 1 kohm in series).
    for (id, hold, trip) in [("S2.CTP", 3.0, 4.0), ("S2.CTN", 0.3, -0.8)] {
        b.arm(&format!("{id}n"));
        b.s.drive.insert("ct_mon", (hold, 10.0));
        let mut o = base_obs();
        o.push(an("TP20 CT_MON", "ct_mon", "selv_gnd", 0.04));
        b.go(&format!("{id}n.a"), &format!("J4.14 driven {hold} V: must NOT trip"), o);
        b.s.drive.remove("ct_mon");
        b.trip(
            id,
            &format!("J4.14 driven {trip} V: must trip"),
            base_obs(),
            move |s| {
                s.drive.insert("ct_mon", (trip, 10.0));
            },
            |s| {
                s.drive.remove("ct_mon");
            },
        );
    }

    // FIELD_24 undervoltage.
    b.arm("S2.FLDn");
    b.rail("field_24", 22.8);
    b.go("S2.FLDn.a", "FIELD_24 = 22.8 V: must NOT trip", base_obs());
    b.rail("field_24", 24.0);
    b.trip(
        "S2.FLD",
        "FIELD_24 = 19.0 V: must trip",
        base_obs(),
        |s| {
            s.rails.insert("field_24", 19.0);
        },
        |s| {
            s.rails.insert("field_24", 24.0);
        },
    );

    // 3.3 V dip with every command held.
    b.trip(
        "S2.DIP",
        "3.3 V lowered to 2.70 V: must drop everything",
        base_obs(),
        |s| {
            s.rails.insert("v3v3", 2.7);
        },
        |s| {
            s.rails.insert("v3v3", 3.3);
        },
    );

    // Kelvin sense: 5 A backwards through R5 (J10 -> J2 through the Q3 body diode).
    b.arm("S2.KEL");
    for n in ["permit", "j11_fire_a", "j11_fire_b", "j11_hold_a", "j11_hold_b", "j11_window"] {
        b.set(n, 0.0);
    }
    b.s.drive.insert("ocp_kelvin_n", (0.005, 0.001));
    b.go(
        "S2.KEL.a",
        "5 A from J10 to J2: TP5 must rise 2.5 mV",
        vec![an("TP5 OCP_NODE - TP25", "ocp_node", "ocp_kelvin_p", 0.001)],
    );
    b.s.drive.insert("ocp_kelvin_n", (0.0, 0.001));

    // CT latch: current while disabled.
    for (id, a, c) in [("S2.LATP", "v3v3", "ct_post"), ("S2.LATN", "ct_post", "selv_gnd")] {
        // power-cycle clears any earlier latch
        b.rail("v3v3", 0.0);
        b.go(&format!("{id}.off"), "3.3 V off", vec![]);
        b.rail("v3v3", 3.3);
        b.go(&format!("{id}.on"), "3.3 V on", base_obs());
        b.arm(&format!("{id}n"));
        b.s.inject.push((a, c, 47e3));
        b.set("permit", 0.0);
        b.go(&format!("{id}n.a"), "ct_post 47 k, then PERMIT low: must NOT latch", base_obs());
        b.s.inject.pop();
        b.arm(id);
        b.s.inject.push((a, c, 10e3));
        let mut o = base_obs();
        o.push(lo("J11.8 CT_ACTIVE", "sense_ct"));
        b.go(&format!("{id}.a"), "ct_post 10 k while armed: CT_ACTIVE high, no latch", o);
        b.set("permit", 0.0);
        b.go(&format!("{id}.b"), "PERMIT low with CT_ACTIVE: latches, contactors drop", base_obs());
        b.s.inject.pop();
        b.go(&format!("{id}.c"), "injection removed: latch holds", base_obs());
        b.arm(&format!("{id}x"));
    }
    b.rail("v3v3", 2.7);
    b.go("S2.ERASE.a", "3.3 V dipped to 2.7 V with the latch set", vec![]);
    b.rail("v3v3", 3.3);
    b.go("S2.ERASE.b", "3.3 V back: TP54 has returned high (latch erased)", base_obs());

    // Stage 4: isolated DC on the bus.
    b.set("bus_p", 48.0);
    for n in ["permit", "j11_fire_a", "j11_fire_b", "j11_hold_a", "j11_hold_b", "j11_window"] {
        b.set(n, 0.0);
    }
    b.go(
        "S3.BUS",
        "48 V on J8-J10",
        vec![
            an("R30.1 VSENSE_IN - TP25", "vsense_in", "ocp_kelvin_p", 0.006),
            lo("J11.11 BUS_PRESENT", "sense_bus"),
            lo("TP18 BIAS_BAD", "bias_bad"),
        ],
    );
    for (id, amps) in [("S3.CTG+", 10.0), ("S3.CTG-", -10.0)] {
        b.s.ct_amps = amps;
        b.go(
            id,
            "10 A peak tank current: CT gain at TP20",
            vec![an("TP20 CT_MON", "ct_mon", "selv_gnd", 0.03), lo("J11.8 CT_ACTIVE", "sense_ct")],
        );
        b.s.ct_amps = 0.0;
    }
    // The normal STOP, in order, with tank current flowing at the start.
    // (the DC gain steps above drive current with the gates disabled, which latches)
    b.rail("v3v3", 0.0);
    b.go("S3.STOP.off", "3.3 V off", vec![]);
    b.rail("v3v3", 3.3);
    b.go("S3.STOP.on", "3.3 V on", base_obs());
    b.arm("S3.STOP");
    b.set("pwm_ha", 3.3);
    b.set("pwm_lb", 3.3);
    b.s.ct_amps = 10.0;
    b.go("S3.STOP.run", "PWM running, 10 A peak", base_obs());
    b.set("pwm_ha", 0.0);
    b.set("pwm_lb", 0.0);
    b.s.ct_amps = 0.0;
    b.go("S3.STOP.a", "STOP 1: PWM off", base_obs());
    b.set("permit", 0.0);
    b.go("S3.STOP.b", "STOP 3: PERMIT low", base_obs());
    b.set("j11_window", 0.0);
    b.go("S3.STOP.c", "STOP 4: WINDOW low", base_obs());
    for n in ["j11_hold_a", "j11_hold_b", "j11_fire_a", "j11_fire_b"] {
        b.set(n, 0.0);
    }
    b.go("S3.STOP.d", "STOP 5: HOLD and FIRE low", base_obs());
    for (id, amps) in [("S3.LATP", 10.0), ("S3.LATN", -10.0)] {
        b.rail("v3v3", 0.0);
        b.go(&format!("{id}.off"), "3.3 V off", vec![]);
        b.rail("v3v3", 3.3);
        b.go(&format!("{id}.on"), "3.3 V on", base_obs());
        b.arm(id);
        b.s.ct_amps = amps;
        b.set("permit", 0.0);
        b.go(&format!("{id}.a"), "PERMIT dropped with tank current flowing: latch from real CT path", base_obs());
        b.s.ct_amps = 0.0;
        b.go(&format!("{id}.b"), "current gone: latch holds", base_obs());
    }
    b.steps
}

fn res(r: f64) -> String {
    if r >= 1e6 {
        format!("{} Mohm", r / 1e6)
    } else {
        format!("{} kohm", r / 1e3)
    }
}

// ------------------------------------------------------------------ sensor-level scenarios

// Each returns the protective actions that did NOT happen, as a bit set (0 = protected).
const LOST_DIS: u8 = 1; // a driver DIS line stayed low
const LOST_K: u8 = 2; // a contactor coil stayed energised
const LOST_HOLD: u8 = 4; // it restarted, or the latch let it re-arm

fn lost_name(m: u8) -> String {
    let mut v = Vec::new();
    for (bit, n) in [(LOST_DIS, "DIS"), (LOST_K, "K"), (LOST_HOLD, "holdoff")] {
        if m & bit != 0 {
            v.push(n);
        }
    }
    v.join("+")
}

type Scenario = (&'static str, fn(&mut Ckt) -> u8);

fn scenarios() -> Vec<Scenario> {
    macro_rules! sc {
        ($name:expr, $f:expr) => {
            ($name, $f as fn(&mut Ckt) -> u8)
        };
    }
    vec![
        sc!("OCP 120 A in R5", |c| dc_trip(c, |s| {
            s.drive.insert("ocp_kelvin_n", (-0.120, 0.001));
        })),
        sc!("OVP 300 V bus", |c| dc_trip(c, |s| {
            s.drive.insert("bus_p", (300.0, 10.0));
        })),
        sc!("HOT5 4.3 V", |c| dc_trip(c, |s| {
            s.rails.insert("hot5", 4.3);
        })),
        sc!("CT +90 A", |c| dc_trip(c, |s| s.ct_amps = 90.0)),
        sc!("CT -90 A", |c| dc_trip(c, |s| s.ct_amps = -90.0)),
        sc!("CT latch +10 A", |c| latch_trip(c, 10.0)),
        sc!("CT latch -10 A", |c| latch_trip(c, -10.0)),
        sc!("LS split under", |c| bias_trip(c, "n_ls", "v15_ls", 1.6, 16.9)),
        sc!("LS split over", |c| bias_trip(c, "n_ls", "v15_ls", 2.5, 16.9)),
        sc!("LS span under", |c| bias_trip(c, "n_ls", "v15_ls", 2.0, 15.6)),
        sc!("LS span over", |c| bias_trip(c, "n_ls", "v15_ls", 2.0, 18.4)),
        sc!("HA split under", |c| bias_trip(c, "n_ha", "p_ha", 1.6, 16.9)),
        sc!("HA split over", |c| bias_trip(c, "n_ha", "p_ha", 2.5, 16.9)),
        sc!("HA span under", |c| bias_trip(c, "n_ha", "p_ha", 2.0, 15.6)),
        sc!("HA span over", |c| bias_trip(c, "n_ha", "p_ha", 2.0, 18.4)),
        sc!("HB split under", |c| bias_trip(c, "n_hb", "p_hb", 1.6, 16.9)),
        sc!("HB split over", |c| bias_trip(c, "n_hb", "p_hb", 2.5, 16.9)),
        sc!("HB span under", |c| bias_trip(c, "n_hb", "p_hb", 2.0, 15.6)),
        sc!("HB span over", |c| bias_trip(c, "n_hb", "p_hb", 2.0, 18.4)),
        sc!("FIELD_24 18 V", |c| dc_trip(c, |s| {
            s.rails.insert("field_24", 18.0);
        })),
        sc!("3.3 V dip 2.7 V", |c| dc_trip(c, |s| {
            s.rails.insert("v3v3", 2.7);
        })),
    ]
}

fn start(c: &mut Ckt) -> Stim {
    let mut s = powered();
    s.rails.insert("v3v3", 0.0);
    c.step(&s);
    s.rails.insert("v3v3", 3.3);
    c.step(&s);
    for n in ["j11_window", "j11_hold_a", "j11_hold_b"] {
        s.drive.insert(n, (3.3, 100.0));
    }
    c.step(&s);
    s.drive.insert("permit", (3.3, 50.0));
    c.step(&s);
    for n in ["j11_fire_a", "j11_fire_b"] {
        s.drive.insert(n, (3.3, 100.0));
    }
    c.step(&s);
    s
}

fn lost(c: &Ckt) -> u8 {
    let mut m = 0;
    if c.read(&DISA) != 1.0 || c.read(&DISB) != 1.0 {
        m |= LOST_DIS;
    }
    if c.read(&COILA) <= 16.0 || c.read(&COILB) <= 16.0 {
        m |= LOST_K;
    }
    m
}

fn dc_trip(c: &mut Ckt, apply: fn(&mut Stim)) -> u8 {
    let base = start(c);
    let mut s = base.clone();
    apply(&mut s);
    c.step(&s);
    let mut m = lost(c);
    c.step(&base); // cause removed, commands still held: must not restart
    if lost(c) & !m != 0 {
        m |= LOST_HOLD;
    }
    m
}

fn bias_trip(c: &mut Ckt, neg: &'static str, pos: &'static str, split: f64, span: f64) -> u8 {
    let base = start(c);
    let mut s = base.clone();
    // the split ground (leg_ret / sw_x) stays at 0
    s.rails.insert(neg, -split);
    s.rails.insert(pos, span - split);
    c.step(&s);
    let mut m = lost(c);
    c.step(&base);
    if lost(c) & !m != 0 {
        m |= LOST_HOLD;
    }
    m
}

fn latch_trip(c: &mut Ckt, amps: f64) -> u8 {
    let mut s = start(c);
    s.ct_amps = amps;
    s.drive.insert("permit", (0.0, 50.0));
    c.step(&s);
    let mut m = lost(c);
    s.ct_amps = 0.0;
    c.step(&s);
    // try a fresh, correct re-arm: the latch must refuse
    for n in ["j11_fire_a", "j11_fire_b"] {
        s.drive.insert(n, (0.0, 100.0));
    }
    c.step(&s);
    s.drive.insert("permit", (3.3, 50.0));
    c.step(&s);
    for n in ["j11_fire_a", "j11_fire_b"] {
        s.drive.insert(n, (3.3, 100.0));
    }
    c.step(&s);
    if lost(c) != 0 {
        m |= LOST_HOLD;
    }
    m
}

// ------------------------------------------------------------------ fault universe

const ICS: &[&str] = &[
    "U1", "U2", "U5", "U6", "U7", "U8", "U9", "U10", "U11", "U13", "U14", "U15", "U22", "U23", "U25", "U29", "U30", "U31", "U32",
    "U33", "U34", "U40", "U51", "U52", "U53", "U54", "U55", "U56", "U57", "U58", "U59", "U60", "U61", "U62", "U63",
    "U64", "U65", "U66", "U67", "U68", "U69", "U73", "U74", "U75", "U76", "U77", "U78", "U79", "U80", "U81", "U82",
    "U83", "U84", "U85", "U86", "U87", "U88", "U89", "U90", "U91", "U92", "U93", "U94", "Q1", "Q4", "Q7", "Q8", "Q9",
    "Q10", "Q11",
];

const PASSIVES: &[&str] = &[
    // shunt, OCP, OVP, HOT5
    "R26", "R27", "R28", "R29", "R30", "R31", "R32", "R33", "R34", "R35", "R36", "R37", "R48", "R49", "R50",
    // CT
    "R39", "R40", "R41", "R42", "R43", "R44", "R45", "R46", "R47", "R189", "R190", "R191", "R192", "R193", "D4", "D5",
    "D20", "D21",
    // bias monitors and aggregation
    "R59", "R63", "R65", "R79", "R80", "R81", "R82", "R83", "R84", "R85", "R86", "R87", "R88", "R89", "R90", "R91",
    "D14", "R97", "R98", "R99", "R100", "R101", "R102", "R103", "R104", "R105", "R106", "R107", "R108", "R109", "D15",
    "R112", "R113", "R114", "R115", "R116", "R117", "R118", "R119", "R120", "R121", "R122", "R123", "R124", "D16",
    "R126",
    // logic pulls, drivers, field
    "R6", "R7", "R8", "R14", "R15", "R16", "R73", "R76", "R151", "R152", "R155", "R156", "R157", "R158", "R170", "R171", "R172", "R173", "R174",
    "R175", "R177", "R178", "R179", "R180", "R181", "R182", "R185", "R186", "R187", "R188", "R194", "R195", "R196",
    "R198", "R199", "R200", "R201", "R202",
];

const CAP_NETS: &[&str] = &[
    "ocp_node", "ocp_thresh", "ovp_thresh", "vsense_in", "ref25", "hot5_uv_sense", "hot5_uv_raw", "ct_post",
    "ct_sense_mon", "ct_s1", "monitor_ls-uv", "monitor_ls-ov", "monitor_ls-spanuv", "monitor_ls-spanov",
    "bias_ha.monitor-uv", "bias_ha.monitor-ov", "bias_ha.monitor-spanuv", "bias_ha.monitor-spanov",
    "bias_hb.monitor-uv", "bias_hb.monitor-ov", "bias_hb.monitor-spanuv", "bias_hb.monitor-spanov",
];

fn universe(nl: &Netlist) -> Vec<Fault> {
    let mut out = Vec::new();
    let has = |r: &str, p: &str| nl.pins.contains_key(&(r.to_string(), p.to_string()));
    for &r in ICS {
        let k = kind(&nl.parts[r], r);
        for (a, b) in adjacent(k) {
            let (a, b) = (a.to_string(), b.to_string());
            if has(r, &a) && has(r, &b) && nl.pins[&(r.to_string(), a.clone())] != nl.pins[&(r.to_string(), b.clone())] {
                out.push(Fault::Bridge(r.into(), a, b));
            }
        }
        let (outs, ins) = io(k);
        for o in outs {
            if has(r, o) {
                out.push(Fault::Stuck(r.into(), o.to_string(), 0));
                out.push(Fault::Stuck(r.into(), o.to_string(), 1));
            }
        }
        for i in ins {
            if has(r, i) {
                out.push(Fault::Open(r.into(), i.to_string()));
            }
        }
    }
    for &r in PASSIVES {
        out.push(Fault::ROpen(r.into()));
        out.push(Fault::Short(r.into()));
    }
    // R5 Kelvin sense: an open sense pad, and a bridge between the two sense pads.
    // (R5.2 open floats the whole hot-side ground; that is a Stage 0 continuity check.)
    out.push(Fault::Open("R5".into(), "3".into()));
    out.push(Fault::Bridge("R5".into(), "2".into(), "3".into()));
    // T1 secondary.
    out.push(Fault::Open("T1".into(), "3".into()));
    out.push(Fault::Bridge("T1".into(), "3".into(), "4".into()));
    let caps: BTreeSet<String> = nl
        .pins
        .iter()
        .filter(|((r, _), &n)| r.starts_with('C') && CAP_NETS.contains(&nl.nets[n].as_str()))
        .map(|((r, _), _)| r.clone())
        .collect();
    for c in caps {
        out.push(Fault::Short(c));
    }
    out
}

// ------------------------------------------------------------------ evaluation

fn run_steps(c: &mut Ckt, steps: &[Step]) -> Vec<Vec<(f64, bool)>> {
    steps
        .iter()
        .map(|s| {
            c.step(&s.stim);
            let short = c.rail_short;
            s.obs.iter().map(|o| (c.read(o), short)).collect()
        })
        .collect()
}

// Every step whose readings differ from the good circuit, with the first difference in it.
fn differences(steps: &[Step], good: &[Vec<(f64, bool)>], bad: &[Vec<(f64, bool)>]) -> Vec<(usize, String)> {
    let mut out = Vec::new();
    for (i, s) in steps.iter().enumerate() {
        for (j, o) in s.obs.iter().enumerate() {
            // a hard rail-to-rail short shows as a current-limited supply
            if bad[i][j].1 {
                out.push((i, format!("{}: supply in current limit", s.id)));
                break;
            }
            if (good[i][j].0 - bad[i][j].0).abs() > o.tol {
                out.push((i, format!("{}: {}", s.id, o.name)));
                break;
            }
        }
    }
    out
}

// Step groups of the procedure, for the "what does this test alone catch" table.
const GROUPS: &[&str] = &[
    "S1.", "S2.0", "S2.1", "S2.2", "S2.3", "S2.4", "S2.5", "S2.6", "S2.7", "S2.OCP", "S2.OVP", "S2.HOT5", "S2.LS_UV",
    "S2.LS_OV", "S2.LS_SUV", "S2.LS_SOV", "S2.HA_UV", "S2.HA_OV", "S2.HA_SUV", "S2.HA_SOV", "S2.HB_UV", "S2.HB_OV",
    "S2.HB_SUV", "S2.HB_SOV", "S2.CTP", "S2.CTN", "S2.FLD", "S2.DIP", "S2.KEL", "S2.LAT", "S3.BUS", "S3.CTG",
    "S3.LAT", "S3.",
];

struct Row {
    fault: String,
    hides: Vec<String>,
    seen: Option<String>,
    steps: [Vec<usize>; 2], // steps that see it, for each ambiguity choice
}

fn main() {
    let args: Vec<String> = env::args().collect();
    let mut nl = netlist(&args[1]);
    let (ohm, mut mpns) = inventory(&args[2]);
    // the BOM of the board being built overrides the archived part numbers
    for line in fs::read_to_string(&args[3]).expect("BOM").lines().skip(1) {
        let f = csv_fields(line);
        for d in f[1].split(',') {
            mpns.insert(d.trim().to_string(), f[0].clone());
        }
    }
    for (r, part) in nl.parts.iter_mut() {
        match mpns.get(r) {
            Some(m) => *part = m.clone(),
            None => assert!(!r.starts_with('U') && !r.starts_with('Q'), "no MPN for {r}"),
        }
    }
    let outdir = &args[5];

    let steps = sequence();

    // Good circuit: both ambiguity choices must agree on every observation.
    let mut c0 = Ckt::new(&nl, &ohm, &Fault::None, 0);
    let good = run_steps(&mut c0, &steps);
    let mut c1 = Ckt::new(&nl, &ohm, &Fault::None, 1);
    let good1 = run_steps(&mut c1, &steps);
    let mut failures = Vec::new();
    let names = signatures(&steps, &good, outdir, &mut failures);
    for (i, s) in steps.iter().enumerate() {
        for (j, o) in s.obs.iter().enumerate() {
            if (good[i][j].0 - good1[i][j].0).abs() > o.tol {
                failures.push(format!("good circuit is ambiguous at {} {}", s.id, o.name));
            }
        }
    }
    let scen = scenarios();
    for (name, f) in &scen {
        for x in 0..2 {
            let m = f(&mut Ckt::new(&nl, &ohm, &Fault::None, x));
            if m != 0 {
                failures.push(format!("good circuit does not protect: {name} (x={x}) lost {}", lost_name(m)));
            }
        }
    }
    behaviour(&steps, &good, &mut failures);
    corners(&nl, &ohm, &mut failures);
    margins(&nl, &ohm, outdir);
    let pads = taps(&nl, &args[4], outdir, &mut failures);

    let mut table = String::from("step\taction\tobservation\tnominal\n");
    for (i, s) in steps.iter().enumerate() {
        for (j, o) in s.obs.iter().enumerate() {
            let v = good[i][j].0;
            let val = if o.logic.is_some() {
                if v > 0.75 {
                    "high".into()
                } else if v < 0.25 {
                    "low".into()
                } else {
                    "MID".into()
                }
            } else {
                format!("{:.4}", if v.abs() < 5e-5 { 0.0 } else { v })
            };
            table.push_str(&format!("{}\t{}\t{}\t{}\n", s.id, s.what, o.name, val));
        }
    }
    fs::write(format!("{outdir}/expected.tsv"), table).unwrap();

    let faults = universe(&nl);
    let rows: Mutex<Vec<(usize, Row)>> = Mutex::new(Vec::new());
    let next = AtomicUsize::new(0);
    let threads = thread::available_parallelism().map(|n| n.get()).unwrap_or(4);
    thread::scope(|sc| {
        for _ in 0..threads {
            sc.spawn(|| {
                let scen = scenarios();
                loop {
                    let i = next.fetch_add(1, Ordering::SeqCst);
                    if i >= faults.len() {
                        break;
                    }
                    let f = &faults[i];
                    let mut c = Ckt::new(&nl, &ohm, f, 0);
                    let mut hides = Vec::new();
                    for (name, run) in &scen {
                        let m = (0..2).fold(0, |m, x| m | run(c.reset(x)));
                        if m != 0 {
                            hides.push(format!("{name} ({})", lost_name(m)));
                        }
                    }
                    let d: Vec<_> = (0..2)
                        .map(|x| differences(&steps, &good, &run_steps(c.reset(x), &steps)))
                        .collect();
                    let seen = if d.iter().all(|v| !v.is_empty()) { Some(d[0][0].1.clone()) } else { None };
                    let ids = |k: usize| d[k].iter().map(|p| p.0).collect();
                    let row = Row { fault: f.name(), hides, seen, steps: [ids(0), ids(1)] };
                    rows.lock().unwrap().push((i, row));
                }
            });
        }
    });
    let mut rows = rows.into_inner().unwrap();
    rows.sort_by_key(|r| r.0);

    let mut all = String::from("fault\ttrips_hidden\tfirst_step_that_sees_it\n");
    let (mut n_hide, mut n_hide_seen, mut n_blind, mut n_quiet) = (0, 0, 0, 0);
    let mut blind = String::from("fault\ttrips_hidden\n");
    for (_, r) in &rows {
        let h = if r.hides.is_empty() { "-".to_string() } else { r.hides.join("; ") };
        all.push_str(&format!("{}\t{}\t{}\n", r.fault, h, r.seen.as_deref().unwrap_or("NOT SEEN")));
        match (r.hides.is_empty(), r.seen.is_some()) {
            (false, true) => {
                n_hide += 1;
                n_hide_seen += 1;
            }
            (false, false) => {
                n_hide += 1;
                n_blind += 1;
                blind.push_str(&format!("{}\t{}\n", r.fault, h));
            }
            (true, false) => n_quiet += 1,
            _ => {}
        }
    }
    fs::write(format!("{outdir}/faults.tsv"), all).unwrap();
    let mut need = String::from("group_left_out\ttrip_hiding_faults_then_missed\texample\n");
    for g in GROUPS {
        let missed: Vec<&str> = rows
            .iter()
            .filter(|(_, r)| !r.hides.is_empty() && r.seen.is_some())
            .filter(|(_, r)| r.steps.iter().any(|v| v.iter().all(|&i| steps[i].id.starts_with(g))))
            .map(|(_, r)| r.fault.as_str())
            .collect();
        need.push_str(&format!("{g}\t{}\t{}\n", missed.len(), missed.first().copied().unwrap_or("-")));
    }
    fs::write(format!("{outdir}/necessity.tsv"), need).unwrap();
    fs::write(format!("{outdir}/undetected.tsv"), &blind).unwrap();
    let summary = format!(
        "faults injected\t{}\nhide at least one trip\t{}\n  of those, seen by a bench step\t{}\n  of those, NOT seen\t{}\nharmless to the trips and not seen\t{}\nbench steps with readings\t{}\ntrip scenarios\t{}\n",
        rows.len(),
        n_hide,
        n_hide_seen,
        n_blind,
        n_quiet,
        steps.iter().filter(|s| !s.obs.is_empty()).count(),
        scen.len(),
    );
    fs::write(format!("{outdir}/summary.tsv"), &summary).unwrap();
    print!("{summary}");

    // board.conf: KEY='value' lines
    let dir = args[6].clone();
    let board: HashMap<String, String> = fs::read_to_string(format!("{dir}/board.conf"))
        .expect("board.conf")
        .lines()
        .filter_map(|l| l.split_once('=').filter(|_| !l.starts_with('#')))
        .map(|(k, v)| (k.to_string(), v.trim_matches('\'').to_string()))
        .collect();
    let undetected = blind.lines().skip(1).filter_map(|l| l.split('\t').next()).map(String::from).collect();
    let ctx = doc::Ctx {
        dir,
        nl: &nl,
        ohm: &ohm,
        mpns: &mpns,
        steps: &steps,
        good: &good,
        names: &names,
        pads: &pads,
        board: &board,
        undetected,
        notes: fs::read_to_string(&args[7]).expect("assembly notes"),
    };
    doc::render(&ctx, outdir, &mut failures);
    if !failures.is_empty() {
        for f in &failures {
            eprintln!("FAIL {f}");
        }
        std::process::exit(1);
    }
}

// The operator's view: each step's readings as H/L, given a name. An unnamed pattern fails.
// Order: the columns of base_obs() without BUS_PRESENT.
const SIGNATURES: &[(&str, &str, &str)] = &[
    ("HOT-OFF", "HHLHHLHLHHLLL", "hot side unpowered: disabled, BIAS_BAD and BUS_FAULT high"),
    ("READY", "HHLLLLHLHHLLL", "healthy, disabled, contactors out"),
    ("PERMITTED", "LLHLLLHHHHLLL", "PERMIT accepted, contactors not yet fired"),
    ("RUN", "LLHLLLHHLLLHH", "armed, both contactors in"),
    ("GATES-OFF", "HHLLLLHLLLLHH", "gates disabled (WINDOW or PERMIT low), contactors still in"),
    ("B-ONLY", "HHLLLLHLHLLLH", "contactor A out, B in"),
    ("BUS-TRIP", "HHLLHHHLHHLLL", "OCP, OVP or HOT5: everything off"),
    ("BIAS-TRIP", "HHLHLLHLHHLLL", "a bias monitor: everything off"),
    ("CT-OC", "HHLLHLHLHHLLL", "CT overcurrent: everything off"),
    ("RUN+CT", "LLHLLLHHLLHHH", "armed, CT_ACTIVE, not latched"),
    ("LATCHED+CT", "HHLLLLLLHHHLL", "CT latch set, current still seen"),
    ("LATCHED", "HHLLLLLLHHLLL", "CT latch set: nothing re-arms until 3.3 V is cycled"),
];

fn signatures(steps: &[Step], good: &[Vec<(f64, bool)>], outdir: &str, failures: &mut Vec<String>) -> Vec<String> {
    let cols = base_obs();
    let mut names = vec![String::new(); steps.len()];
    let mut table: BTreeMap<String, Vec<(String, String)>> = BTreeMap::new();
    let mut order: Vec<String> = Vec::new();
    for (i, s) in steps.iter().enumerate() {
        if s.obs.len() < cols.len() || s.obs.iter().zip(&cols).any(|(a, b)| a.name != b.name) {
            continue;
        }
        let pattern: String = (0..13)
            .map(|j| {
                let v = good[i][j].0;
                let high = match j {
                    8 | 9 => v > 1.0, // coil sink: high = contactor released
                    _ => v > 0.5,
                };
                if high { 'H' } else { 'L' }
            })
            .collect();
        let name = match SIGNATURES.iter().find(|x| x.1 == pattern) {
            Some(x) => x.0,
            None => {
                failures.push(format!("{}: unnamed signature {pattern}", s.id));
                "?"
            }
        };
        names[i] = name.to_string();
        let (group, sub) = match s.id.rsplit_once('.') {
            Some((g, t)) if ["on", "run", "r0", "r1", "r2", "r3", "a", "b", "c", "d"].contains(&t) => (g.to_string(), t.to_string()),
            _ => (s.id.clone(), "-".to_string()),
        };
        // group names such as S2.OCP contain a dot of their own; "S2.0" must not be split
        let (group, sub) = if group == "S2" { (s.id.clone(), "-".to_string()) } else { (group, sub) };
        if !table.contains_key(&group) {
            order.push(group.clone());
        }
        table.entry(group).or_default().push((sub, name.to_string()));
    }
    let mut out = String::from("# Expected signatures (generated by model.rs; do not edit)\n\n");
    out.push_str("H/L per signal. Coil columns are J12.2/J12.7 to J12.5: H = FIELD_24 present (contactor released), L < 0.5 V (pulled in).\n");
    out.push_str("BUS_PRESENT (J11.11) is not in the table: low in stages 1-2, high whenever J8-J10 is above about 29 V.\n\n| Name |");
    for c in &cols[..13] {
        out.push_str(&format!(" {} |", c.name));
    }
    out.push_str(" Meaning |\n|---|");
    out.push_str(&"---|".repeat(14));
    out.push('\n');
    for (name, pattern, meaning) in SIGNATURES {
        out.push_str(&format!("| {name} |"));
        for ch in pattern.chars() {
            out.push_str(&format!(" {ch} |"));
        }
        out.push_str(&format!(" {meaning} |\n"));
    }
    out.push_str("\n## Signature at each step\n\n| Step | Sub-steps in order |\n|---|---|\n");
    for g in order {
        let l: Vec<String> = table[&g]
            .iter()
            .map(|(sub, n)| if sub == "-" { n.clone() } else { format!("{sub} {n}") })
            .collect();
        out.push_str(&format!("| {g} | {} |\n", l.join(" · ")));
    }
    fs::write(format!("{outdir}/signatures.md"), out).unwrap();
    names
}

// (designator.pin, net it must be on, what the procedure does there)
fn tap_list() -> Vec<(String, String, String)> {
    let mut v: Vec<(String, String, String)> = Vec::new();
    let mut add = |pad: &str, net: &str, use_: &str| v.push((pad.into(), net.into(), use_.into()));
    for i in injections() {
        add(i.pad_a, i.a, i.id);
        add(i.pad_b, i.b, i.id);
    }
    add("TP13.1", "v3v3", "S2.LATP");
    add("R193.2", "ct_post", "S2.LATP/S2.LATN");
    add("TP33.1", "selv_gnd", "S2.LATN");
    add("TP5.1", "ocp_node", "S2.0/S2.KEL");
    add("TP25.1", "ocp_kelvin_p", "hot-side meter reference");
    add("R32.1", "ref25", "S2.0");
    add("R35.1", "ocp_thresh", "S2.0");
    add("R37.1", "ovp_thresh", "S2.0");
    add("R30.1", "vsense_in", "S2.0/S3.BUS");
    add("R49.1", "hot5_uv_sense", "S2.0");
    add("TP20.1", "ct_mon", "S2.0/S3.CTG");
    add("TP49.1", "leg_a-driver_dis", "DIS_A");
    add("C136.1", "bias_ha.monitor-v5", "U38 5 V, S2.0/S2.RIP");
    add("C140.1", "bias_hb.monitor-v5", "U39 5 V, S2.0/S2.RIP");
    add("U70.1", "obs_15", "orientation, stage 0");
    add("TP50.1", "leg_b-driver_dis", "DIS_B");
    for (pad, net) in [
        ("TP17.1", "permit_safe"),
        ("TP18.1", "bias_bad"),
        ("TP19.1", "bus_fault"),
        ("TP7.1", "bus_fault_hot"),
        ("TP54.1", "ct_clean"),
        ("TP14.1", "g_ha"),
        ("TP15.1", "g_la"),
        ("TP16.1", "g_hb"),
        ("TP48.1", "g_lb"),
        ("TP2.1", "n_ls"),
        ("TP3.1", "v15_ls"),
        ("TP4.1", "v24_raw"),
        ("TP6.1", "hot5"),
        ("TP8.1", "n_ha"),
        ("TP9.1", "p_ha"),
        ("TP10.1", "n_hb"),
        ("TP11.1", "p_hb"),
        ("TP12.1", "v15_selv"),
        ("TP22.1", "leg_ret"),
        ("TP28.1", "sw_a"),
        ("TP30.1", "sw_b"),
        ("TP56.1", "selv_gnd"),
    ] {
        add(pad, net, "readings");
    }
    v
}

fn taps(
    nl: &Netlist,
    pcb: &str,
    outdir: &str,
    failures: &mut Vec<String>,
) -> HashMap<String, (f64, f64)> {
    // board side of each footprint
    let root = sexp(&fs::read_to_string(pcb).expect("pcb"));
    let mut side = HashMap::new();
    let mut tp_net = HashMap::new();
    for f in list(&list(&root)[0]).iter().filter(|c| head(c) == "footprint") {
        let r = list(f)
            .iter()
            .find(|c| head(c) == "property" && matches!(list(c).get(1), Some(Sx::A(a)) if a == "Reference"))
            .and_then(|c| match list(c).get(2) {
                Some(Sx::A(a)) => Some(a.clone()),
                _ => None,
            })
            .unwrap_or_default();
        let s = if atom(child(f, "layer")) == "B.Cu" { "back" } else { "front" };
        side.insert(r.clone(), s);
        for pad in list(f).iter().filter(|c| head(c) == "pad") {
            if let (Some(Sx::A(num)), Some(net)) = (list(pad).get(1), child(pad, "net")) {
                if let Some(Sx::A(name)) = list(net).last() {
                    tp_net.insert(format!("{r}.{num}"), name.clone());
                }
            }
        }
    }
    // absolute pad positions: the pad offset turned by the footprint angle
    let mut xy = HashMap::new();
    let val = |s: Option<&Sx>, i: usize| match s.map(list).and_then(|v| v.get(i)) {
        Some(Sx::A(v)) => v.parse::<f64>().unwrap_or(f64::NAN),
        _ => f64::NAN,
    };
    for f in list(&list(&root)[0]).iter().filter(|c| head(c) == "footprint") {
        let r = list(f)
            .iter()
            .find(|c| head(c) == "property" && matches!(list(c).get(1), Some(Sx::A(a)) if a == "Reference"))
            .and_then(|c| match list(c).get(2) {
                Some(Sx::A(a)) => Some(a.clone()),
                _ => None,
            })
            .unwrap_or_default();
        let at = child(f, "at");
        let a = val(at, 3);
        let a = if a.is_nan() { 0.0 } else { a.to_radians() };
        for pad in list(f).iter().filter(|c| head(c) == "pad") {
            if let Some(Sx::A(num)) = list(pad).get(1) {
                let (px, py) = (val(child(pad, "at"), 1), val(child(pad, "at"), 2));
                xy.entry(format!("{r}.{num}")).or_insert((
                    val(at, 1) + px * a.cos() + py * a.sin(),
                    val(at, 2) - px * a.sin() + py * a.cos(),
                ));
            }
        }
    }
    // The board must join exactly what the netlist joins (net names may be aliases).
    // K1 and K2 are the off-board contactors.
    let mut to_board: BTreeMap<usize, &String> = BTreeMap::new();
    let mut to_netlist: BTreeMap<&String, usize> = BTreeMap::new();
    for ((r, p), &n) in &nl.pins {
        if r == "K1" || r == "K2" {
            continue;
        }
        let pad = format!("{r}.{p}");
        match tp_net.get(&pad) {
            Some(b) => {
                if *to_board.entry(n).or_insert(b) != b || *to_netlist.entry(b).or_insert(n) != n {
                    failures.push(format!("board joins {pad} differently from netlist net {}", nl.nets[n]));
                }
            }
            None => failures.push(format!("board has no pad {pad} on a net")),
        }
    }
    let mut rows = BTreeMap::new();
    for (pad, net, use_) in tap_list() {
        let (r, p) = pad.split_once('.').unwrap();
        // test points are board-only, so their net comes from the PCB; parts from the netlist
        let found = if r.starts_with("TP") {
            tp_net.get(&pad).cloned()
        } else {
            nl.pins.get(&(r.to_string(), p.to_string())).map(|&n| nl.nets[n].clone())
        };
        if found.as_deref() != Some(net.as_str()) {
            failures.push(format!("{pad} is on {found:?}, procedure expects {net}"));
        }
        let pos = xy.get(&pad);
        match pos {
            Some(&(x, y)) => {
                rows.entry(pad.clone()).or_insert((net, x, y, side[r], Vec::new())).4.push(use_);
            }
            None => failures.push(format!("no position for {pad}")),
        }
    }
    let mut out = String::from("pad\tnet\tx_mm\ty_mm\tside\tused_by\n");
    for (pad, (net, x, y, s, mut uses)) in rows {
        uses.dedup();
        out.push_str(&format!("{pad}\t{net}\t{x:.3}\t{y:.3}\t{s}\t{}\n", uses.join(",")));
    }
    fs::write(format!("{outdir}/taps.tsv"), out).unwrap();
    // the exact rows the procedure must carry (check.sh compares them)
    let rows: String = injections()
        .iter()
        .map(|i| format!("| {} | {} | {} | {} | {} |\n", i.id, i.pad_a, i.pad_b, doc::kohm(i.hold), doc::kohm(i.trip)))
        .collect();
    fs::write(format!("{outdir}/injections.md"), rows).unwrap();
    xy
}

// Every bench injection must still do its job with rails at their tolerance limits and a
// 1 % injection resistor. Reference, divider and comparator-offset errors are not swept;
// injection-margins.tsv gives the resistance at which each trip boundary sits.
fn corners(nl: &Netlist, ohm: &HashMap<String, f64>, failures: &mut Vec<String>) {
    for i in injections() {
        for n in 0..16 {
            let hi = |bit: usize| n >> bit & 1 == 1;
            let span = if hi(0) { 17.16 } else { 16.66 };
            let split = if hi(1) { 2.05 } else { 1.97 };
            let hot5 = if hi(2) { 5.1 } else { 4.9 };
            let scale = if hi(3) { 1.01 } else { 0.99 };
            for (value, want) in [(i.hold, false), (i.trip, true)] {
                let mut c = Ckt::new(nl, ohm, &Fault::None, 0);
                let mut s = start(&mut c);
                for (neg, pos) in [("n_ls", "v15_ls"), ("n_ha", "p_ha"), ("n_hb", "p_hb")] {
                    s.rails.insert(neg, -split);
                    s.rails.insert(pos, span - split);
                }
                s.rails.insert("hot5", hot5);
                c.step(&s);
                s.inject.push((i.a, i.b, value * scale));
                c.step(&s);
                let tripped = c.read(&DISA) == 1.0;
                if tripped != want {
                    failures.push(format!("corner {n}: {} {} tripped={tripped}", i.id, res(value)));
                }
            }
        }
    }
}

// Bisect for the injection resistance at which each sensor changes its mind (nominal rails).
fn margins(nl: &Netlist, ohm: &HashMap<String, f64>, outdir: &str) {
    let mut out = String::from("test\tno_trip_ohm\tboundary_ohm\ttrip_ohm\tno_trip_over_boundary\tboundary_over_trip\n");
    for i in injections() {
        let trips = |r: f64| {
            let mut c = Ckt::new(nl, ohm, &Fault::None, 0);
            let mut s = start(&mut c);
            s.inject.push((i.a, i.b, r));
            c.step(&s);
            c.read(&DISA) == 1.0
        };
        let (mut lo, mut hi) = (i.trip, i.hold);
        for _ in 0..30 {
            let mid = (lo * hi).sqrt();
            if trips(mid) {
                lo = mid;
            } else {
                hi = mid;
            }
        }
        out.push_str(&format!(
            "{}\t{}\t{:.0}\t{}\t{:.2}\t{:.2}\n",
            i.id,
            i.hold,
            lo,
            i.trip,
            i.hold / lo,
            lo / i.trip
        ));
    }
    fs::write(format!("{outdir}/injection-margins.tsv"), out).unwrap();
}

// Facts the procedure relies on, asserted against the good circuit.
fn behaviour(steps: &[Step], good: &[Vec<(f64, bool)>], failures: &mut Vec<String>) {
    let mut get = |id: &str, name: &str, want: f64| {
        for (i, s) in steps.iter().enumerate() {
            if s.id == id {
                for (j, o) in s.obs.iter().enumerate() {
                    if o.name == name {
                        let v = good[i][j].0;
                        let ok = if o.logic.is_some() {
                            (v - want).abs() < 0.1
                        } else if want > 16.0 {
                            v > 16.0
                        } else {
                            (v - want).abs() <= want.abs() * 0.01 + 1.0 * o.tol
                        };
                        if !ok {
                            failures.push(format!("{id} {name}: model says {v:.4}, procedure says {want}"));
                        }
                        return;
                    }
                }
                return; // skipped step
            }
        }
        failures.push(format!("no step {id}"));
    };
    for id in ["S1.1", "S1.2"] {
        get(id, DISA.name, 1.0);
        get(id, DISB.name, 1.0);
        get(id, COILA.name, 24.0);
        get(id, COILB.name, 24.0);
    }
    get("S2.0", "TP5 OCP_NODE - TP25", 1.25);
    get("S2.0", "R32.1 REF25 - TP25", 2.5);
    get("S2.0", "R35.1 OCP_THRESH - TP25", 1.2037);
    get("S2.0", "R37.1 OVP_THRESH - TP25", 2.3333);
    get("S2.0", "R49.1 HOT5_SENSE - TP25", 0.4348);
    get("S2.0", "TP20 CT_MON", 1.65);
    for id in ["S2.1", "S2.2", "S2.5", "S2.5b"] {
        get(id, DISA.name, 1.0);
    }
    get("S2.3.r2", DISA.name, 0.0);
    get("S2.3.r2", COILA.name, 24.0);
    get("S2.3.r3", COILA.name, 0.0);
    get("S2.3.r3", COILB.name, 0.0);
    get("S2.5", COILA.name, 0.0); // WINDOW alone does not open the contactors
    get("S2.6a", COILA.name, 24.0);
    get("S2.6a", COILB.name, 0.0);
    get("S2.6b", COILA.name, 24.0);
    get("S2.7.b", DISA.name, 1.0);
    get("S2.7.b", COILA.name, 0.0);
    get("S2.7.b", COILB.name, 0.0);
    get("S2.7.c", DISA.name, 0.0);
    for i in injections() {
        let n = format!("{}n.a", i.id);
        get(&n, DISA.name, 0.0);
        get(&n, COILA.name, 0.0);
    }
    for id in ["S2.OCP", "S2.OVP", "S2.HOT5", "S2.CTP", "S2.CTN", "S2.FLD", "S2.DIP"]
        .iter()
        .map(|s| s.to_string())
        .chain(injections().iter().skip(3).map(|i| i.id.to_string()))
    {
        for t in ["a", "b"] {
            let n = format!("{id}.{t}");
            get(&n, DISA.name, 1.0);
            get(&n, DISB.name, 1.0);
            get(&n, COILA.name, 24.0);
            get(&n, COILB.name, 24.0);
        }
    }
    for id in ["S2.LATP", "S2.LATN"] {
        get(&format!("{id}n.a"), CTCLEAN.name, 1.0);
        get(&format!("{id}.a"), CTCLEAN.name, 1.0);
        get(&format!("{id}.a"), "J11.8 CT_ACTIVE", 1.0);
        get(&format!("{id}.b"), CTCLEAN.name, 0.0);
        get(&format!("{id}.b"), COILA.name, 24.0);
        get(&format!("{id}.c"), CTCLEAN.name, 0.0);
        get(&format!("{id}x.r3"), COILA.name, 24.0);
        get(&format!("{id}x.r3"), DISA.name, 1.0);
    }
    get("S2.ERASE.b", CTCLEAN.name, 1.0);
    get("S2.KEL.a", "TP5 OCP_NODE - TP25", 1.2525);
    get("S3.BUS", "R30.1 VSENSE_IN - TP25", 0.4);
    get("S3.CTG+", "TP20 CT_MON", 1.80);
    get("S3.CTG-", "TP20 CT_MON", 1.50);
    get("S3.STOP.a", DISA.name, 0.0);
    get("S3.STOP.b", DISA.name, 1.0);
    get("S3.STOP.b", COILA.name, 0.0);
    get("S3.STOP.d", CTCLEAN.name, 1.0);
    get("S3.STOP.d", COILA.name, 24.0);
    for id in ["S3.LATP", "S3.LATN"] {
        get(&format!("{id}.a"), CTCLEAN.name, 0.0);
        get(&format!("{id}.b"), CTCLEAN.name, 0.0);
    }
}
