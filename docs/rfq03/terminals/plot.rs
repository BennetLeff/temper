//! Strict reader for the KiCad 10.0.4 positive, metric X2 subset emitted here.
//! Read the four sensor nets' traces and the ground regions on In1.
use std::{
    collections::{BTreeMap, BTreeSet},
    fs,
    path::Path,
};
type Point = (i64, i64);
fn point(data: &str) -> (Point, &str) {
    let (x, rest) = data.strip_prefix('X').unwrap().split_once('Y').unwrap();
    let (y, action) = rest.split_once('D').unwrap();
    ((x.parse().unwrap(), -y.parse::<i64>().unwrap()), action)
}
fn straight(a: Point, b: Point, c: Point) -> bool {
    (b.0 - a.0) * (c.0 - b.0) + (b.1 - a.1) * (c.1 - b.1) >= 0
}
fn main() {
    let nets = [
        "rtd_force_p",
        "rtd_sense_p_ext",
        "rtd_sense_n_ext",
        "rtd_force_n",
    ];
    let mut reference = BTreeSet::new();
    println!("variant\tlayer\tnet\tstrokes\tlength_mm");
    for folder in ["reference", "minimal", "routes"] {
        let dir = Path::new(folder).join("artwork");
        let mut records = Vec::new();
        let mut regions = Vec::new();
        let mut ends = BTreeMap::<_, Vec<_>>::new();
        let mut counts = BTreeMap::<_, (usize, f64)>::new();
        let mut via_count = 0;
        for (layer, ext, identity) in [
            ("F.Cu", "F_Cu.gtl", "L1,Top"),
            ("In1.Cu", "In1_Cu.g1", "L2,Inr"),
            ("In2.Cu", "In2_Cu.g2", "L3,Inr"),
            ("B.Cu", "B_Cu.gbl", "L6,Bot"),
        ] {
            let text = fs::read_to_string(dir.join(format!("controller-{ext}"))).unwrap();
            let gnd = layer == "In1.Cu";
            for tag in [
                "%TF.GenerationSoftware,KiCad,Pcbnew,10.0.4*%",
                "%FSLAX46Y46*%",
                "%MOMM*%",
                "%TF.FilePolarity,Positive*%",
                "%LPD*%",
                &format!("%TF.FileFunction,Copper,{identity}*%"),
            ] {
                assert!(text.lines().any(|s| s == tag), "missing {tag}");
            }
            assert_eq!(text.lines().last(), Some("M02*"));
            let mut diam = BTreeMap::new();
            let (mut aperture, mut net, mut last, mut region) = ("", "", None, false);
            let mut ring = Vec::new();
            for line in text.lines() {
                assert!(
                    !line.starts_with("%LPC")
                        && !line.starts_with("G02")
                        && !line.starts_with("G03")
                        && !line.starts_with("G91")
                        && !line.starts_with("%SR")
                );
                if let Some(attr) = line.strip_prefix("%TO.N,") {
                    net = attr.strip_suffix("*%").unwrap();
                } else if line == "%TD*%" || line == "%TD.N*%" {
                    net = "";
                } else if let Some(spec) = line.strip_prefix("%ADD") {
                    if let Some((num, d)) = spec.split_once("C,") {
                        let width = d
                            .strip_suffix("*%")
                            .unwrap()
                            .replace('.', "")
                            .parse::<i64>()
                            .unwrap();
                        diam.insert(num, width);
                    }
                } else if line.starts_with('D') {
                    aperture = line[1..].strip_suffix('*').unwrap();
                } else if line == "G36*" {
                    assert!(!region);
                    region = true;
                    if gnd {
                        assert_eq!(net, "selv_gnd");
                    }
                } else if line == "G37*" {
                    assert!(region);
                    if gnd {
                        assert!(ring.len() > 3 && ring.first() == ring.last());
                        regions.push(std::mem::take(&mut ring));
                    }
                    region = false;
                } else if line.starts_with('X') {
                    let (at, action) = point(line);
                    if region && gnd {
                        assert_eq!(action, if ring.is_empty() { "02*" } else { "01*" });
                        ring.push(at);
                    } else if !region && nets.contains(&net) {
                        if gnd && action == "03*" && diam.get(aperture) == Some(&600000) {
                            records.push(format!("via\t{net}\t{}\t{}", at.0, at.1));
                            via_count += 1;
                        }
                        if action == "01*" {
                            assert!(!gnd);
                            let start: Point = last.unwrap();
                            assert_ne!(start, at);
                            let width = diam[aperture];
                            records.push(format!(
                                "{layer}\t{net}\t{width}\t{}\t{}\t{}\t{}",
                                start.0, start.1, at.0, at.1
                            ));
                            let n = nets.iter().position(|s| *s == net).unwrap();
                            ends.entry((layer, n, start)).or_default().push(at);
                            ends.entry((layer, n, at)).or_default().push(start);
                            let item = counts.entry((layer, n)).or_default();
                            item.0 += 1;
                            item.1 +=
                                ((at.0 - start.0) as f64).hypot((at.1 - start.1) as f64) / 1e6;
                        }
                    }
                    last = Some(at);
                } else if region && gnd {
                    assert_eq!(line, "G01*");
                }
            }
            assert!(!region);
        }
        assert_eq!(via_count, 15);
        assert_eq!(regions.len(), if folder == "reference" { 3 } else { 18 });
        for ((layer, n, p), mut others) in ends {
            others.sort();
            if others.len() == 2 && !straight(others[0], p, others[1]) {
                let key = (layer, n, p, others);
                if folder == "reference" {
                    reference.insert(key);
                } else {
                    assert!(reference.contains(&key), "new reversal {key:?}");
                }
            }
        }
        assert_eq!(counts.len(), 12);
        for ((layer, idx), (n, d)) in counts {
            println!("{folder}\t{layer}\t{}\t{n}\t{d:.6}", nets[idx]);
        }
        records.sort();
        fs::write(dir.join("strokes.txt"), records.join("\n") + "\n").unwrap();
        let raw = regions
            .into_iter()
            .map(|r| {
                r.into_iter()
                    .map(|(x, y)| format!("{x},{y}"))
                    .collect::<Vec<_>>()
                    .join(" ")
            })
            .collect::<Vec<_>>()
            .join("\n");
        fs::write(dir.join("rings.txt"), raw + "\n").unwrap();
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn signs() {
        assert_eq!(
            point("X205325000Y-29625000D02*"),
            ((205325000, 29625000), "02*")
        );
    }
    #[test]
    fn reject_previous_detour() {
        assert!(!straight((210100, 41000), (207050, 38240), (208800, 39530)));
        assert!(straight((210100, 41000), (208800, 39530), (207050, 38310)));
    }
}
