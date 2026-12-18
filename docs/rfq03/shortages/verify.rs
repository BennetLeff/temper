// Fixed-format replay for the pinned quote and controller. No general CAM parser.
use std::{collections::BTreeSet, fs};
fn read(path: &str) -> String {
    fs::read_to_string(path).unwrap()
}
fn rows(s: &str) -> impl Iterator<Item = Vec<&str>> {
    s.lines().skip(1).map(|l| l.split('\t').collect())
}
fn once(s: &str, row: &str) {
    assert_eq!(s.lines().filter(|&l| l == row).count(), 1, "{row}");
}
fn nm(s: &str) -> i32 {
    (s.parse::<f64>().unwrap() * 1e6).round() as i32
}

fn main() {
    let pcb = read("controller.kicad_pcb");
    let stock = read("distributors.tsv");
    let prior = read("balances.tsv");
    let quote = read("r8/REVIEW-bom.csv");
    let cpl = read("r8/REVIEW-cpl.csv");
    let native = read("REVIEW-bom.csv");
    let copper = read("controller-F_Cu.gtl");
    let paste = read("controller-F_Paste.gtp");
    let mask = read("controller-F_Mask.gts");
    for layer in [&copper, &paste, &mask] {
        once(layer, "%FSLAX46Y46*%");
        once(layer, "%MOMM*%");
    }
    let mut report =
        String::from("Ref\tPin\tFunction\tNet\tX_nm\tY_down_nm\tWidth_nm\tHeight_nm\n");
    for (id, mpn, code, package, footprint, origin) in [
        (
            "U14",
            "AD8436ARQZ-R7",
            "C495329",
            "QSOP-20-150mil",
            "QSOP-20_3.9x8.7mm_P0.635mm",
            "47.000mm,-79.000mm",
        ),
        (
            "U21",
            "TPS3823A-33DBVR",
            "C702191",
            "SOT-23-5",
            "SOT-23-5",
            "48.000mm,-50.500mm",
        ),
    ] {
        let adi = id == "U14";
        once(&quote, &format!("{mpn},{id},{package},{code}"));
        once(&native, &format!("{mpn},{id},{footprint},{code},{mpn},SMD"));
        once(&cpl, &format!("{id},{origin},Top,270,SMD"));
        let b = rows(&prior).find(|v| v[0] == code).unwrap();
        assert_eq!(&b[2..5], [mpn, mpn, "3"]);
        assert_eq!(&b[6..9], ["0", "-3", "live"]);
        let mut vendors = BTreeSet::new();
        for r in rows(&stock).filter(|r| r[1] == mpn) {
            if r[2] == "prefix" {
                assert_eq!((id, r[5]), ("U21", "TPS3823A-33DBVRG4"));
                continue;
            }
            assert_eq!((r[2], r[5]), ("exact", mpn));
            assert!(vendors.insert(r[0]));
            let (maker, sku, pack) = match (adi, r[0]) {
                (true, "digikey") => (
                    "Analog Devices Inc.",
                    "505-AD8436ARQZ-R7CT-ND",
                    "Cut Tape (CT)",
                ),
                (true, "mouser") => ("Analog Devices", "584-AD8436ARQZ-R7", "MouseReel"),
                (false, "digikey") => ("Texas Instruments", "296-37124-1-ND", "Cut Tape (CT)"),
                (false, "mouser") => ("Texas Instruments", "595-TPS3823A-33DBVR", "MouseReel"),
                _ => panic!("unexpected provider"),
            };
            assert_eq!((r[4], r[3], r[6]), (maker, sku, pack));
            let qty = r[7].parse::<u32>().unwrap();
            assert_eq!(r[8], "1");
            println!(
                "{id} {} {} reported {qty}, 3 fitted before loss",
                r[0], r[3]
            );
        }
        assert_eq!(vendors, BTreeSet::from(["digikey", "mouser"]));

        let blocks: Vec<_> = pcb
            .split("\n\t(footprint ")
            .skip(1)
            .map(|v| v.split_once("\n\t)").unwrap().0)
            .filter(|v| v.contains(&format!("(property \"Reference\" \"{id}\"")))
            .collect();
        assert_eq!(blocks.len(), 1);
        let board_mpn = if adi { mpn } else { "TPS3823-33DBVR" };
        for field in ["Value", "MPN"] {
            assert!(blocks[0].contains(&format!("(property \"{field}\" \"{board_mpn}\"")));
        }
        assert!(blocks[0]
            .lines()
            .next()
            .unwrap()
            .ends_with(&format!(":{footprint}\"")));
        // Dimensions below are in integer nanometres, top view with +Y down.
        let (w, h, span, pitch, apertures) = if adi {
            (1625000, 400000, 5275000, 25 * 25400, [68, 57, 71])
        } else {
            (1325000, 600000, 2275000, 950000, [12, 12, 12])
        };
        if !adi {
            // Compare the example pattern, measured radially from package center.
            let ti_span = 2_600_000;
            let ti_width = 1_100_000;
            assert_eq!((ti_span - span) / 2, 162_500);
            assert_eq!((ti_span + ti_width - span - w) / 2, 50_000);
            assert_eq!((ti_span - ti_width - span + w) / 2, 275_000);
        }
        let radius = h / 4;
        let a = format!("{:.6}", (w / 2 - radius) as f64 / 1e6);
        let r = format!("{:.6}", radius as f64 / 1e6);
        for (layer, d) in [&copper, &paste, &mask].into_iter().zip(apertures) {
            once(
                layer,
                &format!("%ADD{d}RoundRect,{r}X-{a}X-{r}X{a}X-{r}X{a}X{r}X-{a}X{r}X0*%"),
            );
        }
        let mut cu = format!("D{}*\n", apertures[0]);
        let mut last_net = "";
        let mut flashes = String::new();
        let contacts = read(if adi { "u14.tsv" } else { "u21.tsv" });
        let functions = if adi {
            "SUM DNC RMS IBUFOUT IBUFIN- IBUFIN+ IBUFGN DNC OGND OUT VEE IGND OBUFIN+ OBUFIN- OBUFOUT OBUFV+ IBUFV+ VCC CCF CAVG"
        } else {
            "RESET_n GND MR_n WDI VDD"
        };
        let names: Vec<_> = functions.split_whitespace().collect();
        assert_eq!(rows(&contacts).count(), names.len());
        for (i, v) in rows(&contacts).enumerate() {
            let pin = i + 1;
            let name = names[i];
            let (net, x, y) = if adi {
                assert_eq!(v[2], pin.to_string());
                assert_eq!(v[3].replace('–', "-"), name);
                (v[4], nm(v[5]), nm(v[6]))
            } else {
                assert_eq!(v[0], pin.to_string());
                (v[1], v[2].parse().unwrap(), v[3].parse().unwrap())
            };
            let left = if adi { 10 } else { 3 };
            let (cx, y0) = if adi {
                (47000000, 76142500)
            } else {
                (48000000, 49550000)
            };
            let dx = if pin <= left { -span / 2 } else { span / 2 };
            let row = if pin <= left {
                i
            } else if adi {
                20 - pin
            } else {
                2 * (5 - pin)
            };
            assert_eq!((x, y), (cx + dx, y0 + row as i32 * pitch));
            let flash = format!("X{x}Y-{y}D03*\n");
            cu.push_str(&format!("%TO.P,{id},{pin}*%\n"));
            // The net attribute persists between consecutive pads sharing a net.
            if net != last_net {
                cu.push_str(&format!("%TO.N,{net}*%\n"));
                last_net = net;
            }
            cu.push_str(&flash);
            flashes.push_str(&flash);
            report.push_str(&format!("{id}\t{pin}\t{name}\t{net}\t{x}\t{y}\t{w}\t{h}\n"));
        }
        assert!(copper.contains(&format!("{cu}%TD*%")));
        for (layer, d) in [(&paste, apertures[1]), (&mask, apertures[2])] {
            assert!(layer.contains(&format!("D{d}*\n%TO.C,{id}*%\n{flashes}%TD*%")));
        }
    }
    for net in ["dnc2", "dnc8"] {
        assert_eq!(pcb.matches(&format!("(net \"{net}\")")).count(), 1);
    }
    fs::write("report.tsv", report).unwrap();
}
