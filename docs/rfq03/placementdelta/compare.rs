// CSV reader is shared with the RFQ field audit.
use std::{collections::BTreeMap, fs};

type Rows<'a> = BTreeMap<&'a str, Vec<&'a str>>;
fn rows<'a>(s: &'a str, header: &str) -> Rows<'a> {
    let mut data = s.lines();
    assert_eq!(data.next(), Some(header));
    let mut map = Rows::new();
    for line in data {
        let row = csv(line, header.split(',').count());
        assert!(map.insert(row[0], row).is_none());
    }
    assert_eq!(map.len(), 343);
    map
}

fn nm(s: &str) -> i64 {
    let v = s.trim_end_matches("mm").parse::<f64>().unwrap() * 1e6;
    assert!(v.is_finite() && (v.round() - v).abs() < 1e-5);
    v.round() as i64
}
fn offset(p: &[&str], c: &[&str]) -> [i64; 3] {
    assert_eq!(p[6], c[3].to_lowercase());
    let deg = (nm(c[4]) - nm(p[5])).rem_euclid(360_000_000);
    assert!(matches!(deg, 0 | 180_000_000 | 270_000_000));
    [nm(c[1]) - nm(p[3]), nm(c[2]) - nm(p[4]), deg]
}
fn main() {
    let inputs = ["base.csv", "final.csv", "base.centres", "final.centres"]
        .map(|f| fs::read_to_string(f).unwrap());
    let [base, trial] = [0, 1].map(|i| rows(&inputs[i], "Ref,Val,Package,PosX,PosY,Rot,Side"));
    let [old, new] =
        [2, 3].map(|i| rows(&inputs[i], "Designator,Mid X,Mid Y,Layer,Rotation,Mount"));
    let (mut half, mut quarter, mut tht, mut flips, mut changed) = (0, 0, 0, 0, 0);
    println!("ref\tmount\told_face\ttrial_face\tdx_nm\tdy_nm\told_deg\ttrial_deg");
    for (r, p) in base {
        let (q, a, b) = (&trial[r], &old[r], &new[r]);
        assert_eq!(p[..3], q[..3]);
        assert_eq!(a[5], b[5]);
        let [x, y, d] = offset(&p, a);
        let [u, v, e] = offset(q, b);
        assert_eq!(d, e);
        half += i32::from(d == 180_000_000);
        quarter += i32::from(d == 270_000_000);
        if x.abs().max(y.abs()) > 500 {
            if a[5] == "THT" {
                tht += 1
            } else {
                assert_eq!((r, x, y), ("U4", 0, -620000))
            }
        }
        // The two centre files independently round to 0.001 mm.
        assert!(
            (x - u).abs().max((y - v).abs()) <= 1000,
            "centre mismatch at {r}"
        );
        assert_eq!(p == *q, a == b, "stale placement at {r}");
        if a == b {
            continue;
        }
        changed += 1;
        if a[3] != b[3] {
            assert_eq!((a[3], b[3], a[5]), ("Top", "Bottom", "SMD"));
            flips += 1;
        }
        println!(
            "{r}\t{}\t{}\t{}\t{}\t{}\t{}\t{}",
            a[5],
            a[3],
            b[3],
            nm(q[3]) - nm(p[3]),
            nm(q[4]) - nm(p[4]),
            a[4],
            b[4]
        );
    }
    assert_eq!((half, quarter, tht, flips, changed), (41, 23, 11, 8, 12));
}
