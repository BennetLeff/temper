//! Proximity for review only. A bounding-box center need not lie in the polygon.
use std::{fs, io::Write};
fn main() {
    let data = fs::read_to_string("map.txt").unwrap();
    let mut vias = Vec::new();
    let mut gaps = Vec::new();
    for line in data.lines() {
        let fields: Vec<_> = line.split_whitespace().collect();
        assert_eq!(fields.len(), 5);
        let n = |i: usize| fields[i].parse::<i64>().unwrap();
        match fields[0] {
            "via" => vias.push((fields[1], n(2), n(3), n(4))),
            "gap" => gaps.push((n(4), fields[1], n(2), n(3))),
            _ => panic!("{line}"),
        }
    }
    assert_eq!((vias.len(), gaps.len()), (1328, 38));
    vias.sort_unstable();
    gaps.sort_unstable();
    let closest = |x: i64, y: i64, ground: bool| {
        vias.iter()
            .filter(|&&(net, _, _, shared)| !ground || (net == "selv_gnd" && shared == 1))
            .map(|&(net, a, b, _)| ((a - x).pow(2) + (b - y).pow(2), net, a, b))
            .min()
            .unwrap()
    };
    let mut out = fs::File::create("gaps.tsv").unwrap();
    writeln!(out,"layer\tbox_x_nm\tbox_y_nm\tarea_mm2\tnearest_via_net\tvia_x_nm\tvia_y_nm\tcenter_distance_mm").unwrap();
    for (area, layer, x, y) in gaps.into_iter().rev() {
        let (d, net, a, b) = closest(x, y, false);
        writeln!(
            out,
            "{layer}\t{x}\t{y}\t{:.9}\t{net}\t{a}\t{b}\t{:.6}",
            area as f64 / 2e12,
            (d as f64).sqrt() / 1e6
        )
        .unwrap();
    }
    assert_eq!(
        vias.iter()
            .filter(|&&(net, _, _, shared)| net == "selv_gnd" && shared == 1)
            .count(),
        412
    );
    let mut out = fs::File::create("stitches.tsv").unwrap();
    writeln!(out, "clock\tx_nm\ty_nm\tgnd_x_nm\tgnd_y_nm\tdistance_mm").unwrap();
    for &(net, x, y, _) in &vias {
        if matches!(net, "RTD_SCK" | "UI_SCK" | "J7_SCK") {
            let (d, _, a, b) = closest(x, y, true);
            writeln!(
                out,
                "{net}\t{x}\t{y}\t{a}\t{b}\t{:.6}",
                (d as f64).sqrt() / 1e6
            )
            .unwrap();
        }
    }
}
