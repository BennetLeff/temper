// Screen the measured boxes and draw them in board coordinates. Dimensions in mm.
use std::{collections::BTreeMap, fmt::Write, fs};
fn table(s: &str) -> BTreeMap<&str, [f64; 4]> {
    let mut v = BTreeMap::new();
    for row in s.lines().filter(|s| s.starts_with("B ")) {
        let t: Vec<_> = row.split_whitespace().collect();
        assert!(v
            .insert(t[1], std::array::from_fn(|i| t[i + 2].parse().unwrap()))
            .is_none());
    }
    v
}
fn main() {
    let text = fs::read_to_string("placed").unwrap();
    let boxes = table(&text);
    assert_eq!(boxes.len(), 538);
    let mut changes: Vec<_> = include_str!("place.tsv")
        .lines()
        .map(|l| l.split_whitespace().next().unwrap())
        .collect();
    changes.extend(["J7", "J8", "J9", "J10", "R22", "R23", "R24", "R25", "PS2"]);
    assert_eq!(changes.len(), 149);
    for &r in &changes {
        let [x, y, u, v] = boxes[r];
        assert!(x >= 0. && y >= 0. && u <= 290. && v <= 190., "edge {r}");
        for (&n, &[j, k, w, h]) in &boxes {
            assert!(
                r == n || x >= w || y >= h || u <= j || v <= k,
                "overlap {r} {n}"
            );
        }
    }
    let ps = boxes["PS2"];
    let top = ps[1];
    let row = ["R22", "R23", "R24", "R25"].map(|r| boxes[r]);
    let gap = row
        .iter()
        .map(|b| b[1] - ps[3])
        .fold(f64::INFINITY, f64::min);
    let tank = row
        .iter()
        .map(|b| boxes["C21"][1] - b[3])
        .fold(f64::INFINITY, f64::min);
    assert!(top > 1.3 && gap > 1.4 && tank > 0.85);
    assert!(boxes["J3"][0] - ps[2] > 1.14 && ps[0] - boxes["J10"][2] > 1.65);
    println!("149 changed boxes checked against 537 neighbors each. PS2 edge {top:.3} mm, bleed row {gap:.3} mm, row to C21 {tank:.3} mm.");
    let routes = fs::read_to_string("route.tsv").unwrap();
    let mut paths = BTreeMap::new();
    let (mut count, mut len, mut vias) = (0, 0., 0);
    for row in routes.lines() {
        let t: Vec<_> = row.split_whitespace().collect();
        let totals = paths.entry(t[0]).or_insert((0., 0));
        if t[1] == "V" {
            vias += 1;
            totals.1 += 1;
            continue;
        }
        let x = |i: usize| t[i].parse::<f64>().unwrap();
        let a = (x(2) - x(4)).abs();
        let b = (x(3) - x(5)).abs();
        assert!(a + b > 0. && (a * b == 0. || (a - b).abs() < 1e-6));
        count += 1;
        len += a.hypot(b);
        totals.0 += a.hypot(b);
    }
    let mut by_net = String::from("net\tadded_mm_including_branches\tadded_vias\n");
    for (name, (mm, n)) in paths {
        writeln!(by_net, "{name}\t{mm:.2}\t{n}").unwrap();
    }
    fs::write("added.tsv", by_net).unwrap();
    println!("{count} new trace segments, {len:.1} mm total, {vias} new vias. Review long signal routes and returns.");
    let mut svg = String::from(
        r##"<svg xmlns="http://www.w3.org/2000/svg" width="1260" height="980" viewBox="0 0 315 245">
<title>Unified layout trial with the original step shown dashed</title>
<rect width="315" height="245" fill="#f4f5f2"/>
<g font-family="Helvetica,Arial,sans-serif" fill="#173246">
<text x="12" y="10" font-weight="bold" font-size="6">Temper / interlock placement</text>
<text x="302" y="10" font-weight="bold" text-anchor="end" fill="#a13724" font-size="3.5">STUDY ONLY · DO NOT ENERGIZE</text>
<text x="12" y="17" font-size="3.5">290 × 190 mm trial · Original cutout shown dashed · Footprint boxes, top view</text>
<g transform="translate(12,23)">
<rect width="290" height="190" fill="white" stroke="#223747" stroke-width=".5"/>
<path d="M91 190V140H290V190Z" fill="#f9eedb" stroke="#a06004" stroke-dasharray="1.6,1" stroke-width=".5"/>
"##,
    );
    for (&n, &[x, y, u, v]) in &boxes {
        let fill = if !changes.contains(&n) {
            "#ccd5d7"
        } else if y < 50. {
            "#ad502e"
        } else if x > 195. || n == "U70" || n == "F2" {
            "#007f7a"
        } else if x > 134. && y > 150. {
            "#975389"
        } else {
            "#28568e"
        };
        writeln!(svg,r#"<rect x="{x:.3}" y="{y:.3}" width="{:.3}" height="{:.3}" rx=".2" fill="{fill}"><title>{n}</title></rect>"#,u-x,v-y).unwrap();
        if matches!(
            n,
            "PS2" | "J4" | "PS1" | "J7" | "J8" | "J9" | "J10" | "U70" | "U71" | "BR1" | "C21"
        ) {
            let col = if changes.contains(&n) {
                "white"
            } else {
                "#173246"
            };
            writeln!(svg,r#"<text x="{}" y="{}" fill="{col}" font-weight="bold" text-anchor="middle" font-size="2.5">{n}</text>"#,(x+u)/2.,(y+v)/2.+0.9).unwrap();
        }
    }
    svg.push_str(r##"</g>
<g font-size="3.4" font-weight="bold">
<text x="12" y="222" fill="#ad502e">PS2, links and AC break</text>
<text x="83" y="222" fill="#28568e">Command and CT</text>
<text x="145" y="222" fill="#975389">Field and mirrors</text>
<text x="214" y="222" fill="#007f7a">Bus observer</text>
<text x="266" y="222" fill="#65757d">Retained</text>
</g><text x="12" y="232" font-size="3.7">External contactors and sequencing hardware are outside this layout. The added board area needs enclosure review.</text>
</g></svg>
"##);
    fs::write("layout.svg", svg).unwrap();
}
