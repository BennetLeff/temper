// Comparison at nominal registration. The 12 plotted holes are read from
// the date-stripped, hash-pinned Excellon replay.
mod outline;
#[path = "../stencilreserve/outline.rs"]
mod prior;
fn main() {
    let text =
        std::fs::read_to_string(std::env::args().nth(1).expect("normalized drills")).unwrap();
    let mut centers = vec![];
    for line in text
        .lines()
        .skip_while(|x| *x != "T1")
        .skip(1)
        .take_while(|x| !x.starts_with('T'))
    {
        let (x, y) = line.strip_prefix('X').unwrap().split_once("Y-").unwrap();
        let um = |n: &str| (n.parse::<f64>().unwrap() * 1e3).round() as i64;
        let (a, b) = (um(x) - 206500, um(y) - 49410);
        if a.abs() < 1950 && b.abs() < 1950 {
            centers.push((a, b));
        }
    }
    assert_eq!(centers.len(), 12);
    println!(
        r##"<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 692" width="1100" height="692" role="img" aria-label="Nominal U4 stencil outline comparison. Review only.">
<rect width="1100" height="692" fill="#f6f7f4"/>
<g font-family="Helvetica,Arial,sans-serif" fill="#1a3243">
<text x="40" y="43" font-size="25" font-weight="bold">U4.41   /   Front paste openings</text>
<text x="1062" y="42" font-size="15" text-anchor="end">3.9 mm square land   ·   Ø0.300 mm drills   ·   Review only</text>
<path d="M40 64H1060" stroke="#bbc8ce"/>"##
    );
    for (idx, (name, fill, margin, web)) in [
        ("U428   /   Earlier trial", "#597791", "4.262", "410"),
        ("U504   /   Revised trial", "#08766a", "24.522", "311"),
    ]
    .iter()
    .enumerate()
    {
        let cx = 282 + idx * 536;
        println!(
            r##"<g transform="translate({cx} 346)" text-anchor="middle">
<text y="-241" font-size="22" font-weight="bold">{name}</text>
<g transform="scale(0.112)">
<rect x="-1950" y="-1950" width="3900" height="3900" fill="#ffffff" stroke="#1a3243" stroke-width="10"/>"##
        );
        for i in 0..9 {
            let pts = if idx == 0 {
                prior::outline(i)
            } else {
                outline::outline(i)
            };
            let p = pts
                .into_iter()
                .map(|(x, y)| {
                    format!(
                        "{},{}",
                        x + (i as i64 / 3 - 1) * 1400,
                        y + (i as i64 % 3 - 1) * 1400
                    )
                })
                .collect::<Vec<_>>()
                .join(" ");
            println!(r#"<polygon fill="{fill}" points="{p}"/>"#);
        }
        for (x, y) in &centers {
            println!(r##"<circle fill="#c35d20" cx="{x}" cy="{y}" r="150"/>"##);
        }
        println!(
            r#"</g>
<text y="253" font-size="21" font-weight="bold" fill="{fill}">{margin} µm reserve</text>
<text y="280" font-size="17">{web} µm minimum web</text>
</g>"#
        );
    }
    println!(
        r##"<path d="M40 645H1060" stroke="#bbc8ce"/>
<text x="550" y="674" text-anchor="middle" font-size="16">Nominal outlines and drills. Reserve includes centre translation, rotation and 25 µm local error. Sharp corners assumed.</text>
</g></svg>"##
    );
}
