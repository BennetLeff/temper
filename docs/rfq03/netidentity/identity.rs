// Restricted to this normalized Atopile export, source PCB and RFQ CSV formats.
// Atopile's netlist libsource is diagnostic only. Never use it to select a part.
use std::{
    collections::{BTreeMap as Map, BTreeSet as Set},
    fs,
};
const PREFIX: &str = "UNIT/elec/src/controller.ato:SelvController::";
fn load(p: &str) -> String {
    fs::read_to_string(p).unwrap()
}
fn field<'a>(s: &'a str, k: &str) -> &'a str {
    s.split_once(k).unwrap().1.split_once('"').unwrap().0
}
fn rows(s: &str) -> impl Iterator<Item = Vec<&str>> {
    s.lines().skip(1).map(|x| x.split('\t').collect())
}
// The pinned files contain quoted commas, no nested quotes or multiline fields.
fn csv(mut s: &str, n: usize) -> Vec<&str> {
    let mut fields = vec![];
    for i in 0..n {
        let (v, rest) = if let Some(t) = s.strip_prefix('"') {
            t.split_once('"').unwrap()
        } else {
            s.split_at(s.find(',').unwrap_or(s.len()))
        };
        assert!(!v.contains('"'));
        fields.push(v);
        if i + 1 == n {
            assert!(rest.is_empty());
        } else {
            s = rest.strip_prefix(',').unwrap();
        }
    }
    fields
}
fn expand(s: &str, n: usize) -> Map<&str, Vec<&str>> {
    let mut out = Map::new();
    let mut groups = Set::new();
    for l in s.lines().skip(1) {
        let row = csv(l, n);
        assert!(groups.insert(row[3]), "repeated BOM group");
        for r in row[1].split(',') {
            assert!(out.insert(r, row.clone()).is_none(), "repeated reference");
        }
    }
    assert_eq!(groups.len(), if n == 5 { 95 } else { 93 });
    out
}

