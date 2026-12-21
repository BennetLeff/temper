//! Recompute CPL rotations from the board pads and the supplier pad records.
//!
//! usage: rot <section.kicad_pcb> <pads.tsv> <sites.tsv> <variants.tsv>
//! Prints one row per (site, variant) and exits non-zero on any disagreement.
//!
//! Frames: KiCad stores Y down and positive angles counter-clockwise on screen.
//! The CPL and the supplier records are Y up, positive counter-clockwise, seen from the top.

use std::collections::{BTreeMap, HashMap};
use std::{env, fs, process};

enum Node {
    Atom(String),
    List(Vec<Node>),
}

impl Node {
    fn list(&self) -> &[Node] {
        match self {
            Node::List(v) => v,
            Node::Atom(_) => &[],
        }
    }
    fn atom(&self) -> Option<&str> {
        match self {
            Node::Atom(s) => Some(s),
            Node::List(_) => None,
        }
    }
    fn tag(&self) -> Option<&str> {
        self.list().first().and_then(Node::atom)
    }
    fn child<'a>(&'a self, tag: &'a str) -> Option<&'a Node> {
        self.list().iter().find(|n| n.tag() == Some(tag))
    }
    fn arg(&self, i: usize) -> Option<&str> {
        self.list().get(i).and_then(Node::atom)
    }
    fn num(&self, i: usize) -> f64 {
        self.arg(i).and_then(|s| s.parse().ok()).unwrap_or(0.0)
    }
}

fn parse(src: &str) -> Result<Node, String> {
    let mut stack: Vec<Vec<Node>> = vec![Vec::new()];
    let mut chars = src.chars().peekable();
    while let Some(c) = chars.next() {
        match c {
            '(' => stack.push(Vec::new()),
            ')' => {
                let done = stack.pop().ok_or("unbalanced )")?;
                stack.last_mut().ok_or("unbalanced )")?.push(Node::List(done));
            }
            '"' => {
                let mut s = String::new();
                loop {
                    match chars.next().ok_or("unterminated string")? {
                        '"' => break,
                        '\\' => s.push(chars.next().ok_or("unterminated escape")?),
                        other => s.push(other),
                    }
                }
                stack.last_mut().ok_or("unbalanced")?.push(Node::Atom(s));
            }
            c if c.is_whitespace() => {}
            c => {
                let mut s = String::from(c);
                while let Some(&n) = chars.peek() {
                    if n == '(' || n == ')' || n.is_whitespace() {
                        break;
                    }
                    s.push(n);
                    chars.next();
                }
                stack.last_mut().ok_or("unbalanced")?.push(Node::Atom(s));
            }
        }
    }
    let mut top = stack.pop().ok_or("empty")?;
    if !stack.is_empty() || top.is_empty() {
        return Err("unbalanced (".into());
    }
    Ok(top.remove(0))
}

struct Part {
    x: f64,
    y: f64,
    angle: f64,
    front: bool,
    /// pin number -> centre in the CPL frame
    pads: BTreeMap<u32, (f64, f64)>,
}

fn board(root: &Node) -> HashMap<String, Part> {
    let mut out = HashMap::new();
    for fp in root.list().iter().filter(|n| n.tag() == Some("footprint")) {
        let Some(reference) = fp
            .list()
            .iter()
            .find(|n| n.tag() == Some("property") && n.arg(1) == Some("Reference"))
            .and_then(|n| n.arg(2))
        else {
            continue;
        };
        let Some(at) = fp.child("at") else { continue };
        let (fx, fy, angle) = (at.num(1), at.num(2), at.num(3));
        let (s, c) = angle.to_radians().sin_cos();
        let mut pads = BTreeMap::new();
        for pad in fp.list().iter().filter(|n| n.tag() == Some("pad")) {
            let (Some(pin), Some(at)) = (pad.arg(1).and_then(|p| p.parse::<u32>().ok()), pad.child("at"))
            else {
                continue;
            };
            let (px, py) = (at.num(1), at.num(2));
            let x = fx + px * c + py * s;
            let y = fy - px * s + py * c;
            pads.insert(pin, (x, -y));
        }
        let front = fp.child("layer").and_then(|l| l.arg(1)) == Some("F.Cu");
        out.insert(
            reference.to_string(),
            Part { x: fx, y: -fy, angle: angle.rem_euclid(360.0), front, pads },
        );
    }
    out
}

fn rows(path: &str) -> Result<Vec<Vec<String>>, String> {
    let text = fs::read_to_string(path).map_err(|e| format!("{path}: {e}"))?;
    Ok(text
        .lines()
        .filter(|l| !l.starts_with('#') && !l.trim().is_empty())
        .skip(1)
        .map(|l| l.split('\t').map(str::to_string).collect())
        .collect())
}

fn num(s: &str) -> Result<f64, String> {
    s.parse().map_err(|_| format!("bad number {s:?}"))
}

