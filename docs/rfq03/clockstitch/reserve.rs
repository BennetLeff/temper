// Conservative registration bound for ONLY the seven added drills.
// Inverse rigid motion of a fixed drill about the registration datum is
// bounded by radius * |angle| + |translation|. Use enclosing rectangles.
use std::{env, fs};
fn main() {
    let artwork = fs::read_to_string(env::args().nth(1).unwrap()).unwrap();
    let openings: Vec<_> = artwork
        .lines()
        .filter(|row| row.starts_with("Mask\t") || row.starts_with("Paste\t"))
        .map(|row| row.split('\t').collect::<Vec<_>>())
        .collect();
    assert_eq!(openings.len(), 2133);
    let sites = include_str!("sites.tsv");
    assert_eq!(sites.lines().count(), 7);
    println!("x_mm\ty_mm\tlayer\tnearest_ref\tbox_gap_nm\tmotion_bound_nm\treserve_nm");
    for row in sites.lines() {
        let f: Vec<_> = row.split_whitespace().collect();
        let coord = |i: usize| (f[i].parse::<f64>().unwrap() * 1e6).round();
        let (x, y) = (coord(3), coord(4));
        let motion =
            (50000. + (x - 123e6).hypot(y - 58e6) * 0.05f64.to_radians()).ceil() as i64 + 1;
        for layer in ["Mask", "Paste"] {
            let (gap, id) = openings
                .iter()
                .filter(|p| p[0] == layer)
                .map(|p| {
                    let n = |i: usize| p[i].parse::<f64>().unwrap();
                    let dx = ((n(3) - x).abs() - n(5) / 2.).max(0.);
                    let dy = ((n(4) - y).abs() - n(6) / 2.).max(0.);
                    (dx.hypot(dy).floor() as i64 - 150001, p[2])
                })
                .min()
                .unwrap();
            // U337's custom U4 paste contours fit entirely inside U4.41.
            // Include that whole bounding box in addition to the U336 artwork.
            let (gap, id) = if layer == "Paste" {
                let dx = ((206500000. - x).abs() - 1950000.).max(0.);
                let dy = ((49410000. - y).abs() - 1950000.).max(0.);
                (gap, id).min((dx.hypot(dy).floor() as i64 - 150001, "U4"))
            } else {
                (gap, id)
            };
            assert!(gap > motion);
            println!(
                "{}\t{}\t{layer}\t{id}\t{gap}\t{motion}\t{}",
                f[3],
                f[4],
                gap - motion
            );
        }
    }
}
