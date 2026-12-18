// Each axis-aligned rounded pad is a rectangle plus a disk. An oval
// reduces to a line segment plus a disk. All input units are nm.
use std::{env, fs};
fn gap(a: &[f64], b: &[f64]) -> f64 {
    let r = a[4] + b[4];
    let axis = |i: usize| (a[i] - b[i]).abs() - (a[i + 2] + b[i + 2]) / 2. + r;
    let (x, y) = (axis(0), axis(1));
    x.max(0.).hypot(y.max(0.)) + x.max(y).min(0.) - r
}
fn read(path: &str) -> Vec<(String, Vec<f64>)> {
    fs::read_to_string(path)
        .unwrap()
        .lines()
        .map(|line| {
            let mut f = line.split('\t');
            let name = f.next().unwrap().to_owned();
            let v: Vec<f64> = f.map(|s| s.parse::<i32>().unwrap() as f64 / 1e6).collect();
            assert_eq!(v.len(), 20);
            for pad in v[..15].chunks_exact(5) {
                assert!(pad[4] > 0. && 2. * pad[4] <= pad[2].min(pad[3]));
            }
            (name, v)
        })
        .collect()
}
// Directly in front of J3. X projections overlap, so a 1 mm body
// gap must come from Y and Z alone. Allow any orthogonal rotation.
// Use the most favorable possible pad extension toward J3.
fn placement_limits(data: &str, name: &str, pad: &[f64]) -> (f64, f64, f64) {
    let bbox = |r: &str| {
        let line = data
            .lines()
            .find(|l| l.starts_with(&format!("r8\t{r}\tTop\t")))
            .unwrap();
        let fields: Vec<_> = line.split('\t').collect();
        [3, 4, 5, 6, 8].map(|i| fields[i].parse::<f64>().unwrap())
    };
    let header = bbox("J3");
    let body = bbox(name);
    let reach = (0..2)
        .map(|i| {
            (body[i] - pad[i + 5])
                .abs()
                .max((body[i + 2] - pad[i + 5]).abs())
                - (body[i + 2] - body[i])
                + pad[i + 7] / 2.
        })
        .fold(0., f64::max);
    let edge = pad[1] + pad[3] / 2.;
    let swept_y = (header[1] + header[3]) / 2. + 5.7 / 2. + 0.5;
    let dz: f64 = 1.51 + 9.8 - 7.75 - 0.5 - body[4];
    assert!((0.0..1.0).contains(&dz));
    let margin = (1. - dz * dz).sqrt();
    let front = swept_y + margin - reach - edge;
    // If X overlaps, the only alternative is behind the swept plug.
    // Subtract the smaller body dimension to bound the trailing edge.
    let rear = (header[1] + header[3]) / 2.
        - 5.7 / 2.
        - 0.5
        - margin
        - (body[2] - body[0]).min(body[3] - body[1]);
    // With disjoint X intervals, use the closer side. Ignore any
    // clearance in X to make this a favorable bound even at corners.
    let center_x = (header[0] + header[2]) / 2.;
    let side = 12.3 / 2. + 0.5 - (pad[0] - center_x).abs() - pad[2] / 2. - reach;
    (front, side.max(0.), rear)
}

fn main() {
    let paths: Vec<_> = env::args().skip(1).collect();
    let bodies = fs::read_to_string(&paths[2]).unwrap();
    let a = read(&paths[0]);
    let b = read(&paths[1]);
    assert_eq!((a.len(), b.len()), (8, 8));
    println!("part\tR8_gap_mm\ttrial_gap_mm\ttrial_over_3_mm\tvia_X_mm\tvia_Y_mm\treturn_width_mm\ttrial_endpoint_inset_mm\tfront_min_mm\tside_min_mm\trear_trailing_max_Y_mm");
    for (i, ((name, x), (other, y))) in a.iter().zip(&b).enumerate() {
        assert_eq!(name, other);
        assert_eq!(&x[..5], &y[..5]);
        assert_eq!(&x[15..], &y[15..]);
        let u = gap(x, &x[5..]);
        let v = gap(y, &y[5..]);
        let table = include_str!("protection.tsv")
            .lines()
            .nth(i + 1)
            .unwrap()
            .split('\t')
            .collect::<Vec<_>>();
        assert_eq!(table[2], name);
        for (d, k) in [(u, 5), (v, 6)] {
            assert!(d + 0.005001 >= table[k].parse::<f64>().unwrap());
            assert_eq!(d > 3., name != "C45");
        }
        assert_eq!(v > u, matches!(name.as_str(), "C43" | "C44"));
        let (front, side, rear) = placement_limits(&bodies, name, x);
        assert!(front > 3. && rear < 20.);
        assert_eq!(
            side > 3.,
            matches!(name.as_str(), "C43" | "C44" | "D3" | "D4")
        );
        let inset = -gap(&y[10..], &[y[15], y[16], 0., 0., 0.]);
        assert!(inset > 0. && y[19] == 0.4);
        println!(
            "{name}\t{u:.6}\t{v:.6}\t{:.6}\t{:.6}\t{:.6}\t{:.3}\t{inset:.6}\t{front:.6}\t{side:.6}\t{rear:.6}",
            (v - 3.).max(0.),
            y[17],
            y[18],
            y[19]
        );
    }
}
#[test]
fn oval_to_rounded_pad() {
    let a = [0., 0., 2., 4., 1.];
    let b = [4., 6., 3., 3., 0.5];
    assert_eq!(gap(&a, &b), 3.5);
    assert_eq!(gap(&a, &[0.; 5]), -1.);
}
