//! Bench 1 part override: rewrite a BOM/CPL pair for a chosen variant per part group.
//!
//!   override apply  --bom B.csv --cpl P.csv --choose u71=V --choose buffer=V --choose gate=V \
//!                   --out-bom B2.csv --out-cpl P2.csv
//!   override verify --bom B.csv --cpl P.csv
//!
//! The part tables are compiled in (variants.tsv, sites.tsv, forbidden.tsv), so a run cannot be
//! pointed at a looser list. Rows the tool does not control are copied byte for byte.
//! Nothing is written unless the input and the result both pass.

use std::collections::{BTreeMap, BTreeSet};
use std::{env, fs, process};

const VARIANTS: &str = include_str!("variants.tsv");
const SITES: &str = include_str!("sites.tsv");
const FORBIDDEN: &str = include_str!("forbidden.tsv");

#[derive(Clone)]
struct Variant {
    group: &'static str,
    id: &'static str,
    role: &'static str,
    mpn: &'static str,
    maker: &'static str,
    lcsc: &'static str,
    offset: f64,
    placement: &'static str,
}

struct Site {
    name: &'static str,
    group: &'static str,
    x: f64,
    y: f64,
    kicad: f64,
}

fn table(text: &'static str) -> impl Iterator<Item = Vec<&'static str>> {
    text.lines()
        .filter(|l| !l.starts_with('#') && !l.trim().is_empty())
        .skip(1)
        .map(|l| l.split('\t').collect())
}

fn number(s: &str) -> f64 {
    s.parse().expect("compiled-in table holds a bad number")
}

fn variants() -> Vec<Variant> {
    table(VARIANTS)
        .map(|r| Variant {
            group: r[0],
            id: r[1],
            role: r[2],
            mpn: r[3],
            maker: r[4],
            lcsc: r[5],
            offset: number(r[6]),
            placement: r[7],
        })
        .collect()
}

fn sites() -> Vec<Site> {
    table(SITES)
        .map(|r| Site { name: r[0], group: r[1], x: number(r[2]), y: number(r[3]), kicad: number(r[4]) })
        .collect()
}

/// Why this MPN or supplier code may never appear, if it may not.
fn forbidden(mpn: &str, lcsc: &str) -> Option<&'static str> {
    table(FORBIDDEN).find_map(|r| {
        let hit = match r[0] {
            "mpn" => r[1].eq_ignore_ascii_case(mpn.trim()),
            "lcsc" => !lcsc.trim().is_empty() && r[1].eq_ignore_ascii_case(lcsc.trim()),
            _ => panic!("unknown forbidden kind"),
        };
        hit.then_some(r[2])
    })
}

// ---------------------------------------------------------------- CSV

/// Split one CSV line. Multi-line fields and stray quotes are refused.
fn split(line: &str) -> Result<Vec<String>, String> {
    let mut out = vec![String::new()];
    let mut chars = line.chars().peekable();
    let mut quoted = false;
    while let Some(c) = chars.next() {
        let field = out.last_mut().expect("never empty");
        match c {
            '"' if quoted && chars.peek() == Some(&'"') => {
                chars.next();
                field.push('"');
            }
            '"' if quoted => {
                quoted = false;
                if !matches!(chars.peek(), None | Some(',')) {
                    return Err(format!("text after closing quote: {line}"));
                }
            }
            '"' if field.is_empty() => quoted = true,
            '"' => return Err(format!("stray quote: {line}")),
            ',' if !quoted => out.push(String::new()),
            other => field.push(other),
        }
    }
    if quoted {
        return Err(format!("unterminated quote: {line}"));
    }
    Ok(out)
}

fn join(fields: &[String]) -> String {
    fields
        .iter()
        .map(|f| {
            if f.contains(',') || f.contains('"') {
                format!("\"{}\"", f.replace('"', "\"\""))
            } else {
                f.clone()
            }
        })
        .collect::<Vec<_>>()
        .join(",")
}

struct Row {
    fields: Vec<String>,
    /// The original line; dropped once a field changes.
    raw: Option<String>,
}

struct Csv {
    header: String,
    columns: Vec<String>,
    rows: Vec<Row>,
    newline: &'static str,
}

