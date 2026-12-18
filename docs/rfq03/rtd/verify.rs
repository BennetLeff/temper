//! Compare canonical track inventories, exported drill centers and SMD
//! contacts. This never consults the editor's UUIDs or its in-memory board.
use std::{collections::BTreeSet, fs};

fn inventory(path: &str, count: usize) -> BTreeSet<String> {
    let rows = fs::read_to_string(path).unwrap();
    let out: BTreeSet<_> = rows.lines().map(str::to_owned).collect();
    assert_eq!(rows.lines().count(), count, "{path}");
    assert_eq!(out.len(), count, "duplicates in {path}");
    out
}

fn change(set: &mut BTreeSet<String>, from: &str, to: String) {
    assert!(set.remove(from), "missing {from}");
    assert!(set.insert(to), "destination occupied");
}

fn main() {
    let mut wires = inventory("../j7/balanced/geometry.tsv", 7022);
    let mut holes = inventory("../j7/post/trial.nm", 2337);
    let mut drill = inventory("../j7/post/export.nm", 1328);
    let mut contacts = inventory("../j7/post/trial.native", 197);
    let mut counts = [0; 3];
    for line in include_str!("edits.tsv").lines().skip(1) {
        let fields: Vec<_> = line.split('\t').collect();
        let [op, net, layer, x, y, u, v] = fields[..] else {
            panic!("{line}")
        };
        assert!(matches!(
            net,
            "RTD_SCK" | "RTD_SDO" | "CT_RMS_ADC" | "rtd_force_n"
        ));
        let wire = format!("{net}\t{layer}\t{x}\t{y}\t{u}\t{v}\t150000\t0\t0");
        match op {
            "-" => {
                assert!(wires.remove(&wire));
                counts[0] += 1;
            }
            "+" => {
                assert!(wires.insert(wire));
                counts[1] += 1;
            }
            "move" => {
                assert_eq!(layer, "via");
                let via =
                    |a: &str, b: &str| format!("{net}\tvia\t{a}\t{b}\t{a}\t{b}\t600000\t300000\t0");
                change(&mut wires, &via(x, y), via(u, v));
                change(
                    &mut holes,
                    &format!("hole\t{net}\t{x}\t{y}"),
                    format!("hole\t{net}\t{u}\t{v}"),
                );
                change(&mut drill, &format!("{x}\t{y}"), format!("{u}\t{v}"));
                if net == "RTD_SDO" {
                    change(
                        &mut contacts,
                        &format!("{x}\t{y}\tF\tU4.20\t1"),
                        format!("{u}\t{v}\tF\tU4.20\t1"),
                    );
                }
                counts[2] += 1;
            }
            _ => panic!("{line}"),
        }
    }
    assert_eq!(counts, [58, 58, 3]);
    assert_eq!(wires, inventory("balanced/geometry.tsv", 7022));
    assert_eq!(holes, inventory("post/trial.nm", 2337));
    assert_eq!(drill, inventory("post/export.nm", 1328));
    assert_eq!(contacts, inventory("post/trial.native", 197));
}
