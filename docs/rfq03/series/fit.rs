// A box-only exclusion test on the exact stage15b outline. Integer nanometres.
type Box2 = [i64; 4];
const MM: i64 = 1_000_000;
fn fits(boxes: &[Box2], width: i64, height: i64, margin: i64) -> Vec<Box2> {
    let mut out = Vec::new();
    for (w, h) in [(width, height), (height, width)] {
        let w = w + 2 * margin;
        let h = h + 2 * margin;
        // Every feasible axis-aligned packing of one item admits a left/down
        // translation onto some obstacle's right edge and some obstacle's top.
        let mut xs = vec![0];
        xs.extend(boxes.iter().map(|r| r[2]));
        xs.sort();
        xs.dedup();
        for x in xs.into_iter().filter(|&x| x >= 0 && x + w <= 290 * MM) {
            let top = if x + w <= 91 * MM { 190 * MM } else { 140 * MM };
            let mut spans: Vec<_> = boxes
                .iter()
                .filter(|b| b[0] < x + w && x < b[2])
                .map(|b| (b[1], b[3]))
                .collect();
            spans.sort();
            let mut y = 0;
            for (lo, hi) in spans.into_iter().chain([(top, top)]) {
                if y + h <= lo.min(top) {
                    out.push([x, y, x + w, y + h]);
                }
                y = y.max(hi);
            }
        }
    }
    out
}
fn main() {
    let (mut edges, mut bodies) = (Vec::new(), Vec::new());
    for line in include_str!("boxes.tsv").lines() {
        let mut v = line.split_whitespace();
        let part = v.next().unwrap();
        let b: Box2 = std::array::from_fn(|_| v.next().unwrap().parse().unwrap());
        assert!(v.next().is_none());
        if part == "edge" {
            edges.push(b)
        } else {
            assert!(b[0] < b[2] && b[1] < b[3]);
            bodies.push(b);
        }
    }
    assert_eq!(bodies.len(), 398);
    assert_eq!(
        edges,
        [
            [0, 0, 290, 0],
            [0, 190, 0, 0],
            [91, 140, 91, 190],
            [91, 190, 0, 190],
            [290, 0, 290, 140],
            [290, 140, 91, 140]
        ]
        .map(|b| b.map(|x| x * MM))
    );
    println!("Stage15b only. 398 non-text bounding boxes on both faces, 6 outline edges.");
    for (name, w, h) in [
        ("T9G", 29000, 21500),
        ("U71 courtyard", 12000, 11300),
        ("LC1D18BL base", 45000, 77000),
    ] {
        for margin in [0, 1000] {
            let slots = fits(&bodies, w * 1000, h * 1000, margin * 1000);
            let pair = slots.iter().any(|a| {
                let mut test = bodies.clone();
                test.push(*a);
                !fits(&test, w * 1000, h * 1000, margin * 1000).is_empty()
            });
            println!(
                "{name} with {margin} um per-side allowance: single {}, pair witness {}.",
                !slots.is_empty(),
                pair
            );
        }
    }
    println!("No routing, height, electrical clearance or insulation credit. Pair search is witness-only.");
    draw(&bodies);
    for um in [6000, 7000, 8000] {
        let gap = um * 114 / 100;
        println!("If base clearance is {um} um, factor 1.14 gives {gap} um. Nominal U71 land margin {:+} um, package minimum margin {:+} um.",8100-gap,8000-gap);
    }
}

// A simultaneous geometric witness for the compact option only.
fn draw(boxes: &[Box2]) {
    use std::fmt::Write;
    let mut used = boxes.to_vec();
    let mut svg = String::from(
        r##"<svg xmlns="http://www.w3.org/2000/svg" width="1240" height="960" viewBox="0 0 1240 960" role="img">
<title>Component envelope screen against the original stage15b board</title>
<rect width="1240" height="960" fill="#f7f6f1"/>
<g font-family="Helvetica,Arial,sans-serif" fill="#142e3d">
<text x="40" y="52" font-size="30" font-weight="bold">Stage15b   /   Body space for the compact alternative</text>
<text x="40" y="87" font-size="18">290 × 190 mm outline with lower cutout. The two T9G bodies and U71 are trial envelopes only.</text>
<g transform="translate(40,130)"><path d="M0 0 H1160 V560 H364 V760 H0 Z" fill="#fff" stroke="#152b38" stroke-width="2"/>"##,
    );
    let rect = |r: Box2| [r[0], r[1], r[2] - r[0], r[3] - r[1]].map(|a| a as f64 / 250_000.);
    for &r in boxes {
        let [x, y, w, h] = rect(r);
        writeln!(svg,r##"<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#d9e0e3" stroke="#637980" stroke-width="0.8"/>"##).unwrap();
    }
    for (name, w, h, color) in [
        ("A", 29000, 21500, "#af5026"),
        ("B", 29000, 21500, "#af5026"),
        ("U71", 12000, 11300, "#126859"),
    ] {
        let mut candidates = fits(&used, w * 1000, h * 1000, MM);
        // Prefer space near BR1 for relays, and the original sensor for U71.
        let (tx, ty) = if name == "U71" { (104, 121) } else { (94, 5) };
        candidates.sort_by_key(|r| {
            (r[0] + r[2] - 2 * tx * MM).pow(2) + (r[1] + r[3] - 2 * ty * MM).pow(2)
        });
        let b = candidates[0];
        let [x, y, width, height] = rect(b);
        let (cx, cy) = (x + 0.5 * width, y + 0.5 * height);
        println!(
            "Trial {name} padded center ({:.5}, {:.5}) mm. Box {:.1} x {:.1} mm.",
            cx / 4.,
            cy / 4.,
            width / 4.,
            height / 4.
        );
        writeln!(svg,r##"<rect x="{x}" y="{y}" width="{width}" height="{height}" fill="none" stroke="{color}" stroke-dasharray="3,3"/><rect x="{}" y="{}" width="{}" height="{}" fill="{color}"/><text x="{cx}" y="{}" font-weight="bold" fill="white" font-size="16" text-anchor="middle">{name}</text>"##,x+4.,y+4.,width-8.,height-8.,cy+5.).unwrap();
        used.push(b);
    }
    svg.push_str(r##"</g>
<text x="460" y="748" font-weight="bold" font-size="19">GRAY    •    398 EXISTING FOOTPRINT BOXES</text>
<text x="460" y="788" fill="#af5026" font-size="19">A + B    /    T9GV1L14-15, one 29 × 21.5 mm body each</text>
<text x="460" y="826" fill="#126859" font-size="19">U71    /    AMC3311 study courtyard, 12 × 11.3 mm</text>
<text x="460" y="864" font-size="17">Dotted edges add 1 mm per side. This is a space allowance only.</text>
<text x="40" y="935" font-size="17" fill="#913a28">NO BUILD   /   Copper, slots, mounting hardware, other new parts, thermal and isolation requirements remain unchecked.</text>
</g></svg>
"##);
    std::fs::write("fit.svg", svg).unwrap();
}
