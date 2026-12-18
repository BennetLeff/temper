// Deliberately restricted to the pinned CSV and KiCad 10.0.4 formats.
use std::{
    collections::{BTreeMap as Map, BTreeSet as Set},
    fs,
};
const DIFF: &str = include_str!("differences.tsv");
fn rows(s: &str) -> impl Iterator<Item = Vec<&str>> {
    s.lines().skip(1).map(|line| line.split('\t').collect())
}
fn read(path: &str) -> String {
    fs::read_to_string(path).unwrap()
}
fn csv(mut s: &str, n: usize) -> Vec<&str> {
    let mut out = vec![];
    for i in 0..n {
        let (v, rest) = if let Some(q) = s.strip_prefix('"') {
            q.split_once('"').unwrap()
        } else {
            s.split_at(s.find(',').unwrap_or(s.len()))
        };
        assert!(!v.contains('"'));
        out.push(v);
        if i + 1 == n {
            assert_eq!(rest, "")
        } else {
            s = rest.strip_prefix(',').unwrap();
        }
    }
    out
}
fn bom(s: &str, columns: usize) -> Map<&str, Vec<&str>> {
    let mut lines = Map::new();
    let mut codes = Set::new();
    for line in s.lines().skip(1) {
        let f = csv(line, columns);
        assert!(codes.insert(f[3]));
        if columns > 4 {
            assert_eq!(f[0], f[4]);
        }
        for r in f[1].split(',') {
            assert!(lines.insert(r, f.clone()).is_none());
        }
    }
    assert_eq!((codes.len(), lines.len()), (93, 343));
    lines
}
fn property<'a>(block: &'a str, key: &str) -> &'a str {
    let prefix = format!("(property \"{key}\" \"");
    let mut fields = block.match_indices(&prefix);
    let (i, _) = fields.next().unwrap();
    assert!(fields.next().is_none());
    block[i + prefix.len()..].split_once('"').unwrap().0
}
fn verify(stage: &str) {
    let native = read("export.csv");
    let review = read("REVIEW-bom.csv");
    let quote = read("r8/REVIEW-bom.csv");
    let (native, review, quote) = (bom(&native, 7), bom(&review, 6), bom(&quote, 4));
    let req = read("requirements.tsv");
    let placement = read("r8/REVIEW-cpl.csv");
    let mut placed = Set::new();
    for line in placement.lines().skip(1) {
        let f = csv(line, 6);
        assert_eq!((f[3], f[5]), ("Top", review[f[0]][5]));
        assert!(placed.insert(f[0]));
    }
    assert_eq!(placed.len(), 343);
    let mut exceptions = Map::new();
    for f in rows(DIFF) {
        for r in f[0].split(',') {
            assert!(exceptions.insert(r, f.clone()).is_none());
        }
    }
    let mut expected = Map::new();
    let mut counts = [0; 3];
    for item in rows(&req).filter(|f| f[0] == "r8") {
        for r in item[5].split(',') {
            let (a, b, q) = (&native[r], &review[r], &quote[r]);
            assert!(placed.remove(r));
            assert_eq!((a[2], a[5]), (b[2], b[5]));
            assert_eq!((q[0], q[1], q[3]), (item[4], item[5], item[1]));
            let drawing = item[3];
            let delta = [a[0], a[3], b[0], b[3], drawing, q[3], q[0]];
            if let Some(rule) = exceptions.remove(r) {
                assert_eq!(rule[0], q[1]);
                assert_eq!(rule[1..], delta, "{r}");
            } else {
                assert_eq!(
                    delta,
                    [drawing, q[3], drawing, q[3], drawing, q[3], drawing],
                    "{r}"
                );
            }
            counts[0] += usize::from(a[0] != b[0]);
            counts[1] += usize::from(b[0] != drawing);
            counts[2] += usize::from(drawing != q[0]);
            let mpn = if stage == "all" || (stage == "u21" && r == "U21") {
                drawing
            } else {
                a[0]
            };
            assert!(expected.insert(r, (mpn, b[2])).is_none());
        }
    }
    assert!(placed.is_empty() && exceptions.is_empty());
    assert_eq!(counts, [21, 4, 8]);
    let pcb = read(&format!("{stage}/controller.kicad_pcb"));
    let mut parts = Map::new();
    let mut bare = Set::new();
    for fp in pcb.split("\n\t(footprint \"").skip(1) {
        let r = property(fp, "Reference");
        if !expected.contains_key(r) {
            assert!(bare.insert(r));
            continue;
        }
        let (mpn, pkg) = expected[r];
        let id = fp.split_once('"').unwrap().0;
        assert_eq!(id.split_once(':').unwrap().1, pkg, "{r}");
        assert_eq!(
            (property(fp, "MPN"), property(fp, "Value")),
            (mpn, mpn),
            "{r}"
        );
        assert!(parts
            .insert(r, (id, property(fp, "SourceInstance")))
            .is_none());
    }
    assert_eq!(bare, Set::from(["FID1", "FID2", "FID3", "J11"]));
    assert_eq!(parts.len(), 343);
    let fields = read(&format!("{stage}/fields.txt"));
    for line in fields.lines().skip(1) {
        let f: Vec<_> = line.split('|').collect();
        let r = f[0];
        let (id, source) = parts.remove(r).unwrap();
        let (mpn, _) = expected[r];
        assert_eq!(f, [r, mpn, mpn, id, source], "{r}");
    }
    assert!(parts.is_empty());
    let positions = read(&format!("{stage}/pos.csv"));
    let mut baseline_positions = read("base/pos.csv");
    for d in overrides(stage) {
        baseline_positions =
            baseline_positions.replace(&format!("\"{}\"", d[1]), &format!("\"{}\"", d[5]));
    }
    assert!(
        positions == baseline_positions,
        "native positions changed in {stage}"
    );
    for line in positions.lines().skip(1) {
        let f = csv(line, 7);
        let (mpn, pkg) = expected.remove(f[0]).unwrap();
        assert_eq!((f[1], f[2], f[6]), (mpn, pkg, "top"), "{}", f[0]);
    }
    assert!(expected.is_empty());
    let net = read(&format!("{stage}/net.xml"));
    let nets = net.split_once("<nets>").unwrap().1;
    assert_eq!(nets.matches("<net ").count(), 240);
    assert_eq!(nets.matches("<node ").count(), 1061);
    let mut pins = Map::new();
    for n in nets.split("<net ").skip(1) {
        let name = n
            .split_once("name=\"")
            .unwrap()
            .1
            .split('"')
            .next()
            .unwrap();
        for p in n.split("<node ref=\"U21\" pin=\"").skip(1) {
            assert!(pins.insert(p.split('"').next().unwrap(), name).is_none());
        }
    }
    assert_eq!(
        pins,
        Map::from([
            ("1", "wdt_good"),
            ("2", "selv_gnd"),
            ("3", "v3v3"),
            ("4", "IL_WDI"),
            ("5", "v3v3")
        ])
    );
    let ipc = read(&format!("{stage}/pins.net"));
    assert_eq!(ipc.lines().count(), 2399);
    assert!(ipc == read("base/pins.net"), "IPC-D-356 drift in {stage}");
    let base = read("base/net.xml");
    assert!(
        base.split_once("<nets>").unwrap().1 == nets,
        "XML nets changed in {stage}"
    );
    // Exclude the design header with its variable path and date. Compare from <components>.
    let mut xml = base.split_once("<components>").unwrap().1.to_owned();
    for d in overrides(stage) {
        assert_eq!(xml.matches(d[1]).count(), 4 * d[0].split(',').count());
        xml = xml.replace(d[1], d[5]);
    }
    assert!(
        net.split_once("<components>").unwrap().1 == xml,
        "unexpected XML metadata in {stage}"
    );
    println!("{stage}: 343 fitted references, 93 codes, 240 nets, 1061 schematic nodes");
}

