// One page, projected from above. Only the two pin diagrams use expanded pitch.
use super::*;
pub fn draw(geo: &str, pins: &Map<String, &str>) {
    let mut page = String::from(
        r##"<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="1420" viewBox="0 0 1100 1420" font-family="Arial, Helvetica, sans-serif" fill="#162c40">
<title>Bench 1 • U858 connector and probe locator</title>
<rect width="1100" height="1420" fill="white"/>
<path d="M48 40H1052" stroke="#006f70" stroke-width="7"/>
<text x="48" y="79" font-size="18" font-weight="bold" fill="#006f70" letter-spacing="2">TEMPER    /    BENCH 1    •    U858</text>
<text x="1052" y="79" text-anchor="end" font-size="18" font-weight="bold" fill="#a93420">UNPOWERED INSPECTION ONLY</text>
<text x="48" y="138" font-size="46" font-weight="bold">Connector and probe locator</text>
<text x="48" y="176" font-size="21">Component side up. X right, Y down from the upper left in mm. Both bottom pads are projected.</text>
<rect x="48" y="212" width="580" height="380" fill="#f0f5f8" stroke="#305571" stroke-width="2"/>
<path d="M148 212v380M248 212v380M348 212v380M448 212v380M548 212v380M48 312h580M48 412h580M48 512h580" stroke="#cedee6" stroke-dasharray="4 6"/>
<rect x="217" y="213" width="115" height="65" fill="#fbe3d9" stroke="#a93420"/>
<g font-size="17" font-weight="bold">
<text x="222" y="299" fill="#a93420">Stud detail ↓</text>
<text x="375" y="263">PS2</text>
<text x="234" y="558">J11</text><text x="354" y="558">J12</text>
<text x="132" y="368">48</text><text x="77" y="325">50</text><text x="190" y="323">49</text>
<text x="215" y="502">54 / 55 / 57</text><text x="485" y="549">51–53 / 56</text>
</g>
<text x="48" y="621" font-size="17">290 × 190 mm    •    Gray rings mark the seven mounting holes.</text>
<text x="665" y="230" font-size="23" font-weight="bold">Probe centres</text>
<path d="M665 281H1052" stroke="#acbfca"/>
<g font-size="16" font-weight="bold"><text x="665" y="270">Pad</text><text x="726" y="270">Net</text><text x="932" y="270" text-anchor="end">X</text><text x="1018" y="270" text-anchor="end">Y</text><text x="1030" y="270">Side</text></g>
<text x="665" y="621" font-size="17">T = top    /    B = bottom    •    TP55 is trial only.</text>
<path d="M48 652H1052" stroke="#acbfca"/>
<text x="48" y="697" font-weight="bold" font-size="26">Stud detail</text>
<text x="665" y="697" font-weight="bold" font-size="26" fill="#a93420">Hazardous conductors</text>
<path d="M48 721H628" stroke="#243e55" stroke-width="3"/>
<text x="48" y="745" font-size="16">TOP EDGE</text>
<g font-size="20">
<text x="665" y="753">J14 is filtered line upstream of K1.</text>
<text x="665" y="787">J13 returns from K2 to the bridge.</text>
<text x="665" y="839">Keep lug barrels restrained and</text>
<text x="665" y="869">insulated. The view shows centres</text>
<text x="665" y="899">only. No links are implied.</text>
<text x="665" y="951">An open contactor cannot establish</text>
<text x="665" y="981">absence of voltage.</text></g>
<path d="M48 1010H1052" stroke="#acbfca"/>
<text x="48" y="1056" font-size="25" font-weight="bold">J11   /   3.3 V logic</text>
<text x="600" y="1056" font-size="25" font-weight="bold">J12   /   Floating field</text>
<text x="600" y="1100" font-size="20" fill="#a93420" font-weight="bold">4 = supply +24 V     •     5 = field return</text>
<text x="600" y="1132" font-size="18">Keep field return separate from SELV ground.</text>
<text x="600" y="1162" font-size="18">NC A and NC B are mirror circuits.</text>
<path d="M48 1271H547M600 1271H1052" stroke="#243e55" stroke-width="3"/>
<text x="48" y="1300" font-size="16">BOTTOM EDGE    •    Top view of board pins. Verify mating-face numbering independently.</text>
<path d="M48 1322H1052" stroke="#acbfca"/>
<text x="48" y="1362" font-weight="bold" font-size="18">Use Pad-map.csv and Harness.tsv for the full pin list. This sheet has no fabrication scale.</text>
<text x="48" y="1393" font-size="16" fill="#506879">Source PCB e1096a6371bdfbc2eec64a367dad9796b9e3469f42f9ab0b9ce8e3aa52119780</text>
"##,
    );
    let mut count = 0;
    for r in table(geo).filter(|r| r[0] == "f") {
        let id = r[1];
        let (a, b) = (mm(num(r[4])), mm(num(r[5])));
        let (x, y) = (48. + 2. * a, 212. + 2. * b);
        if id.starts_with('H') {
            writeln!(page,r##"<circle cx="{x}" cy="{y}" r="5" fill="white" stroke="#8494a4" stroke-width="2"/>"##).unwrap();
        } else if let Some(k) = id
            .strip_prefix("TP")
            .and_then(|s| s.parse::<usize>().ok())
            .filter(|i| (48..=57).contains(i))
        {
            let (side, color) = if r[7] == "True" {
                ("B", "#754f9c")
            } else {
                ("T", "#006f70")
            };
            let row = 306 + 31 * (k - 48);
            let net = match pins[&format!("{id}.1")] {
                "leg_a-driver_dis" => "DIS_A",
                "leg_b-driver_dis" => "DIS_B",
                n => n,
            }
            .to_uppercase();
            assert!(net.chars().all(|c| c.is_ascii_alphanumeric() || c == '_'));
            writeln!(page,r##"<circle cx="{x}" cy="{y}" r="3.6" stroke="white" fill="{color}"/>
<g font-size="16"><text x="665" y="{row}" fill="{color}" font-weight="bold">{id}</text><text x="726" y="{row}">{net}</text><text x="932" y="{row}" text-anchor="end">{a:.3}</text><text x="1018" y="{row}" text-anchor="end">{b:.3}</text><text x="1044" y="{row}" text-anchor="middle" fill="{color}" font-weight="bold">{side}</text></g>"##).unwrap();
            count += 1;
        } else if matches!(id, "J7" | "J8" | "J9" | "J10" | "J13" | "J14") {
            let (u, v) = (48. + (a - 84.) * 10., 721. + b * 9.);
            let net = pins[&format!("{id}.1")].to_uppercase();
            writeln!(page,r##"<circle cx="{x}" cy="{y}" r="5" fill="#a93420"/>
<g transform="translate({u} {v})" text-anchor="middle" font-weight="bold"><circle r="24" fill="#992e1d"/><text y="6" fill="white" font-size="18">{id}</text><text y="46" font-size="16">{net}</text></g>"##).unwrap();
            count += 1;
        }
    }
    for r in table(geo).filter(|r| r[0] == "p" && matches!(r[1], "PS2" | "J11" | "J12")) {
        let (a, b) = (mm(num(r[3])), mm(num(r[4])));
        let (x, y) = (48. + 2. * a, 212. + 2. * b);
        if r[1] == "PS2" {
            let fill = if r[2].is_empty() { "white" } else { "#345a72" };
            writeln!(
                page,
                r##"<circle cx="{x}" cy="{y}" r="3.5" fill="{fill}" stroke="#345a72"/>"##
            )
            .unwrap();
            continue;
        }
        if r[2].is_empty() {
            continue;
        }
        let p = r[2];
        let (u, v, name, color) = if r[1] == "J11" {
            (
                89. + (a - 97.) * 27.8,
                1107. + (b - 181.5) * 32.,
                match r[10] {
                    "selv_gnd" => "GND",
                    "sense_ct" => "S_CT",
                    "sense_a" => "S_A",
                    "sense_b" => "S_B",
                    "sense_bus" => "S_BUS",
                    n => n.strip_prefix("j11_").unwrap(),
                },
                "#204868",
            )
        } else {
            let label = match p {
                "1" => "K1 +",
                "2" => "Sink A",
                "3" => "NC A",
                "4" => "+24 V",
                "5" => "RET",
                "6" => "K2 +",
                "7" => "Sink B",
                "8" => "NC B",
                _ => unreachable!(),
            };
            (
                625. + (a - 154.) * 23.,
                1203.,
                label,
                if matches!(p, "4" | "5") {
                    "#a93420"
                } else {
                    "#006f70"
                },
            )
        };
        let label = name.to_uppercase();
        writeln!(page,r##"<circle cx="{x}" cy="{y}" r="2" fill="{color}"/>
<g transform="translate({u} {v})" font-weight="bold" text-anchor="middle"><circle r="21" fill="{color}"/><text y="7" fill="white" font-size="20">{p}</text><text y="46" font-size="14" fill="{color}">{label}</text></g>"##).unwrap();
        count += 1;
    }
    assert_eq!(count, 36);
    page.push_str("</svg>\n");
    write("assembly/Connectors.svg", page).unwrap();
}
