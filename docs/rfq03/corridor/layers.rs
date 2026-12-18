// Compiled with the same interval and capsule operations as sweep.rs.
// These are projected distances only. No stack height or noise model.
fn main() {
    let data = fs::read_to_string("analog.txt").unwrap();
    let analog: BTreeSet<_> = data.lines().collect();
    println!("case\tIn2_net\tIn3_net\toverlap_mm\tparallel_overlap_mm\twithin_250um_mm\tparallel_within_250um_mm");
    for case in ["extended", "revised"] {
        let rows = fs::read_to_string(format!("{case}/geometry.tsv")).unwrap();
        let wires = parse(&rows);
        let other: BTreeSet<_> = wires
            .iter()
            .filter(|q| q.layer == "In3.Cu")
            .map(|q| q.name)
            .collect();
        assert!(
            wires
                .iter()
                .filter(|t| t.layer == "In3.Cu" && t.name == "UI_SCK")
                .count()
                == if case == "extended" { 20 } else { 24 }
        );
        let mut checked = false;
        for &name in &analog {
            let inner: Vec<_> = wires
                .iter()
                .filter(|t| t.layer == "In2.Cu" && t.name == name)
                .collect();
            for &net in &other {
                let mut sums = [0.; 4];
                for t in &inner {
                    let mut touch = Vec::new();
                    let mut along = Vec::new();
                    let mut near = Vec::new();
                    let mut together = Vec::new();
                    for q in wires
                        .iter()
                        .filter(|q| q.layer == "In3.Cu" && q.name == net && t.gap(q) <= 0.25)
                    {
                        clip(t, q, 0., &mut touch, &mut along);
                        clip(t, q, 0.25, &mut near, &mut together);
                    }
                    for (i, v) in [touch, along, near, together].into_iter().enumerate() {
                        sums[i] += union(v);
                    }
                }
                let [a, b, c, d] = sums;
                if (name, net) == ("rtd_sense_p_ext", "UI_SCK") {
                    checked = true;
                    if case == "extended" {
                        assert!(a > 10. && b > 8.);
                    } else {
                        assert!(a < 0.7 && b == 0. && c < 5. && d < 2.);
                    }
                }
                if c > 0. {
                    println!("{case}\t{name}\t{net}\t{a:.6}\t{b:.6}\t{c:.6}\t{d:.6}");
                }
            }
        }
        assert!(checked);
    }
}