impl Csv {
    fn read(what: &str, text: &str, need: &[&str]) -> Result<Csv, String> {
        let newline = if text.contains("\r\n") { "\r\n" } else { "\n" };
        let text = text.strip_prefix('\u{feff}').unwrap_or(text);
        let mut lines = text.lines();
        let header = lines.next().ok_or_else(|| format!("{what}: empty file"))?.to_string();
        let columns = split(&header)?;
        for n in need {
            if columns.iter().filter(|c| c.as_str() == *n).count() != 1 {
                return Err(format!("{what}: needs exactly one column {n:?}"));
            }
        }
        let mut rows = Vec::new();
        for line in lines.filter(|l| !l.trim().is_empty()) {
            let fields = split(line)?;
            if fields.len() != columns.len() {
                return Err(format!("{what}: wrong column count: {line}"));
            }
            rows.push(Row { fields, raw: Some(line.to_string()) });
        }
        Ok(Csv { header, columns, rows, newline })
    }

    fn col(&self, name: &str) -> usize {
        self.columns.iter().position(|c| c == name).expect("column checked on read")
    }

    fn write(&self) -> String {
        let mut out = format!("{}{}", self.header, self.newline);
        for r in &self.rows {
            out.push_str(&r.raw.clone().unwrap_or_else(|| join(&r.fields)));
            out.push_str(self.newline);
        }
        out
    }
}

const BOM_COLUMNS: [&str; 4] = ["Comment", "Designator", "Footprint", "LCSC Part #"];
const CPL_COLUMNS: [&str; 5] = ["Designator", "Mid X", "Mid Y", "Layer", "Rotation"];

fn designators(cell: &str) -> Vec<String> {
    cell.split(',').map(|d| d.trim().to_string()).collect()
}

/// Letters then digits. Ranges such as C1-C4 are refused so nothing can hide inside one.
fn well_formed(d: &str) -> bool {
    let digits = d.trim_start_matches(|c: char| c.is_ascii_uppercase());
    digits.len() < d.len() && !digits.is_empty() && digits.chars().all(|c| c.is_ascii_digit())
}

fn millimetres(s: &str) -> Option<f64> {
    s.trim().trim_end_matches("mm").parse::<f64>().ok().filter(|v| v.is_finite())
}

// ---------------------------------------------------------------- checks

#[derive(Clone, Copy, PartialEq)]
enum Mode {
    /// The archived base may still carry an under-rated part that apply is about to replace.
    Input,
    Release,
}

