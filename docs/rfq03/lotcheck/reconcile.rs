// One observation per code. Never pool distributor, carrier or search results.
use std::{collections::BTreeMap, fs};
fn rows(text: &str, n: usize) -> impl Iterator<Item = Vec<&str>> {
    text.lines().skip(1).map(move |s| {
        let r: Vec<_> = s.split('\t').collect();
        assert_eq!(r.len(), n);
        r
    })
}
fn qty(v: &str) -> i64 {
    v.parse::<u32>().unwrap().into()
}
fn main() {
    let catalog: BTreeMap<_, _> = rows(include_str!("../panel/stock.tsv"), 7)
        .map(|r| (r[0], r))
        .collect();
    let mut demand = BTreeMap::<_, (i64, i64)>::new();
    for r in rows(include_str!("../parts/requirements.tsv"), 17) {
        let entry = demand.entry(r[1]).or_default();
        assert_eq!(r[4], catalog[r[1]][1]);
        assert_eq!(qty(r[7]), qty(r[8]) + qty(r[9]));
        entry.0 += qty(r[7]);
        for (count, extra) in [(8, 10), (9, 11)] {
            if qty(r[count]) > 0 {
                assert_eq!(r[extra], "?");
                entry.1 += 1;
            } else {
                assert_eq!(r[extra], "-");
            }
        }
    }
    let batch = fs::read_to_string("daily.tsv").unwrap();
    let recent = fs::read_to_string("live.tsv").unwrap();
    let mut daily = BTreeMap::new();
    let mut live = BTreeMap::new();
    for r in rows(&batch, 7) {
        assert_eq!(r[0], r[1]);
        assert_eq!(r[6], "2026-12-18T12:03:15Z");
        if r[0] == "C702191" {
            assert_eq!(&r[2..6], ["-"; 4]);
        } else {
            assert_eq!(&r[2..5], &catalog[r[0]][1..4]);
        }
        assert!(daily.insert(r[0], r).is_none());
    }
    for r in rows(&recent, 9) {
        assert_eq!(&r[6..8], ["JLCPCB", "live_lookup"]);
        assert!(r[8].starts_with("2026-12-18T14:4") && r[8].ends_with("+00:00"));
        assert!(live.insert((r[0], r[1]), r).is_none());
    }
    for code in ["C495329", "C702191", "C1509297", "C43695307"] {
        let exact = live[&(code, code)][2];
        let query = if code == "C43695307" {
            "TPS3823A-33DBVR"
        } else {
            exact
        };
        let by_model = live.remove(&(query, code)).unwrap();
        assert_eq!(&by_model[1..6], &live[&(code, code)][1..6]);
    }
    let alt = live.remove(&("C43695307", "C43695307")).unwrap();
    assert_eq!(
        &alt[2..6],
        ["TPS3823A-33DBVRG4", "Texas Instruments", "-", "0"]
    );
    for r in
        rows(include_str!("../j4source/sourcing.tsv"), 7).filter(|r| r[3] == "JST" && r[1] == "JLC")
    {
        let x = live.remove(&(r[2], r[2])).unwrap();
        assert_eq!((x[2], x[3]), (r[4], r[3]));
        match r[0] {
            "housing" => assert_eq!(qty(x[5]), 0),
            "terminal" => assert!(qty(x[5]) >= 6),
            "J16" => assert!(qty(x[5]) >= 3),
            _ => panic!(),
        }
    }
    assert_eq!((demand.len(), daily.len(), live.len()), (110, 110, 16));
    let mut totals = (0, 0, 0, 0, 0);
    let mut out = Vec::new();
    for r in rows(include_str!("../stockroute/balances.tsv"), 10) {
        let code = r[0];
        let (need, faces) = demand.remove(code).unwrap();
        assert_eq!(need, qty(r[4]));
        let d = daily.remove(code).unwrap();
        let (stock, source, stamp) = if d[5] == "-" || qty(d[5]) - need <= 500 {
            let x = live.remove(&(code, code)).unwrap();
            assert_eq!(&x[2..5], &catalog[code][1..4]);
            totals.2 += need;
            (qty(x[5]), "live", x[8])
        } else {
            (qty(d[5]), "daily", d[6])
        };
        let balance = stock - need;
        totals.0 += need;
        totals.1 += faces;
        if balance < 0 {
            totals.3 += 1;
            totals.4 -= balance;
            assert_eq!(code, "C702191");
        }
        let allowance = if balance < 0 { -1 } else { balance / faces };
        let label = if allowance < 0 {
            "short".to_string()
        } else {
            allowance.to_string()
        };
        out.push((
            allowance,
            code,
            format!(
                "{code}\t{}\t{}\t{need}\t{faces}\t{stock}\t{balance}\t{label}\t{source}\t{stamp}",
                r[1], r[3]
            ),
        ));
    }
    assert!(daily.is_empty() && live.is_empty() && demand.is_empty());
    assert_eq!(totals, (1147, 124, 71, 1, 3));
    out.sort();
    let first: Vec<_> = out.iter().take(4).map(|v| (v.0, v.1)).collect();
    assert_eq!(
        first,
        [
            (-1, "C702191"),
            (15, "C2877606"),
            (16, "C1850327"),
            (29, "C495329")
        ]
    );
    let offers = fs::read_to_string("distributors.tsv").unwrap();
    let mut vendors = BTreeMap::new();
    for r in rows(&offers, 8) {
        assert_eq!(r[2], "Texas Instruments");
        assert_eq!(r[6], "1");
        assert_eq!(r[7], "2026-12-18T14:42:11+00:00");
        assert!(vendors
            .insert(r[1], (r[0], r[3], r[4], qty(r[5])))
            .is_none());
    }
    assert_eq!(vendors.len(), 3);
    assert_eq!(
        vendors["296-37124-1-ND"],
        ("digikey", "TPS3823A-33DBVR", "Cut Tape (CT)", 0)
    );
    assert_eq!(
        vendors["595-TPS3823A-33DBVR"],
        ("mouser", "TPS3823A-33DBVR", "MouseReel", 0)
    );
    assert_eq!(
        vendors["595-PS3823A-33DBVRG4"],
        ("mouser", alt[2], "Cut Tape", 1140)
    );
    println!("Code\tLocations\tModel\tFitted\tLoads\tStock\tBalance\tMax_equal_extra_per_load\tSource\tObserved_UTC");
    for (_, _, line) in out {
        println!("{line}");
    }
}
