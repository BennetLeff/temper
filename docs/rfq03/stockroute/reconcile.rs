// Reconcile retained observations against the independently re-extracted RFQ.
// An alternate carrier can be a review lead, never extra exact-code stock.
use std::{collections::BTreeMap, fs};

fn rows(text: &str, width: usize) -> Vec<Vec<&str>> {
    text.lines()
        .skip(1)
        .map(|line| {
            let row: Vec<_> = line.split('\t').collect();
            assert_eq!(row.len(), width);
            row
        })
        .collect()
}
fn qty(s: &str) -> u32 {
    s.parse().unwrap()
}
fn main() {
    const BASE: &str = "TPS3823A-33DBVR";
    const G4: &str = "TPS3823A-33DBVRG4";
    const ALT: &str = "C43695307";
    let balances = rows(include_str!("../availability/balances.tsv"), 9);
    let old = rows(include_str!("../availability/lookups.tsv"), 9);
    let daily = rows(include_str!("../availability/daily.tsv"), 12);
    let text = fs::read_to_string("lookups.tsv").unwrap();
    let mut fresh = BTreeMap::new();
    for r in rows(&text, 9) {
        assert_eq!(&r[6..8], ["JLCPCB", "live_lookup"]);
        assert!(r[8].starts_with("2026-12-18T03:3") && r[8].ends_with("+00:00"));
        assert!(fresh.insert((r[0], r[1]), r).is_none());
    }
    let leads = fs::read_to_string("distributors.tsv").unwrap();
    let mut vendors = BTreeMap::new();
    for v in rows(&leads, 11) {
        assert_eq!(v[1], v[5]);
        assert_eq!(v[2], "exact");
        assert_eq!(v[8], "1");
        let (date, url) = match v[0] {
            "digikey" => ("2026-12-17T15:37:", "https://www.digikey.com/"),
            "mouser" => ("2026-12-16T01:42:", "https://www.mouser.ca/"),
            _ => panic!("other supplier"),
        };
        assert!(v[9].starts_with(date) && v[10].starts_with(url) && v[10].contains(v[5]));
        assert!(vendors.insert((v[0], v[5]), v).is_none());
    }
    // A base MPN search also returns a prefix hit. Isolate that row.
    let alt = fresh.remove(&(ALT, ALT)).unwrap();
    assert_eq!(&alt[2..6], [G4, "Texas Instruments", "-", "0"]);
    assert_eq!(&fresh.remove(&(BASE, ALT)).unwrap()[1..6], &alt[1..6]);
    assert_eq!(balances.len(), 110);
    assert!(balances
        .windows(2)
        .all(|w| w[0][7].parse::<i32>().unwrap() <= w[1][7].parse::<i32>().unwrap()));
    let mut counts = [0_u32; 3]; // fresh, retained live, retained daily
    let mut unmet = BTreeMap::new();
    let mut total = 0;
    println!(
        "Code\tLocations\tDrawing\tModel\tFitted\tEarlier\tStock\tShort\tMethod\tObserved_UTC"
    );
    for (i, b) in balances.iter().enumerate() {
        let code = b[0];
        let live = b[8] == "live";
        let prev = if live { &old } else { &daily }
            .iter()
            .find(|r| r[0] == code && r[1] == code)
            .unwrap();
        assert_eq!(prev[2], b[3]);
        assert_eq!(prev[5], b[6]);
        let (stock, method, date) = if i < 20 {
            let l = fresh.remove(&(code, code)).unwrap();
            assert_eq!(&l[1..5], &prev[1..5]);
            counts[0] += 1;
            (qty(l[5]), "new live", l[8])
        } else if live {
            counts[1] += 1;
            (qty(b[6]), "prior live", prev[8])
        } else {
            counts[2] += 1;
            (qty(b[6]), "prior daily", prev[7])
        };
        let needed = qty(b[4]);
        total += needed;
        let short = needed.saturating_sub(stock);
        if short > 0 {
            let m = fresh.remove(&(b[3], code)).unwrap();
            assert_eq!(&m[1..5], &prev[1..5]);
            assert_eq!(qty(m[5]), stock);
            assert!(unmet.insert(b[3], (code, short, needed)).is_none());
        }
        println!(
            "{}\t{}\t{stock}\t{short}\t{method}\t{date}",
            b[..5].join("\t"),
            b[6]
        );
    }
    assert_eq!(counts, [20, 8, 82]);
    assert_eq!(total, 1147);
    assert!(fresh.is_empty());
    assert_eq!(unmet.len(), 3);
    let mut out=String::from("Code\tJLC_short\tFull_lot_before_loss\tRequired\tRoute\tOffered\tSupplier\tSKU\tPresentation\tObserved\tObserved_UTC\tDisposition\n");
    for (want, code, maker, source, offer, sku) in [
        (
            "AD8436ARQZ-R7",
            "C495329",
            "Analog Devices Inc.",
            "digikey",
            "AD8436ARQZ-R7",
            "505-AD8436ARQZ-R7CT-ND",
        ),
        (
            BASE,
            "C702191",
            "Texas Instruments",
            "mouser",
            G4,
            "595-PS3823A-33DBVRG4",
        ),
        (
            "TPS389001DSER",
            "C1509297",
            "Texas Instruments",
            "mouser",
            "TPS389001DSER",
            "595-TPS389001DSER",
        ),
    ] {
        let (c, short, lot) = unmet.remove(want).unwrap();
        assert_eq!(c, code);
        let v = vendors.remove(&(source, offer)).unwrap();
        assert_eq!((v[3], v[4]), (sku, maker));
        let route = if want == offer {
            "exact"
        } else {
            assert_eq!((want, offer), (BASE, G4));
            "carrier review"
        };
        assert!(qty(v[7]) >= lot);
        out.push_str(&format!(
            "{c}\t{short}\t{lot}\t{want}\t{route}\t{offer}\t{source}\t{sku}\t{}\t{}\t{}\tHOLD\n",
            v[6], v[7], v[9]
        ));
    }
    for k in [
        ("mouser", BASE),
        ("digikey", BASE),
        ("mouser", "AD8436ARQZ-R7"),
    ] {
        assert_eq!(vendors.remove(&k).unwrap()[7], "0");
    }
    assert!(vendors.is_empty() && unmet.is_empty());
    fs::write("routes.tsv", out).unwrap();
}