/// Returns the variant in use for each group, or every problem found.
fn check(bom: &Csv, cpl: &Csv, mode: Mode) -> Result<BTreeMap<&'static str, Variant>, Vec<String>> {
    let mut errors = Vec::new();
    let [comment, refs, _, code] = BOM_COLUMNS.map(|c| bom.col(c));
    let [name, mid_x, mid_y, layer, rotation] = CPL_COLUMNS.map(|c| cpl.col(c));

    let mut in_bom: BTreeMap<String, usize> = BTreeMap::new();
    for (i, row) in bom.rows.iter().enumerate() {
        let (mpn, lcsc) = (&row.fields[comment], &row.fields[code]);
        if let Some(why) = forbidden(mpn, lcsc) {
            errors.push(format!("forbidden part {mpn} {lcsc} for {}: {why}", row.fields[refs]));
        }
        for d in designators(&row.fields[refs]) {
            if !well_formed(&d) {
                errors.push(format!("BOM: malformed designator {d:?}"));
            } else if in_bom.insert(d.clone(), i).is_some() {
                errors.push(format!("BOM: duplicated designator {d}"));
            }
        }
    }
    let mut in_cpl: BTreeMap<String, usize> = BTreeMap::new();
    for (i, row) in cpl.rows.iter().enumerate() {
        let d = row.fields[name].trim().to_string();
        if !well_formed(&d) {
            errors.push(format!("CPL: malformed designator {d:?}"));
        } else if in_cpl.insert(d.clone(), i).is_some() {
            errors.push(format!("CPL: duplicated designator {d}"));
        }
        if millimetres(&row.fields[rotation]).is_none() {
            errors.push(format!("CPL: {d} has no numeric rotation"));
        }
    }
    for d in in_bom.keys().filter(|d| !in_cpl.contains_key(*d)) {
        errors.push(format!("missing from CPL: {d}"));
    }
    for d in in_cpl.keys().filter(|d| !in_bom.contains_key(*d)) {
        errors.push(format!("missing from BOM: {d}"));
    }

    let all = variants();
    let mut used: BTreeMap<&'static str, Variant> = BTreeMap::new();
    let mut controlled = BTreeSet::new();
    for site in sites() {
        controlled.insert(site.name.to_string());
        let (Some(&b), Some(&p)) = (in_bom.get(site.name), in_cpl.get(site.name)) else {
            errors.push(format!("missing controlled designator {}", site.name));
            continue;
        };
        let (mpn, lcsc) = (bom.rows[b].fields[comment].trim(), bom.rows[b].fields[code].trim());
        let Some(v) = all.iter().find(|v| v.group == site.group && v.mpn == mpn && v.lcsc == lcsc) else {
            errors.push(format!("{}: {mpn:?} with code {lcsc:?} is not an approved {} part", site.name, site.group));
            continue;
        };
        if v.role == "underrated" && mode == Mode::Release {
            errors.push(format!("{}: {} is under-rated for this position", site.name, v.mpn));
        }
        match used.get(site.group) {
            Some(u) if u.id != v.id => {
                errors.push(format!("{}: group {} mixes {} and {}", site.name, site.group, u.mpn, v.mpn))
            }
            Some(_) => {}
            None => {
                used.insert(site.group, v.clone());
            }
        }
        let row = &cpl.rows[p].fields;
        let want = (site.kicad + v.offset).rem_euclid(360.0);
        if let Some(got) = millimetres(&row[rotation]) {
            if (got.rem_euclid(360.0) - want).abs() > 1e-6 {
                errors.push(format!(
                    "{}: MPN and rotation do not match: {} needs {want}, CPL has {got}",
                    site.name, v.mpn
                ));
            }
        }
        if row[layer].trim() != "Top" {
            errors.push(format!("{}: controlled part is not on Top", site.name));
        }
        let near = |cell: &str, want: f64| millimetres(cell).is_some_and(|v| (v - want).abs() < 0.001);
        if !near(&row[mid_x], site.x) || !near(&row[mid_y], site.y) {
            errors.push(format!("{}: moved since the rotation was derived; rerun rot on the new board", site.name));
        }
    }
    // A controlled part on a site the tables do not know has an unchecked orientation.
    for (d, &b) in &in_bom {
        let mpn = bom.rows[b].fields[comment].trim();
        if !controlled.contains(d) && all.iter().any(|v| v.mpn == mpn) {
            errors.push(format!("{d}: {mpn} is a controlled part on an unlisted designator"));
        }
    }
    if errors.is_empty() {
        Ok(used)
    } else {
        Err(errors)
    }
}

// ---------------------------------------------------------------- apply

fn resolve(choices: &[(String, String)]) -> Result<BTreeMap<&'static str, Variant>, Vec<String>> {
    let all = variants();
    let mut errors = Vec::new();
    let mut picked: BTreeMap<&'static str, Variant> = BTreeMap::new();
    for (group, what) in choices {
        if let Some(why) = forbidden(what, what) {
            errors.push(format!("forbidden part chosen for {group}: {what}: {why}"));
            continue;
        }
        let Some(v) = all.iter().find(|v| v.group == group && (v.id == what || v.mpn == what)) else {
            errors.push(format!("unknown choice {group}={what}"));
            continue;
        };
        if v.role == "underrated" {
            errors.push(format!("forbidden part chosen for {group}: {} is under-rated", v.mpn));
        } else if picked.insert(v.group, v.clone()).is_some() {
            errors.push(format!("group {group} chosen twice"));
        }
    }
    let groups: BTreeSet<&str> = all.iter().map(|v| v.group).collect();
    for g in groups {
        // Groups with one variant need no choice; all others must be chosen on purpose.
        let options: Vec<&Variant> = all.iter().filter(|v| v.group == g).collect();
        if !picked.contains_key(g) {
            if options.len() == 1 {
                picked.insert(options[0].group, options[0].clone());
            } else {
                errors.push(format!("no --choose given for group {g}"));
            }
        }
    }
    if errors.is_empty() {
        Ok(picked)
    } else {
        Err(errors)
    }
}