fn main() {
    let (net, attrs, compiled, board) = (
        load("default.net"),
        load("attributes.tsv"),
        load("default.csv"),
        load("controller.kicad_pcb"),
    );
    let (bom, req, cpl) = (
        load("r8/REVIEW-bom.csv"),
        load("requirements.tsv"),
        load("r8/REVIEW-cpl.csv"),
    );
    let mut csv_parts = expand(&compiled, 5);
    let mut quote = expand(&bom, 4);
    let mut placed = Set::new();
    for row in cpl.lines().skip(1) {
        assert!(placed.insert(csv(row, 6)[0]));
    }
    assert_eq!(placed.len(), 343);
    let mut by_addr = Map::new();
    for l in attrs.lines() {
        let a: Vec<_> = l.split('\t').collect();
        assert_eq!(a.len(), 6);
        assert!(by_addr.insert(a[0], a).is_none(), "duplicate address");
    }
    let mut requirements = Map::new();
    for item in rows(&req).filter(|r| r[0] == "r8") {
        for r in item[5].split(',') {
            assert!(requirements.insert(r, item.clone()).is_none());
        }
    }
    let mut catalog = Map::new();
    for e in rows(include_str!("../lotcheck/daily.tsv"))
        .chain(rows(include_str!("../lotcheck/live.tsv")))
    {
        if e[0] != e[1] || e[2] == "-" {
            continue;
        }
        if let Some(prior) = catalog.insert(e[1], (e[2], e[3], e[4])) {
            assert_eq!(prior, (e[2], e[3], e[4]), "catalog snapshots disagree");
        }
    }
    let header = rows(include_str!("../j16regen/header.tsv")).next().unwrap();
    assert_eq!((header[0], header[8]), ("J16", "HOLD"));
    let mut pcb = Map::new();
    for f in board.split("\n\t(footprint \"").skip(1) {
        let r = field(f, "(property \"Reference\" \"");
        let path = field(f, "(property \"SourceInstance\" \"");
        assert!(pcb
            .insert(r, (path, f.split_once('"').unwrap().0))
            .is_none());
    }
    assert_eq!(pcb.len(), 347);
    let mut output = Map::new();
    let mut aliases: Map<_, Vec<_>> = Map::new();
    let mut by_fp = Map::new();
    let mut wrong = Map::new();
    let mut codes = Set::new();
    let mut makers = Map::new();
    let mut spellings = 0;
    for item in net.split("\n    (comp (ref \"").skip(1) {
        let r = item.split_once('"').unwrap().0;
        let addr = field(item, "(sheetpath (names \"");
        let path = addr.strip_prefix(PREFIX).unwrap();
        let fp = field(item, "(footprint \"");
        let alias = field(item, "(libsource (lib \"lib\") (part \"");
        let a = by_addr.remove(addr).expect("missing resolved address");
        let (mpn, maker) = (a[1], a[3]);
        assert!(a[4] == "-" || a[4] == r, "designator mismatch {r}");
        assert_eq!(fp, a[2], "resolved footprint {r}");
        let c = csv_parts.remove(r).expect("missing compiler CSV ref");
        assert_eq!((c[0], c[2], c[3]), (mpn, fp, mpn), "compiler CSV {r}");
        if let Some(first) = by_fp.insert(fp, alias) {
            assert_eq!(first, alias, "nonuniform libsource");
        }
        if alias != mpn {
            aliases.entry((fp, alias, mpn)).or_default().push(r);
            *wrong.entry(&r[..1]).or_insert(0) += 1;
        }
        if r != "J16" {
            assert_eq!(
                pcb.remove(r),
                Some((path, fp)),
                "archived board instance {r}"
            );
        }
        let (state, code, model, package, review_maker) = match r {
            "J11" => {
                assert_eq!(
                    (path, mpn, maker),
                    ("j_dbg", "TC2050-IDC-NL-LAND", "board copper (no part)")
                );
                ("BOARD_ONLY", "-", "-", "-", "-")
            }
            "J16" => {
                assert_eq!(
                    (path, mpn, maker, fp),
                    ("j_feedback", header[2], header[1], header[4])
                );
                let (model, mfr, package) = catalog[header[3]];
                assert_eq!((model, mfr, package), (mpn, maker, "SMD,P=1.25mm"));
                ("TRIAL_HOLD", header[3], model, package, mfr)
            }
            _ => {
                let q = quote.remove(r).expect("missing RFQ reference");
                let t = requirements.remove(r).unwrap();
                assert!(placed.remove(r), "missing placement {r}");
                assert_eq!((q[0], q[1], q[3]), (t[4], t[5], t[1]), "RFQ group {r}");
                assert_eq!(mpn, t[3], "RFQ drawing {r}");
                assert_eq!(catalog[q[3]], (q[0], t[2], q[2]), "model/maker/package {r}");
                spellings += usize::from(q[0] != mpn);
                ("RFQ_HOLD", q[3], q[0], q[2], t[2])
            }
        };
        if state != "BOARD_ONLY" {
            codes.insert(code);
        }
        let check = match (maker, review_maker) {
            (_, "-") => "BOARD_ONLY",
            ("-", _) => "RFQ_ONLY",
            (x, y) if x == y => "EXACT",
            ("Molex", "MOLEX")
            | ("MDD", "MDD(Microdiode Semiconductor)")
            | (
                "Jiangsu Changjing Electronics",
                "Jiangsu Changjing Electronics Technology Co., Ltd.",
            )
            | ("Analog Devices", "Analog Devices Inc./Maxim Integrated")
            | ("JST Sales America Inc.", "JST")
            | ("Microchip", "Microchip Tech") => "NAME_DIFF",
            ("Texas Instruments", "Nexperia") => {
                assert_eq!(
                    (r, mpn, code, a[5]),
                    (
                        "U22",
                        "74HC30PW,118",
                        "C546857",
                        "https://www.ti.com/lit/ds/symlink/cd74hc30.pdf"
                    )
                );
                "MAKER_CONFLICT"
            }
            _ => panic!("unreviewed maker mismatch {r}"),
        };
        *makers.entry(check).or_insert(0) += 1;
        let record = [
            r,
            state,
            addr,
            mpn,
            code,
            model,
            package,
            fp,
            review_maker,
            maker,
            check,
        ]
        .join("\t");
        assert!(output.insert(r, record).is_none());
    }
    assert!(
        csv_parts.is_empty()
            && quote.is_empty()
            && placed.is_empty()
            && requirements.is_empty()
            && by_addr.is_empty()
    );
    assert_eq!((output.len(), codes.len(), spellings), (345, 94, 8));
    assert_eq!(pcb.len(), 3);
    for i in 1..=3 {
        let r = format!("FID{i}");
        let (path, fp) = pcb[r.as_str()];
        assert_eq!(path, format!("board.fiducial{i}"));
        assert_eq!(fp, "Fiducial:Fiducial_1mm_Mask2mm");
        let key = pcb.get_key_value(r.as_str()).unwrap().0;
        output.insert(
            key,
            [
                key,
                "BOARD_ONLY",
                "-",
                "-",
                "-",
                "-",
                "-",
                fp,
                "-",
                "-",
                "BOARD_ONLY",
            ]
            .join("\t"),
        );
    }
    assert_eq!(
        wrong,
        Map::from([("C", 99), ("D", 7), ("Q", 1), ("R", 139), ("U", 26)])
    );
    assert_eq!(by_fp.len(), 38);
    assert_eq!(aliases.len(), 57);
    assert_eq!(aliases.keys().map(|x| x.0).collect::<Set<_>>().len(), 10);
    assert_eq!(makers.get("MAKER_CONFLICT"), Some(&1));
    let mut report =
        "footprint\tlibsource_diagnostic_only\tresolved_mpn\tcount\treferences\n".to_string();
    for ((fp, alias, mpn), mut refs) in aliases {
        refs.sort_unstable();
        report.push_str(&format!(
            "{fp}\t{alias}\t{mpn}\t{}\t{}\n",
            refs.len(),
            refs.join(",")
        ));
    }
    fs::write("aliases.tsv", report).unwrap();
    let mut parts="reference\tstatus\tcompiler_address\tdrawing_mpn\tcatalog_code\tcatalog_model\tcatalog_package\tkicad_footprint\treview_maker\tcompiler_maker\tmaker_check\n".to_string();
    for row in output.values() {
        parts.push_str(row);
        parts.push('\n');
    }
    fs::write("mapping.tsv", parts).unwrap();
    println!("U562 identified 272 libsource mismatches at 345 references, covering 57 MPNs and ten footprints.");
    println!("U563 matched 343 RFQ references, one trial header and four board-only features. Manufacturer checks for compiled parts {makers:?}.");
}
