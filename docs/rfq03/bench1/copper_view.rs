// Draw the same window of the saved bottom copper for the two revisions.
// Clip in board coordinates. No footprint transforms or interpolation of fills.
use std::{env, fs};
type Pt = [f64; 2];
fn clip(mut points: Vec<Pt>) -> Vec<Pt> {
    for (axis, sign, edge) in [(0, 1., 94.), (0, -1., 162.), (1, 1., 5.), (1, -1., 35.)] {
        let Some(mut a) = points.last().copied() else {
            break;
        };
        let mut out = vec![];
        for b in points {
            let inside = |p: Pt| (p[axis] - edge) * sign >= 0.;
            if inside(a) != inside(b) {
                let t = (edge - a[axis]) / (b[axis] - a[axis]);
                out.push([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]);
            }
            if inside(b) {
                out.push(b)
            }
            a = b;
        }
        points = out;
    }
    points
}
fn panel(path: &str, left: i32, y: i32) {
    println!(
        r##"<g transform="translate({left} {y})"><rect width="612" height="270" fill="#edf1f3"/>"##
    );
    let raw = fs::read_to_string(path).unwrap();
    let mut pads = 0;
    for row in raw.lines() {
        let mut item = row.split_whitespace();
        let id = item.next().unwrap();
        if item.next() != Some("l_filt") || item.next() != Some("2") {
            continue;
        }
        let nm = |s: &str| s.parse::<f64>().unwrap() * 1e-6;
        let polygon = clip(
            item.map(|pair| {
                let (a, b) = pair.split_once(',').unwrap();
                [nm(a), nm(b)]
            })
            .collect(),
        );
        if polygon.len() < 3 {
            continue;
        }
        let ink = match id {
            "zone" => "#147a75",
            "trace" => "#feac47",
            "TP39.1" | "J14.1" => {
                pads += 1;
                "#18364a"
            }
            _ => panic!("unexpected feature {id}"),
        };
        print!(r#"<polygon fill="{ink}" fill-rule="evenodd" points=""#);
        for [x, y] in polygon {
            print!("{:.2},{:.2} ", 9. * (x - 94.), 9. * (y - 5.));
        }
        println!(r#""/>"#);
    }
    assert_eq!(pads, if left == 44 { 1 } else { 4 });
    // Segment selected by sever.py. End marks bracket the same interval in both panels.
    for x in [112.6, 139.] {
        let x = 9. * (x - 94.);
        println!(r##"<path d="M{x} 81v12m0 14v12" stroke="#ae3220" stroke-width="3"/>"##);
    }
    println!("</g>");
}
fn main() {
    let args: Vec<_> = env::args().collect();
    assert_eq!(args.len(), 3);
    println!(
        r##"<svg xmlns="http://www.w3.org/2000/svg" width="1340" height="676" viewBox="0 0 1340 676">
<title>Temper Bench 1 | Filtered line continuity</title>
<desc>In the same bottom copper window the previous test pad needs a narrow track to cross an interruption in the pour. The new connector has a continuous pour.</desc>
<rect width="1340" height="676" fill="#fffdfa"/>
<g font-family="Helvetica" fill="#18364a">
<text x="44" y="44" font-size="15" font-weight="bold" letter-spacing="2">TEMPER   /   RFQ 03     ·     FILTERED LINE     /     B.Cu</text>
<text x="1296" y="44" font-size="15" text-anchor="end" fill="#a23622" font-weight="bold">DESIGN STUDY ONLY</text>
<text x="44" y="99" font-size="38" font-weight="bold">Does the line stay connected without the 0.4 mm track?</text>
<text x="44" y="140" font-size="19">KiCad connectivity after removing the segment between the red marks in memory. Both saved boards start with zero opens.</text>
<g font-size="21" font-weight="bold">
<text x="44" y="193">U831    /    TP39</text><text x="684" y="193">Bench 1    /    J14</text></g>"##
    );
    panel(&args[1], 44, 211);
    panel(&args[2], 684, 211);
    println!(
        r##"<g font-size="22" font-weight="bold">
<text x="44" y="521" fill="#ac3621">Open   ·   L1.4 loses the test pad</text>
<text x="684" y="521" fill="#066b61">Connected   ·   L1.4 reaches all four lands</text></g>
<g font-size="17">
<text x="44" y="552">The two copper pours depend on the highlighted track.</text>
<text x="684" y="552">A 2.70 mm square probe can traverse the revised pour.</text>
<path d="M44 578H1296" stroke="#b9c8cd"/>
<rect x="44" y="598" width="15" height="15" fill="#147a75"/><text x="70" y="612">L_FILT pour</text>
<rect x="216" y="598" width="15" height="15" fill="#feac47"/><text x="242" y="612">Track</text>
<rect x="342" y="598" width="15" height="15" fill="#18364a"/><text x="368" y="612">Pad envelope</text>
<path d="M1206 603v9m0 -5h90m0 -4v9" stroke="#18364a" stroke-width="2"/><text x="1140" y="612">10 mm</text>
<text x="44" y="648" fill="#456173">Top view of bottom copper, X 94–162 mm, Y 5–35 mm. Other nets and drill details omitted. Geometry alone cannot establish current capacity.</text>
</g></g></svg>"##
    );
}