fn apply(bom_text: &str, cpl_text: &str, choices: &[(String, String)]) -> Result<(String, String), Vec<String>> {
    let picked = resolve(choices)?;
    let mut bom = Csv::read("BOM", bom_text, &BOM_COLUMNS).map_err(|e| vec![e])?;
    let mut cpl = Csv::read("CPL", cpl_text, &CPL_COLUMNS).map_err(|e| vec![e])?;
    let used = check(&bom, &cpl, Mode::Input)?;

    let [comment, refs, footprint, code] = BOM_COLUMNS.map(|c| bom.col(c));
    let [name, _, _, _, rotation] = CPL_COLUMNS.map(|c| cpl.col(c));
    for (group, new) in &picked {
        if used[group].id == new.id {
            continue;
        }
        let names: BTreeSet<&str> = sites().iter().filter(|s| s.group == *group).map(|s| s.name).collect();
        // Take the group's designators out of whatever rows hold them.
        let mut moved: Vec<(String, String)> = Vec::new(); // (designator, footprint)
        let mut at = None;
        for (i, row) in bom.rows.iter_mut().enumerate() {
            let (take, keep): (Vec<String>, Vec<String>) =
                designators(&row.fields[refs]).into_iter().partition(|d| names.contains(d.as_str()));
            if take.is_empty() {
                continue;
            }
            at.get_or_insert(i);
            moved.extend(take.into_iter().map(|d| (d, row.fields[footprint].clone())));
            row.fields[refs] = keep.join(",");
            row.raw = None;
        }
        let at = at.expect("checked: every site is in the BOM");
        let mut by_footprint: BTreeMap<String, Vec<String>> = BTreeMap::new();
        for (d, f) in moved {
            by_footprint.entry(f).or_default().push(d);
        }
        for (f, ds) in by_footprint.into_iter().rev() {
            let same = bom.rows.iter_mut().find(|r| {
                r.fields[comment] == new.mpn && r.fields[code] == new.lcsc && r.fields[footprint] == f
                    && !r.fields[refs].is_empty()
            });
            if let Some(row) = same {
                row.fields[refs] = format!("{},{}", row.fields[refs], ds.join(","));
                row.raw = None;
                continue;
            }
            let mut fields = vec![String::new(); bom.columns.len()];
            fields[comment] = new.mpn.to_string();
            fields[refs] = ds.join(",");
            fields[footprint] = f;
            fields[code] = new.lcsc.to_string();
            bom.rows.insert(at, Row { fields, raw: None });
        }
        bom.rows.retain(|r| !r.fields[refs].is_empty());
        for site in sites().iter().filter(|s| s.group == *group) {
            let row = cpl
                .rows
                .iter_mut()
                .find(|r| r.fields[name].trim() == site.name)
                .expect("checked: every site is in the CPL");
            row.fields[rotation] = format!("{}", (site.kicad + new.offset).rem_euclid(360.0));
            row.raw = None;
        }
    }

    // Check the text that will be written, not the in-memory edit.
    let (bom_out, cpl_out) = (bom.write(), cpl.write());
    let bom = Csv::read("output BOM", &bom_out, &BOM_COLUMNS).map_err(|e| vec![e])?;
    let cpl = Csv::read("output CPL", &cpl_out, &CPL_COLUMNS).map_err(|e| vec![e])?;
    let result = check(&bom, &cpl, Mode::Release)?;
    for (group, v) in &picked {
        if result[group].id != v.id {
            return Err(vec![format!("internal error: {group} was not rewritten")]);
        }
    }
    Ok((bom_out, cpl_out))
}

// ---------------------------------------------------------------- command line

fn report(used: &BTreeMap<&'static str, Variant>) {
    for (g, v) in used {
        println!("{g}\t{}\t{}\t{}\t{}\tplacement={}", v.id, v.mpn, v.maker, v.lcsc, v.placement);
        if v.role == "fallback" {
            println!("NOTE {g}: fallback part; needs engineering approval and a supplier placement preview");
        }
        if v.placement == "held" {
            println!("NOTE {g}: rotation is carried from the U888 CPL; no supplier pad record was checked");
        }
    }
}

