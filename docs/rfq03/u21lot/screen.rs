// One review load on one continuous strip. No inventory pooling, authorization,
// pricing or implicit assumption about the assembler's required extras.
use std::{collections::BTreeMap as Map, env, fs};

const BASE: &str = "TPS3823A-33DBVR";
const G4: &str = "TPS3823A-33DBVRG4";
const SMALL: &str = "TPS3823A-33DBVT";
const TI: &str = "Texas Instruments";
fn rows(file: &str) -> Vec<Vec<String>> {
    fs::read_to_string(file)
        .unwrap()
        .lines()
        .skip(1)
        .map(|l| l.split('\t').map(str::to_owned).collect())
        .collect()
}
fn unique(file: &str, col: usize, key: &str) -> Vec<String> {
    let mut hits = rows(file).into_iter().filter(|r| r[col] == key);
    let row = hits.next().expect("missing identity");
    assert!(hits.next().is_none(), "duplicate identity");
    row
}
fn main() {
    let m = unique("mapping.tsv", 0, "U21");
    assert_eq!(
        &m[3..10],
        [
            BASE,
            "C702191",
            BASE,
            "SOT-23-5",
            "Package_TO_SOT_SMD:SOT-23-5",
            TI,
            TI
        ],
        "drawing"
    );
    assert_eq!(m[1], "RFQ_HOLD");
    let b = unique("balances.tsv", 0, &m[4]);
    assert_eq!(
        &b[1..8],
        ["r8 U21", BASE, "3", "1", "0", "-3", "short"],
        "load count"
    );
    let fitted = b[3].parse::<u64>().unwrap();
    let q = unique("requirements.tsv", 1, &m[4]);
    assert_eq!(
        &q[0..10],
        ["r8", "C702191", TI, BASE, BASE, "U21", "3", "3", "3", "0"],
        "quote"
    );
    let previous = unique("routes.tsv", 0, &m[4]);
    assert_eq!(
        &previous[1..6],
        ["3", "3", BASE, "carrier review", G4],
        "previous route"
    );

    let names = rows("identity.tsv");
    assert_eq!(names.len(), 5);
    for (i, (id, status, finish, qty, role)) in [
        (BASE, "active", "NiPdAu_or_Sn", "3000", "RFQ"),
        ("TPS3823A-33DBVR.A", "active", "Sn", "3000", "alias_of_DBVR"),
        (G4, "active", "NiPdAu", "3000", "separate_review"),
        (
            "TPS3823A-33DBVRG4.A",
            "active",
            "NiPdAu",
            "3000",
            "alias_of_DBVRG4",
        ),
        (SMALL, "obsolete", "unknown", "250_historical", "exclude"),
    ]
    .into_iter()
    .enumerate()
    {
        assert_eq!(
            names[i],
            ["PYPI", id, status, finish, qty, role],
            "TI identity"
        );
    }
    let tape = rows("tape.tsv");
    assert_eq!(tape.len(), 3);
    for (r, (part, diam, width, pocket)) in tape.iter().zip([
        (BASE, "178.0", "9.0", "3.3"),
        (BASE, "180.0", "8.4", "3.2"),
        (G4, "178.0", "9.0", "3.3"),
    ]) {
        assert_eq!(
            *r,
            [part, "5", "3000", diam, width, pocket, "3.2", "1.4", "4.0", "8.0", "Q3"],
            "carrier geometry"
        );
    }
    let spq = tape[0][2].parse::<u64>().unwrap();
    let pitch_mm = tape[0][8].parse::<f64>().unwrap();
    let mut presentations = Map::new();
    let stock = rows("observations.tsv");
    assert_eq!(stock.len(), 5);
    for (record, (source, sku, mpn, pack, min)) in stock.iter().zip([
        ("JLCPCB", "C702191", BASE, "SOT-23-5", "-"),
        ("DigiKey", "296-37124-6-ND", BASE, "Digi-Reel", "1"),
        ("JLCPCB", "C2066847", SMALL, "SOT-23-5", "-"),
        ("DigiKey", "296-37179-1-ND", SMALL, "Cut Tape (CT)", "1"),
        ("Mouser", "595-TPS3823A-33DBVT", SMALL, "MouseReel", "1"),
    ]) {
        assert_eq!(
            &record[..7],
            [source, sku, mpn, TI, pack, "0", min],
            "supplier route"
        );
        assert!(
            record[7].starts_with("2026-12-18T15:") && record[7] > b[9],
            "stale observation"
        );
        if mpn == BASE {
            assert!(presentations.insert(sku, (source, pack)).is_none());
        }
    }
    let dist = rows("distributors.tsv");
    assert_eq!(dist.len(), 3);
    assert_eq!(previous[11], "HOLD");
    for r in &dist {
        assert_eq!(r[2], TI);
        match r[3].as_str() {
            BASE => {
                assert_eq!(&r[5..7], ["0", "1"]);
                let src = match r[0].as_str() {
                    "digikey" => "DigiKey",
                    "mouser" => "Mouser",
                    _ => panic!("supplier"),
                };
                assert!(presentations.insert(&r[1], (src, &r[4])).is_none());
            }
            G4 => assert_eq!(
                (&r[1], &r[5]),
                (&previous[7], &previous[9]),
                "G4 separately"
            ),
            _ => panic!("unexpected MPN"),
        }
    }
    assert_eq!(presentations.len(), 4);
    assert_eq!(
        presentations["296-37124-1-ND"],
        ("DigiKey", "Cut Tape (CT)")
    );
    let offerings = rows("carriers.tsv");
    assert_eq!(offerings.len(), 2);
    let args: Vec<_> = env::args()
        .skip(1)
        .map(|a| a.parse::<u32>().expect("whole nonnegative units") as u64)
        .collect();
    assert!(
        args.is_empty() || args.len() == 3,
        "supply extras, minimum loaded pockets and minimum leader/trailer mm"
    );
    for (o, (id, inches)) in offerings
        .iter()
        .zip([("296-37124-6-ND", 18), ("595-TPS3823A-33DBVR", 15)])
    {
        assert_eq!(o[1], id, "presentation SKU");
        assert_eq!(
            presentations[id],
            (o[0].as_str(), o[2].as_str()),
            "presentation"
        );
        let tenth_mm = inches * 254;
        assert_eq!(o[3], format!("{:.1}", tenth_mm as f64 / 10.0), "leader");
        assert_eq!(o[4], o[3], "trailer");
        if let [extra, min_loaded, min_end] = args.as_slice() {
            let count = (fitted + extra).max(*min_loaded);
            let span = (count - 1) as f64 * pitch_mm;
            let fit = if count > spq {
                "over_one_reel"
            } else if min_end * 10 > tenth_mm {
                "short_ends"
            } else {
                "dimensions_only"
            };
            println!("{id}\t{count}\t{span:.1}\t{fit}\tHOLD");
        }
    }
    if args.is_empty() {
        println!("U583 separated DBVR, two TI aliases, G4 and obsolete DBVT. One fitted load of {fitted}.");
        println!("U584 checked four exact-code observations and three DBVT observations. No exact on-hand lot verified.");
    }
}
