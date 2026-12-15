//! Cross-check the s57 KiCad export against the actual bottom Gerber strokes.
//! Only the pinned D44 block and the square R130.1 flash are interpreted.
use std::{collections::BTreeMap, fs};

fn nm(v: f64) -> i64 {
    let scaled = v * 1e6; // 4.6 metric Gerber coordinates, in nanometres
    assert!((scaled.round() - scaled).abs() < 1e-5);
    scaled.round() as i64
}
fn command(p: (i64, i64), action: u8) -> String {
    format!("X{}Y{}D0{}*", p.0, -p.1, action)
}
fn main() {
    let rows = fs::read_to_string("tracks").unwrap();
    let mask = fs::read_to_string("archive.gbs").unwrap();
    assert!(
        mask.contains("%TF.FilePolarity,Negative*%")
            && mask.contains("%ADD32R,2.200000X2.200000*%")
            && mask.contains("D32*\n%TO.C,R130*%\nX282900000Y-116500000D03*"),
        "R130 mask"
    );
    let mut drawing = String::from(
        r##"<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="367" viewBox="0 0 1080 367">
<title>Historical s57, R130 bottom copper viewed from above</title>
<rect width="1080" height="367" rx="9" fill="#10272d"/>
<g font-family="Arial, sans-serif" fill="#f1f5ef">
<text x="28" y="34" font-size="20" font-weight="bold">R130  /  Bottom copper viewed from above</text>
<path d="M937 27h36" stroke="white" stroke-width="3"/><text x="985" y="33" font-size="17">1 mm</text>
<path d="M360 57V321M720 57V321" stroke="#456064"/>
"##,
    );
    let mut reference = String::new();
    let mut reference_length = 0.;
    for (name, count, expected) in [
        ("base", 5, 1.04 / 2f64.sqrt() - 0.5),
        ("same", 4, 2.88 / 2f64.sqrt() - 0.5),
        ("wider", 5, 2.),
    ] {
        let plot = fs::read_to_string(format!("{name}/bottom.gbl")).unwrap();
        assert!(
            plot.contains("%FSLAX46Y46*%")
                && plot.contains("%MOMM*%")
                && plot.contains("%ADD30R,2.200000X2.200000*%")
                && plot.contains("%ADD44C,1.000000*%")
                && plot.contains("D30*\n%TO.P,R130,1*%\n%TO.N,blw_l*%\nX282900000Y-116500000D03*"),
            "R130 copper"
        );
        let (head, after) = plot.split_once("%TO.N,blw_lr*%\nD44*\n").unwrap();
        let (block, tail) = after.split_once("%TO.N,bias_ha.monitor-good*%").unwrap();
        let rest = format!("{head}{tail}");
        if name == "base" {
            reference = rest;
        } else {
            assert!(rest == reference, "unrelated plot change");
        }
        let mut strokes = vec![];
        let mut edges = BTreeMap::new();
        let mut length = 0.;
        let mut gaps = [f64::INFINITY; 3];
        for line in rows.lines() {
            let mut cols = line.split_whitespace();
            if cols.next() != Some(name) {
                continue;
            }
            let a: Vec<f64> = cols.map(|s| s.parse().unwrap()).collect();
            assert!(
                a.len() == 8 && a.iter().all(|x| x.is_finite()) && a[4] == 1.,
                "width or record"
            );
            let start = (nm(a[0]), nm(a[1]));
            let end = (nm(a[2]), nm(a[3]));
            assert!(
                edges.insert(start, end).is_none() && start != end,
                "duplicate segment"
            );
            length += (a[0] - a[2]).hypot(a[1] - a[3]);
            for i in 0..3 {
                gaps[i] = gaps[i].min(a[5 + i]);
            }
            strokes.push(format!("{}\n{}\n", command(start, 2), command(end, 1)));
        }
        assert_eq!(edges.len(), count);
        let (x, label) = match name {
            "base" => (0, "Archived s57"),
            "same" => (360, "Same length"),
            _ => (720, "Wider gap"),
        };
        assert!(
            plot.contains("%ADD31C,2.200000*%")
                && plot.contains("D31*\n%TO.P,R130,2*%\n%TO.N,blw_lr*%\nX287980000Y-116500000D03*")
        );
        let mut point = (287980000, 116500000);
        let mut path = String::from("M5.08 0");
        let mut clipped = false;
        for _ in 0..count {
            point = edges.remove(&point).expect("broken chain");
            let dx = ((point.0 - 282900000) as f64 / 1e6).max(-1.8);
            let dy = (point.1 - 116500000) as f64 / 1e6;
            if !clipped {
                clipped = dx <= -1.8;
                path.push_str(&format!("L{dx:.3} {dy:.3}"));
            }
        }
        assert_eq!(point, (262540000, 125250000));
        assert!(block == strokes.concat(), "Gerber strokes");
        if name == "base" {
            reference_length = length;
        }
        let extra = if name == "wider" {
            0.8 * (2. - 2f64.sqrt())
        } else {
            0.
        };
        assert!((length - reference_length - extra).abs() < 1e-7);
        assert!(
            (gaps[0] - expected).abs() < 1e-7
                && (gaps[1] - 3.304162).abs() < 1e-7
                && gaps[2] > 8.79,
            "spacing"
        );
        let (start, d) = if name == "wider" {
            ("0 1.1", "0 2".to_owned())
        } else {
            let z = gaps[0] / 2f64.sqrt();
            ("1.1 1.1", format!("{z:.6} {z:.6}"))
        };
        drawing.push_str(&format!(r##"<g transform="translate({x} 0)">
<text x="28" y="76" font-size="18" fill="#c5d4ce">{label}</text>
<text x="332" y="76" text-anchor="end" font-size="22" font-weight="bold">{:.3} mm</text>
<g transform="translate(89 150) scale(36)">
<path d="{path}" stroke="#58bcae" stroke-width="1" fill="none" stroke-linejoin="round"/>
<rect x="-1.1" y="-1.1" width="2.2" height="2.2" fill="#f6af66"/>
<circle cx="5.08" cy="0" r="1.1" fill="#58bcae"/>
<g fill="#10272d"><circle r=".55"/><circle cx="5.08" r=".55"/></g>
<path d="M{start}l{d}" stroke="#ffffff" stroke-width=".09"/>
</g>
<g text-anchor="middle" font-size="17"><text x="89" y="156">1</text><text x="271.88" y="156">2</text></g>
</g>
"##,gaps[0]));
        println!("{name}: {count} segments, {length:.6} mm, gaps in mm to blw_l {:.6}, n_filt {:.6}, others {:.6}", gaps[0],gaps[1],gaps[2]);
    }
    drawing.push_str(r##"<text x="28" y="345" font-size="17" fill="#c5d4ce">White marks the shortest gap from pad 1 to the trace from pad 2. Only the local copper is shown.</text>
</g>
</svg>
"##);
    fs::write("comparison.svg", drawing).unwrap();
}