// Each old part string is unique to one row of the exception ledger.
// Restrict replacements to full quoted property values and verify cardinality.
fn overrides(stage: &str) -> impl Iterator<Item = Vec<&'static str>> + '_ {
    rows(DIFF)
        .filter(move |f| f[1] != f[5] && (stage == "all" || (stage == "u21" && f[0] == "U21")))
}
fn trial(stage: &str, prepare: bool) {
    for (ext, values) in [("pcb", 1), ("sch", 2)] {
        let file = format!("controller.kicad_{ext}");
        let mut data = read(&format!("base/{file}"));
        for f in overrides(stage) {
            let refs = f[0].split(',').count();
            for (key, count) in [("Value", values), ("MPN", 1)] {
                let field = |v: &str| format!("(property \"{key}\" \"{v}\"");
                let old = field(f[1]);
                assert_eq!(data.matches(&old).count(), refs * count);
                data = data.replace(&old, &field(f[5]));
            }
            assert!(!data.contains(f[1]));
        }
        let path = format!("{stage}/{file}");
        if prepare {
            assert!(!std::path::Path::new(&path).exists());
            fs::write(path, data).unwrap();
        } else {
            assert!(data == read(&path), "unexpected edit {path}");
        }
    }
}
fn main() {
    verify("base");
    match std::env::args().nth(1).as_deref() {
        Some("prepare") => {
            for stage in ["u21", "all"] {
                trial(stage, true);
            }
        }
        Some("verify") => {
            for stage in ["u21", "all"] {
                trial(stage, false);
                verify(stage);
            }
        }
        _ => panic!("expected prepare or verify"),
    }
}