fn run(args: &[String]) -> Result<(), Vec<String>> {
    let usage = || vec!["usage: override apply|verify --bom F --cpl F [--choose g=v]... [--out-bom F --out-cpl F]".to_string()];
    let (command, rest) = args.split_first().ok_or_else(usage)?;
    let mut flags: BTreeMap<&str, &str> = BTreeMap::new();
    let mut choices = Vec::new();
    for pair in rest.chunks(2) {
        let [flag, value] = pair else { return Err(usage()) };
        if flag == "--choose" {
            let (g, v) = value.split_once('=').ok_or_else(usage)?;
            choices.push((g.to_string(), v.to_string()));
        } else if ["--bom", "--cpl", "--out-bom", "--out-cpl"].contains(&flag.as_str()) {
            if flags.insert(flag, value).is_some() {
                return Err(vec![format!("{flag} given twice")]);
            }
        } else {
            return Err(vec![format!("unknown flag {flag}")]);
        }
    }
    let path = |f: &str| flags.get(f).copied().ok_or_else(usage);
    let read = |p: &str| fs::read_to_string(p).map_err(|e| vec![format!("{p}: {e}")]);
    let (bom_text, cpl_text) = (read(path("--bom")?)?, read(path("--cpl")?)?);
    match command.as_str() {
        "verify" => {
            if !choices.is_empty() || flags.len() != 2 {
                return Err(usage());
            }
            let bom = Csv::read("BOM", &bom_text, &BOM_COLUMNS).map_err(|e| vec![e])?;
            let cpl = Csv::read("CPL", &cpl_text, &CPL_COLUMNS).map_err(|e| vec![e])?;
            report(&check(&bom, &cpl, Mode::Release)?);
        }
        "apply" => {
            let (out_bom, out_cpl) = (path("--out-bom")?, path("--out-cpl")?);
            if out_bom == out_cpl {
                return Err(vec!["outputs must be two different files".into()]);
            }
            let (bom_out, cpl_out) = apply(&bom_text, &cpl_text, &choices)?;
            let write = |p: &str, t: &str| fs::write(p, t).map_err(|e| vec![format!("{p}: {e}")]);
            write(out_bom, &bom_out)?;
            write(out_cpl, &cpl_out)?;
            report(&resolve(&choices)?);
        }
        _ => return Err(usage()),
    }
    Ok(())
}

