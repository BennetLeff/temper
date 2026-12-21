//! Link the 21 December storefront observations to the held packet.
//! No supplier inventory is pooled. This never writes an order or CPL.
use super::{fs, original, rows, val, Map, Set, Write};

type Table = [Vec<String>];
fn qty(s: &str) -> usize {
    s.parse().unwrap()
}

pub(super) fn verify(bom: &Table, cpl: &Table, pads: &Table) {
    let direct = rows("Direct.tsv");
    let other = rows("OtherSuppliers.tsv");
    let requests = rows("Sourcing-8.csv");
    let mut seen = Set::new();
    let mut direct_count = 0;
    let mut report=String::from("MPN\tRefs\tFive_before_attrition\tJLC_public\tDirect_channel\tDirect_seen\tLCSC_external_only\tFinding\n");
    for r in &requests {
        let mpn = r[1].as_str();
        assert!(seen.insert(mpn));
        let line = bom.iter().find(|a| a[0] == mpn).unwrap();
        assert_eq!((&line[1], &line[3]), (&r[5], &r[2]), "packet line {mpn}");
        let n = line[1].split(',').count();
        let need = n * 5;
        assert_eq!((n, need), (qty(&r[3]), qty(&r[4])), "board count {mpn}");
        let stock = |ch: &str| direct.iter().find(|a| a[0] == ch && a[2] == mpn).unwrap();
        let jlc = if r[2].is_empty() {
            "unassigned"
        } else {
            let j = stock("JLC");
            assert_eq!(j[1], r[2], "JLC code");
            assert!(qty(&j[3]) < need);
            &j[3]
        };
        let seller = stock(&r[6]);
        assert_eq!(seller[1], r[7], "external order code");
        let (external, state) = if qty(&seller[3]) >= need {
            direct_count += 1;
            (
                "-",
                if mpn == "CST3015-100ED" {
                    "CHECK_LOOSE_HANDLING"
                } else {
                    "DIRECT_LEAD"
                },
            )
        } else {
            let retail = stock("LCSC");
            assert_eq!(retail[1], r[2]);
            assert_eq!(qty(&retail[3]), 0, "retail vs third party");
            let listing = other
                .iter()
                .find(|a| a[0] == r[2] && a[1] == mpn)
                .expect("exact external listing");
            assert!(
                qty(&listing[2]) >= need && qty(&listing[6]) <= need,
                "insufficient external tier"
            );
            (listing[2].as_str(), "THIRD_PARTY_UNVERIFIED")
        };
        writeln!(
            report,
            "{mpn}\t{}\t{need}\t{jlc}\t{}\t{}\t{external}\t{state}",
            r[5], r[6], seller[3]
        )
        .unwrap();
    }
    assert_eq!((seen.len(), direct_count), (8, 6), "reassess coverage");
    fs::write("Sourcing.tsv", report).unwrap();

    let buf = bom.iter().find(|a| a[0] == "SN74LVC1G17DBVR").unwrap();
    assert_eq!(buf[3], "C7836", "buffer identity");
    let library = rows("BufferPads.tsv");
    assert_eq!(library.len(), 10);
    let mut sites = Set::new();
    let mut plan=String::from("Ref\tKiCad_deg\tC7836_held_deg\tC2862344_study_deg\tHeld_RMS_mm\tStudy_RMS_mm\tUsing_stale_angle_max_error_mm\n");
    for id in buf[1].split(',') {
        assert!(sites.insert(id));
        let loc = cpl.iter().find(|r| r[0] == id).unwrap();
        assert_eq!(loc[3], "Top");
        let frozen = loc[4].parse::<i32>().unwrap();
        let mut lands = Map::new();
        let mut rotations = Set::new();
        for a in pads.iter().filter(|a| a[0] == id) {
            rotations.insert(a[9].trim_end_matches(".0").parse::<i32>().unwrap());
            assert!(lands
                .insert(
                    a[1].clone(),
                    (val(&a[3]) - val(&loc[1]), val(&a[4]) + val(&loc[2]))
                )
                .is_none());
        }
        assert_eq!((lands.len(), rotations.len()), (5, 1));
        let angle = *rotations.first().unwrap();
        let fit = |code: &str, mpn: &str, delta: i32| {
            let mut records = Map::new();
            for p in library.iter().filter(|p| p[0] == code) {
                assert_eq!(
                    (&*p[1], &*p[2]),
                    (mpn, "Texas Instruments"),
                    "buffer maker or MPN"
                );
                assert_eq!(
                    p[5].replace('.', ""),
                    ["NC", "A", "GND", "Y", "VCC"][qty(&p[4]) - 1],
                    "buffer function"
                );
                assert!(records
                    .insert(p[4].clone(), (val(&p[6]), val(&p[7])))
                    .is_none());
            }
            let (best, rms, _, _) = original::score(&lands, &records);
            assert_eq!(
                best,
                (angle + delta).rem_euclid(360),
                "buffer library rotation {code}"
            );
            let mut worst = 0.0f64;
            for (pin, (x, y)) in records {
                let (a, b) = lands[&pin];
                let (u, v) = original::turn((x, y), best);
                assert!((u - a).hypot(v - b) < 0.17, "pad {id}.{pin}");
                let (old_x, old_y) = original::turn((x, y), frozen);
                worst = worst.max((old_x - a).hypot(old_y - b));
            }
            (best, rms, worst)
        };
        let (old, baseline, _) = fit("C7836", "SN74LVC1G17DBVR", 180);
        assert_eq!(old, frozen, "held buffer angle {id}");
        let (new, alternate, miss) = fit("C2862344", "SN74LVC1G17DBVT", 270);
        writeln!(
            plan,
            "{id}\t{angle}\t{old}\t{new}\t{baseline:.5}\t{alternate:.5}\t{miss:.5}"
        )
        .unwrap();
    }
    assert_eq!(sites.len(), 11);
    fs::write("Buffers.tsv", plan).unwrap();
}