/// (rms error, worst pad error) of the library pads rotated by `deg` and placed at the part origin.
fn fit(part: &Part, lib: &BTreeMap<u32, (f64, f64)>, deg: f64) -> (f64, f64) {
    let (s, c) = deg.to_radians().sin_cos();
    let (mut sum, mut worst) = (0.0, 0.0_f64);
    for (pin, &(x, y)) in lib {
        let target = part.pads[pin];
        let dx = part.x + x * c - y * s - target.0;
        let dy = part.y + x * s + y * c - target.1;
        let d = dx.hypot(dy);
        sum += d * d;
        worst = worst.max(d);
    }
    ((sum / lib.len() as f64).sqrt(), worst)
}

fn run(args: &[String]) -> Result<(), String> {
    let [pcb, pads, sites, variants] = args else {
        return Err("usage: rot <pcb> <pads.tsv> <sites.tsv> <variants.tsv>".into());
    };
    let text = fs::read_to_string(pcb).map_err(|e| format!("{pcb}: {e}"))?;
    let parts = board(&parse(&text)?);

    let mut lib: HashMap<String, BTreeMap<u32, (f64, f64)>> = HashMap::new();
    for r in rows(pads)? {
        lib.entry(r[0].clone())
            .or_default()
            .insert(r[3].parse().map_err(|_| "bad pin")?, (num(&r[4])?, num(&r[5])?));
    }
    let variants = rows(variants)?;
    let mut failed = Vec::new();
    println!("designator\tvariant\tlcsc\tkicad_deg\tcpl_deg\trms_mm\tworst_mm\tnext_best_deg\tnext_worst_mm\tbasis");
    for s in rows(sites)? {
        let (name, group) = (&s[0], &s[1]);
        let part = parts.get(name).ok_or_else(|| format!("{name} is not on the board"))?;
        let (x, y, kicad) = (num(&s[2])?, num(&s[3])?, num(&s[4])?);
        if (part.x - x).abs() > 1e-4 || (part.y - y).abs() > 1e-4 || (part.angle - kicad).abs() > 1e-4 {
            failed.push(format!("{name}: sites.tsv does not match the board"));
        }
        if !part.front {
            failed.push(format!("{name}: not on the front layer"));
        }
        for v in variants.iter().filter(|v| &v[0] == group) {
            let claimed = (kicad + num(&v[6])?).rem_euclid(360.0);
            let code = &v[5];
            if v[7] != "pads" {
                println!("{name}\t{}\t{code}\t{kicad}\t{claimed}\t-\t-\t-\t-\theld, no supplier record", v[1]);
                continue;
            }
            let pads = lib.get(code).ok_or_else(|| format!("no pad record for {code}"))?;
            if pads.len() != part.pads.len() || pads.keys().any(|k| !part.pads.contains_key(k)) {
                return Err(format!("{name}: {code} pin set differs from the board"));
            }
            let mut fits: Vec<(f64, f64, f64)> = [0.0, 90.0, 180.0, 270.0]
                .iter()
                .map(|&d| {
                    let (rms, worst) = fit(part, pads, d);
                    (rms, worst, d)
                })
                .collect();
            fits.sort_by(|a, b| a.0.total_cmp(&b.0));
            // A two-pad resistor has no polarity: 180 degrees apart are the same placement.
            let two_pad = pads.len() == 2;
            let chosen = fits
                .iter()
                .copied()
                .find(|f| (f.2 - claimed).abs() < 1e-6)
                .ok_or_else(|| format!("{name}: {claimed} is not a right angle"))?;
            let other = fits
                .iter()
                .copied()
                .find(|f| f.2 != chosen.2 && !(two_pad && (f.2 - chosen.2).abs() == 180.0))
                .ok_or("no alternative")?;
            println!(
                "{name}\t{}\t{code}\t{kicad}\t{claimed}\t{:.4}\t{:.4}\t{}\t{:.4}\tpads",
                v[1], chosen.0, chosen.1, other.2, other.1
            );
            if chosen.0 > fits[0].0 + 1e-6 {
                failed.push(format!("{name} {code}: claimed {claimed} deg, pads say {}", fits[0].2));
            }
            // Land sizes differ a little between libraries; half a millimetre is about half a SOT-23 pad.
            if chosen.1 > 0.5 || other.1 < 3.0 * chosen.1 {
                failed.push(format!("{name} {code}: ambiguous fit {:.3} / {:.3} mm", chosen.1, other.1));
            }
        }
    }
    if failed.is_empty() {
        Ok(())
    } else {
        Err(failed.join("\n"))
    }
}

fn main() {
    let args: Vec<String> = env::args().skip(1).collect();
    if let Err(e) = run(&args) {
        eprintln!("FAIL: {e}");
        process::exit(1);
    }
}
