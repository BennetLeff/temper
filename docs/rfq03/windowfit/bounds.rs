//! Coordinates in nanometres. Positive physical rotation is CCW in board view.
use std::{env, fs};
type P = (f64, f64);
const LAND: P = (206_500_000., 49_410_000.);
const PIVOT: P = (123_000_000., 58_000_000.);
const EDGE: f64 = 1_950_000.;
const SHIFT: f64 = 50_000.;
const R: f64 = 150_000.;
const DEG: f64 = 0.05;

fn rotate(p: P, deg: f64) -> P {
    let (x, y) = (p.0 - PIVOT.0, p.1 - PIVOT.1);
    let (s, c) = deg.to_radians().sin_cos();
    (PIVOT.0 + x * c + y * s, PIVOT.1 - x * s + y * c)
}
fn ends(p: P) -> [P; 2] {
    // Both coordinate derivatives keep a fixed sign while the arc stays
    // strictly inside one quadrant relative to the pivot.
    let (x, y) = (p.0 - PIVOT.0, p.1 - PIVOT.1);
    assert!(x.abs().min(y.abs()) > x.hypot(y) * DEG.to_radians());
    [rotate(p, -DEG), rotate(p, DEG)]
}
fn u4(row: &[&str]) -> bool {
    row[..3] == ["Paste", "F", "U4"] && row[5] == row[6]
}
fn resized(data: &str, w: i64, h: i64) -> Vec<String> {
    let mut n = 0;
    let mut out: Vec<String> = data
        .lines()
        .map(|line| {
            let row: Vec<_> = line.split('\t').collect();
            if !u4(&row) {
                return line.to_string();
            }
            assert_eq!(&row[5..], ["900000", "900000", "0"]);
            n += 1;
            format!("{}\t{w}\t{h}\t0", row[..5].join("\t"))
        })
        .collect();
    assert_eq!(n, 9);
    out.sort();
    out
}
fn verify_fourth(data: &str, fourth: &str) {
    let mut actual: Vec<_> = fourth.lines().map(String::from).collect();
    actual.sort();
    assert_eq!(
        resized(data, 960000, 843750),
        actual,
        "unexpected fourth plot"
    );
}
struct Grid {
    centers: Vec<P>,
    holes: Vec<P>,
    width: i64,
    height: i64,
}
impl Grid {
    fn load(name: &str) -> Self {
        let land = fs::read_to_string(format!("{name}.nm")).unwrap();
        let row: Vec<_> = land.lines().filter(|l| l.ends_with("\tU4.41")).collect();
        assert_eq!(
            row,
            ["smd\tselv_gnd\t206500000\t49410000\t3900000\t3900000\t0\tF\tU4.41"]
        );
        let data = fs::read_to_string(format!("{name}.art")).unwrap();
        let mut centers = Vec::new();
        let mut holes = Vec::new();
        let mut width = None;
        let mut count = 0;
        for line in data.lines() {
            let f: Vec<_> = line.split('\t').collect();
            let v = |i: usize| f[i].parse::<f64>().unwrap();
            if u4(&f) {
                assert_eq!(f[7], "0");
                let side = f[5].parse::<i64>().unwrap();
                assert_eq!(*width.get_or_insert(side), side);
                centers.push((v(3), v(4)));
            } else if f[0] == "ViaDrill" {
                assert_eq!(f[4], "300000");
                count += 1;
                let p = (v(2), v(3));
                // Every point of every moved window stays within 2.2 mm per axis.
                if (p.0 - LAND.0).abs().max((p.1 - LAND.1).abs()) <= 3_000_000. {
                    holes.push(p);
                }
            }
        }
        assert_eq!((centers.len(), holes.len(), count), (9, 12, 1328));
        let width = width.unwrap();
        Self {
            centers,
            holes,
            width,
            height: width,
        }
    }
    fn eval(&self) -> (f64, f64, f64) {
        let (w, h) = (self.width as f64 / 2., self.height as f64 / 2.);
        let mut edge = f64::INFINITY;
        let mut web = f64::INFINITY;
        let mut hole = f64::INFINITY;
        let mut witness = f64::INFINITY;
        for (i, &(x, y)) in self.centers.iter().enumerate() {
            for &(u, v) in &self.centers[..i] {
                web = web.min(
                    ((u - x).abs() - 2. * w)
                        .max(0.)
                        .hypot(((v - y).abs() - 2. * h).max(0.)),
                );
            }
            for a in [x - w, x + w] {
                for b in [y - h, y + h] {
                    for (u, v) in ends((a, b)) {
                        edge = edge.min(EDGE - (u - LAND.0).abs().max((v - LAND.1).abs()) - SHIFT);
                    }
                }
            }
            for &via in &self.holes {
                // Transform the drill center into the aperture frame. Each coordinate
                // is bounded independently, then check attainability at a real endpoint.
                let [(a, b), (c, d)] = ends(via);
                let dx = (a.min(c) - x).max(x - a.max(c)) - w;
                let dy = (b.min(d) - y).max(y - b.max(d)) - h;
                assert!(dx.max(dy) > 0.);
                hole = hole.min(dx.max(0.).hypot(dy.max(0.)) - R - SHIFT);
                for (u, v) in [(a, b), (c, d)] {
                    let dist = ((u - x).abs() - w)
                        .max(0.)
                        .hypot(((v - y).abs() - h).max(0.));
                    witness = witness.min(dist - R - SHIFT);
                }
            }
        }
        assert!(edge > EDGE - 2_200_000. && hole < 650_000.);
        assert!((hole - witness).abs() < 0.0001);
        assert!(web > 0.);
        (edge, hole, web)
    }
    fn report(&self, name: &str) {
        let (edge, hole, web) = self.eval();
        let area = 9 * self.width * self.height;
        let bound = |x: f64| x.floor() as i64 - 1;
        let upper = |x: f64| x.ceil() as i64 + 1;
        println!(
            "{name}\t{}\t{}\t{area}\t{}\t{}\t{}\t{}\t{web:.0}",
            self.width,
            self.height,
            bound(edge),
            upper(edge),
            bound(hole),
            upper(hole)
        );
    }
}
fn main() {
    println!("grid\twidth_nm\theight_nm\tarea_nm2\tedge_lower_nm\tedge_upper_nm\tvia_lower_nm\tvia_upper_nm\tweb_nm");
    for name in ["rim", "center", "narrow"] {
        Grid::load(name).report(name);
    }
    let mut g = Grid::load("center");
    for (name, w, h) in [
        ("square850", 850000, 850000),
        ("square851", 851000, 851000),
        ("square852", 852000, 852000),
        ("rounded", 960000, 844000),
    ] {
        g.width = w;
        g.height = h;
        g.report(name);
    }
    // At zero rotation the extreme windows must stay within the land
    // after a 50 um shift, so neither side can exceed 1 mm. The area
    // then forces both >= 810 um. Keep half-dimensions on the nm grid.
    let mut survivors = Vec::new();
    let mut count = 0;
    for w in (810000..=1000000_i64).step_by(2) {
        let area = 900000_i64.pow(2);
        if area % w != 0 || (area / w) % 2 != 0 {
            continue;
        }
        g.width = w;
        g.height = area / w;
        let (edge, hole, _) = g.eval();
        if edge.min(hole) > 1. {
            survivors.push((w, g.height));
        }
        g.report("same_area");
        count += 1;
    }
    assert_eq!(count, 7);
    assert_eq!(survivors, [(960000, 843750)]);
    if let Some(path) = env::args().nth(1) {
        verify_fourth(
            &fs::read_to_string("center.art").unwrap(),
            &fs::read_to_string(path).unwrap(),
        );
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn accept_reordered_plot() {
        let data = fs::read_to_string("center.art").unwrap();
        let mut rows = resized(&data, 960000, 843750);
        rows.reverse();
        verify_fourth(&data, &rows.join("\n"));
    }
    #[test]
    fn sign() {
        let (x, y) = rotate((PIVOT.0 + 10., PIVOT.1 + 4.), 45.);
        assert!((x - PIVOT.0 - 7. * 2f64.sqrt()).abs() < 1e-7);
        assert!((y - PIVOT.1 + 3. * 2f64.sqrt()).abs() < 1e-7);
    }
    #[test]
    fn area_and_grid() {
        let mut g = Grid::load("center");
        let (edge, hole, web) = g.eval();
        assert!(edge < 0. && hole < 0. && web == 500000.);
        g.width = 960000;
        g.height = 843750;
        assert_eq!(g.width * g.height, 900000_i64.pow(2));
        let (edge, hole, web) = g.eval();
        assert!(edge > 0. && hole > 0. && web == 440000.);
    }
    #[test]
    #[should_panic]
    fn reject_original() {
        let data = fs::read_to_string("center.art").unwrap();
        verify_fourth(&data, &data);
    }
    #[test]
    #[should_panic]
    fn reject_unrelated_change() {
        let data = fs::read_to_string("center.art").unwrap();
        let altered =
            resized(&data, 960000, 843750)
                .join("\n")
                .replacen("ViaDrill", "ComponentDrill", 1);
        verify_fourth(&data, &altered);
    }
}