fn main() {
    let args: Vec<String> = env::args().skip(1).collect();
    if let Err(errors) = run(&args) {
        for e in errors {
            eprintln!("FAIL: {e}");
        }
        process::exit(1);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn choose(list: &[(&str, &str)]) -> Vec<(String, String)> {
        list.iter().map(|(a, b)| (a.to_string(), b.to_string())).collect()
    }

    fn good() -> Vec<(String, String)> {
        choose(&[("u71", "dwer"), ("buffer", "dbvr"), ("gate", "crcw1")])
    }

    /// The U888 situation built from the tables: held codes and rotations plus two unrelated parts.
    fn base() -> (String, String) {
        let mut bom = String::from("Comment,Designator,Footprint,LCSC Part #\nCAP,\"C1,C2\",C_0603,C1\n");
        let mut cpl = String::from("Designator,Mid X,Mid Y,Layer,Rotation\nC1,1.000000mm,-1.000000mm,Top,0\nC2,2.000000mm,-1.000000mm,Top,90\n");
        for v in variants().iter().filter(|v| {
            matches!((v.group, v.id), ("u71", "dwer") | ("buffer", "dbvr") | ("gate", "old") | ("bias", _) | ("driver", _) | ("ct", _))
        }) {
            let here: Vec<Site> = sites().into_iter().filter(|s| s.group == v.group).collect();
            let names: Vec<&str> = here.iter().map(|s| s.name).collect();
            let row = [v.mpn.to_string(), names.join(","), format!("FP_{}", v.group), v.lcsc.to_string()];
            bom.push_str(&join(&row));
            bom.push('\n');
            for s in here {
                cpl.push_str(&format!("{},{:.6}mm,{:.6}mm,Top,{}\n", s.name, s.x, s.y, (s.kicad + v.offset).rem_euclid(360.0)));
            }
        }
        (bom, cpl)
    }

    fn corrected() -> (String, String) {
        let (b, c) = base();
        apply(&b, &c, &good()).expect("base must correct cleanly")
    }

    fn verify(bom: &str, cpl: &str) -> Result<(), String> {
        let b = Csv::read("BOM", bom, &BOM_COLUMNS)?;
        let c = Csv::read("CPL", cpl, &CPL_COLUMNS)?;
        check(&b, &c, Mode::Release).map(|_| ()).map_err(|e| e.join("\n"))
    }

    /// Replace exactly one occurrence, so a mutation that silently does nothing fails the test.
    fn swap(text: &str, from: &str, to: &str) -> String {
        assert_eq!(text.matches(from).count(), 1, "mutation target {from:?}");
        text.replacen(from, to, 1)
    }

    fn rejected(bom: &str, cpl: &str, why: &str) {
        let got = verify(bom, cpl).expect_err("verify accepted a bad pair");
        assert!(got.contains(why), "wanted {why:?}, got {got}");
    }

    fn refused(result: Result<(String, String), Vec<String>>, why: &str) {
        let got = result.expect_err("apply accepted a bad request").join("\n");
        assert!(got.contains(why), "wanted {why:?}, got {got}");
    }

    fn line<'a>(text: &'a str, start: &str) -> &'a str {
        text.lines().find(|l| l.starts_with(start)).expect("line present")
    }

    #[test]
    fn corrected_pair_passes_and_uncorrected_base_does_not() {
        let (b, c) = corrected();
        verify(&b, &c).unwrap();
        let (b, c) = base();
        rejected(&b, &c, "under-rated");
    }

    #[test]
    fn fallbacks_rotate_and_round_trip() {
        let (b, c) = corrected();
        let (b2, c2) = apply(&b, &c, &choose(&[("u71", "q1"), ("buffer", "dbvt"), ("gate", "crcw5")])).unwrap();
        verify(&b2, &c2).unwrap();
        assert!(line(&c2, "U71,").ends_with(",90"));
        assert!(line(&c2, "U15,").ends_with(",270"));
        assert!(line(&c2, "U90,").ends_with(",0"));
        assert!(line(&c2, "R10,").ends_with(",90"));
        let (_, c3) = apply(&b2, &c2, &good()).unwrap();
        assert_eq!(c3.lines().collect::<BTreeSet<_>>(), c.lines().collect::<BTreeSet<_>>());
    }

    #[test]
    fn rejects_mpn_rotation_mismatch() {
        let (b, c) = corrected();
        let u71 = line(&c, "U71,").to_string();
        rejected(&b, &swap(&c, &u71, &u71.replace(",180", ",90")), "MPN and rotation do not match");
        // Part swapped in the BOM, placement left alone.
        let b2 = swap(&b, "AMC3311DWER,U71,FP_u71,C22441843", "AMC3311QDWERQ1,U71,FP_u71,C22441844");
        rejected(&b2, &c, "MPN and rotation do not match");
        refused(apply(&b2, &c, &good()), "MPN and rotation do not match");
        let b3 = swap(&b, "SN74LVC1G17DBVR", "SN74LVC1G17DBVT").replace(",C7836", ",C2862344");
        rejected(&b3, &c, "MPN and rotation do not match");
        // The sign matters: held minus 90 is not held plus 90.
        let (b4, c4) = apply(&b, &c, &choose(&[("u71", "dwer"), ("buffer", "dbvt"), ("gate", "crcw1")])).unwrap();
        let u15 = line(&c4, "U15,").to_string();
        rejected(&b4, &swap(&c4, &u15, &u15.replace(",270", ",90")), "MPN and rotation do not match");
    }

    #[test]
    fn rejects_missing_designators() {
        let (b, c) = corrected();
        let c2 = swap(&c, &format!("{}\n", line(&c, "C2,")), "");
        rejected(&b, &c2, "missing from CPL: C2");
        rejected(&swap(&b, "\"C1,C2\"", "C1"), &c, "missing from BOM: C2");
        // Gone from both files: only the site table can notice.
        let b3 = swap(&b, &format!("{}\n", line(&b, "AMC3311DWER,")), "");
        let c3 = swap(&c, &format!("{}\n", line(&c, "U71,")), "");
        rejected(&b3, &c3, "missing controlled designator U71");
        refused(apply(&b3, &c3, &good()), "missing controlled designator U71");
    }

    #[test]
    fn rejects_duplicated_designators() {
        let (b, c) = corrected();
        rejected(&swap(&b, "\"C1,C2\"", "\"C1,C2,C2\""), &c, "BOM: duplicated designator C2");
        rejected(&format!("{b}CAP2,C1,C_0603,C9\n"), &c, "BOM: duplicated designator C1");
        rejected(&b, &format!("{c}C1,1.000000mm,-1.000000mm,Top,0\n"), "CPL: duplicated designator C1");
        rejected(&swap(&b, "\"C1,C2\"", "C1-C2"), &c, "malformed designator");
    }

    #[test]
    fn rejects_forbidden_parts() {
        let (b, c) = corrected();
        refused(apply(&b, &c, &[good(), choose(&[("bias", "R24C2T25-R")])].concat()), "forbidden part chosen for bias");
        rejected(&swap(&b, "R24C2T25/R-R,", "R24C2T25-R,"), &c, "forbidden part R24C2T25-R");
        rejected(&swap(&b, "R24C2T25/R-R,\"U41,U42\",FP_bias,", "R24C2T25/R-R,\"U41,U42\",FP_bias,C9900245652"), &c, "forbidden part");
        refused(apply(&b, &c, &[good(), choose(&[("ct", "CST3015-200ED")])].concat()), "forbidden part chosen for ct");
        rejected(&swap(&b, "CST3015-100ED,T1,FP_ct,", "CST3015-200ED,T1,FP_ct,C50132500"), &c, "1:200");
        // Right MPN text, wrong maker: only the supplier code tells them apart.
        rejected(&swap(&b, ",C7836", ",C19829662"), &c, "TECH PUBLIC");
        rejected(&swap(&b, ",C7836", ",C49365816"), &c, "not an approved buffer part");
        rejected(&swap(&b, "SN74LVC1G17DBVR,", "SN74LVC1G17DBVR-JSM,"), &c, "not an approved buffer part");
        refused(apply(&b, &c, &choose(&[("u71", "dwer"), ("buffer", "C19829662"), ("gate", "crcw1")])), "forbidden part chosen for buffer");
        refused(apply(&b, &c, &choose(&[("u71", "dwer"), ("buffer", "dbvr"), ("gate", "old")])), "under-rated");
        rejected(&swap(&b, "CRCW12063R90FKEAHP,", "CRCW12063R90FKEA,"), &c, "not an approved gate part");
    }

    #[test]
    fn rejects_incomplete_or_unknown_choices() {
        let (b, c) = base();
        refused(apply(&b, &c, &choose(&[("u71", "dwer"), ("buffer", "dbvr")])), "no --choose given for group gate");
        refused(apply(&b, &c, &[good(), choose(&[("u71", "q1")])].concat()), "chosen twice");
        refused(apply(&b, &c, &choose(&[("u71", "amc3330"), ("buffer", "dbvr"), ("gate", "crcw1")])), "unknown choice");
    }

    #[test]
    fn rejects_moved_flipped_and_unlisted_parts() {
        let (b, c) = corrected();
        let u15 = line(&c, "U15,").to_string();
        rejected(&b, &swap(&c, &u15, &u15.replace("103.095000mm", "103.595000mm")), "moved since");
        rejected(&b, &swap(&c, &u15, &u15.replace(",Top,", ",Bottom,")), "not on Top");
        rejected(&swap(&b, "\"C1,C2\",C_0603,C1", "SN74LVC1G17DBVR,\"C1,C2\",C_0603,C7836").replacen("CAP,SN74", "SN74", 1), &c, "unlisted designator");
    }

    #[test]
    fn keeps_rows_added_by_others() {
        let (b, c) = base();
        let added_b = "CAP 2u2,\"C300,C301\",C_1206,C999\n";
        let added_c = "C300,10.000000mm,-10.000000mm,Top,90\nC301,12.000000mm,-10.000000mm,Bottom,37.5\n";
        let (b2, c2) = apply(&format!("{b}{added_b}"), &format!("{c}{added_c}"), &choose(&[("u71", "q1"), ("buffer", "dbvt"), ("gate", "crcw1")])).unwrap();
        assert!(b2.ends_with(added_b));
        assert!(c2.ends_with(added_c));
        verify(&b2, &c2).unwrap();
        // An added part must still appear in both files.
        rejected(&b2, &swap(&c2, "C301,12.000000mm,-10.000000mm,Bottom,37.5\n", ""), "missing from CPL: C301");
    }
}
