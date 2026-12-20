// Render measured non-text footprint boxes. All geometry is in mm.
use std::{collections::BTreeMap, fmt::Write, fs};
type Boxes = BTreeMap<String, [f64; 4]>;
fn parse(s: &str) -> Boxes {
    s.lines()
        .filter_map(|l| {
            let mut c = l.split_whitespace();
            let key = c.next().unwrap();
            (key != "edge").then(|| {
                (
                    key.to_string(),
                    std::array::from_fn(|_| c.next().unwrap().parse::<f64>().unwrap() / 1e6),
                )
            })
        })
        .collect()
}
fn main() {
    let base = parse(include_str!("../series/boxes.tsv"));
    let new = parse(&fs::read_to_string("boxes").unwrap());
    let moves = parse(include_str!("locations.tsv"));
    let mut expected = base.clone();
    expected.extend(moves.clone());
    assert_eq!(expected, new);
    assert_eq!((base.len(), moves.len()), (398, 9));
    for k in moves.keys() {
        let [x, y, r, b] = new[k];
        assert!(x >= 0. && y >= 0. && r <= 290. && b <= 140.);
        for (other, [u, v, w, h]) in &new {
            if k != other {
                assert!(
                    *u >= r || x >= *w || *v >= b || y >= *h,
                    "body overlap {k} {other}"
                );
            }
        }
    }
    let [x, y, r, b] = new["PS2"];
    println!("Nine changed boxes, no overlaps against 397 other footprints per box. PS2 outline edge {y:.3} mm, J10 {:.3} mm, J3 {:.3} mm, R22 {:.3} mm.",x-new["J10"][2],new["J3"][0]-r,new["R22"][1]-b);
    let mut drawing = String::from(
        r##"<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="630" viewBox="0 0 1120 630">
 <title>PS2 placement study on the original stage15b board</title>
 <rect width="1120" height="630" fill="#f6f7f4"/>
 <g font-family="Helvetica,Arial,sans-serif" fill="#132e41">
 <text x="35" y="42" font-size="23" font-weight="bold">PS2 fit on stage15b</text>
 <text x="1085" y="41" font-size="13" text-anchor="end" fill="#a53419">REVIEW ONLY  /  J4 INCOMPATIBLE</text>
 <text x="35" y="71" font-size="15">Top edge · 9 footprint changes · both 13 mm link spans retained</text>"##,
    );
    for (i, data) in [&base, &new].into_iter().enumerate() {
        let offset = 100 + i * 246;
        let title = if i == 0 {
            "Original  |  IRM-20-24"
        } else {
            "Trial  |  MPM-30-24"
        };
        write!(drawing,r##"<g transform="translate(35,{offset})"><text font-size="16" font-weight="bold">{title}</text>
 <rect y="14" width="1050" height="221" fill="#e5ecee"/>
 <path d="M0 14H1050" stroke="#385568" stroke-width="1.5"/>"##).unwrap();
        for (k, [x, y, r, b]) in data {
            if *r < 70. || *x > 280. || *y >= 44. {
                continue;
            }
            let (u, v, w, h) = (
                (x.max(70.) - 70.) * 5.,
                14. + y * 5.,
                (r.min(280.) - x.max(70.)) * 5.,
                (b.min(44.) - y) * 5.,
            );
            let (mut fill, mut ink) = ("#bfcfd5", "#173e50");
            if moves.contains_key(k) && i == 1 {
                fill = "#d27840";
                ink = "#fff";
            }
            if k == "PS2" {
                fill = if i == 1 { "#09685e" } else { "#38657b" };
                ink = "#fff";
            }
            write!(drawing,r##"<rect x="{u}" y="{v}" width="{w}" height="{h}" rx="2" fill="{fill}" stroke="#fff" stroke-width=".7"/>"##).unwrap();
            if w > 21. && h > 10. {
                write!(drawing,r##"<text x="{}" y="{}" fill="{ink}" text-anchor="middle" font-size="10" font-weight="bold">{k}</text>"##,u+w/2.,v+h/2.+4.).unwrap();
            }
        }
        drawing.push_str("</g>");
    }
    drawing.push_str(r##"<text x="35" y="618" font-size="14">Footprint envelopes · 210 × 44 mm crop · gray parts fixed · orange parts moved · copper omitted</text></g></svg>"##);
    fs::write("location.svg", drawing).unwrap()
}
