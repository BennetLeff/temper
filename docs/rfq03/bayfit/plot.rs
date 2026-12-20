// Top-view projections in power PCB coordinates. Color only verified solid hits.
use std::{fmt::Write, fs};
fn main() {
    let mut s = String::from(
        r##"<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="990" viewBox="0 0 1280 990">
<title>Temper — R43 assembly conflicts and low-B routing experiment</title>
<rect width="1280" height="990" fill="#f6f6f1"/>
<g font-family="Helvetica, Arial, sans-serif" fill="#173748">
<text x="55" y="49" font-size="30" font-weight="bold">The filled cutout occupies the controller bay</text>
<text x="1225" y="46" text-anchor="end" font-size="15" font-weight="bold" fill="#a73828">OFFLINE STUDY  /  DO NOT BUILD</text>
<text x="55" y="82" font-size="18">R43 mounting positions  ·  U824 board at Z 26 mm  ·  R8-VIA at Z 23 mm  ·  Top view of the front edge</text>
<g transform="translate(55 108) scale(3.7) translate(0 -128)">
<rect y="128" width="290" height="62" fill="#dfe7ea" stroke="#355468" stroke-width=".55"/>
<rect x="91" y="140" width="199" height="50" fill="#ffe9ca"/>
<rect x="103" y="146" width="206" height="76" fill="#a6dcd2" fill-opacity=".68" stroke="#177466" stroke-width=".65"/>
<path d="M91 190V140H290" fill="none" stroke="#765628" stroke-width=".7" stroke-dasharray="2 1.25"/>
<rect x="201" y="141.725" width="64" height="2.575" fill="#703565"/>
<path d="M233 143V135H218" fill="none" stroke="#703565" stroke-width=".4"/>
<text x="216" y="136.5" font-size="4.2" fill="#703565" text-anchor="end">J13 insulating barrier</text>
<text x="6" y="136" font-size="4.4" font-weight="bold">POWER BOARD</text>
<text x="100" y="137" font-size="4.1" fill="#765628">Former edge</text>
<text x="6" y="183" font-size="4.4">Original extension</text>
<text x="108" y="217" font-size="4.4" font-weight="bold" fill="#10564b">R8-VIA CONTROLLER</text>
"##,
    );
    let fit = fs::read_to_string("Temper-Unified-Study/fit.tsv").unwrap();
    let ctrl = fs::read_to_string("Temper-Unified-Study/ctrl.tsv").unwrap();
    let mut hits = 0;
    for line in ctrl.lines() {
        let t: Vec<_> = line.split_whitespace().collect();
        let r = t[1];
        if !fit
            .lines()
            .any(|s| s.starts_with(&format!("original\tpower/PCB\tctrl/{r}\t0.00000\t")))
        {
            continue;
        }
        hits += 1;
        let a = |i: usize| t[i].parse::<f64>().unwrap();
        let (x, y, w, h) = (a(2) + 83., 126. - a(6), a(5) - a(2), a(6) - a(3));
        writeln!(s,r##"<rect x="{x:.3}" y="{y:.3}" width="{w:.3}" height="{h:.3}" rx=".32" fill="#bf452e" stroke="#873420" stroke-width=".15"><title>R8-VIA {r}</title></rect>"##).unwrap();
    }
    assert_eq!(hits, 54);
    s.push_str(r##"<rect x="158.065" y="142.535" width="10.96" height="8.9" stroke="#153960" stroke-width=".8" fill="none"/>
<path d="M163.545 142.535V133H157" fill="none" stroke="#153960" stroke-width=".4"/>
<text x="155.5" y="134.4" text-anchor="end" font-size="4.25" font-weight="bold">U70</text>
</g>
<rect x="55" y="478" width="15" height="15" rx="2" fill="#bf452e"/>
<text x="81" y="492" font-size="17">54 controller parts intersect the PCB. Red shows the full box of each affected STEP part.</text>
<text x="1225" y="492" text-anchor="end" font-size="17" font-weight="bold">53 remain after a 2.5 mm shift</text>
<path d="M55 516H1225" stroke="#b4c7c8"/>
<text x="55" y="557" font-size="26" font-weight="bold">Low-B PWM routing on the bench outline</text>
<text x="55" y="588" font-size="17">Same scale  ·  J4.8 to U65 in blue  ·  U65 to U2.2 in amber  ·  Circles mark vias  ·  Both outer layers and all branches</text>
"##);
    let paths = fs::read_to_string("paths.tsv").unwrap();
    for (dir, x, title) in [
        ("Temper-Unified-Study", 55, "U824"),
        ("trial", 655, "Placement trial"),
    ] {
        let paths: Vec<_> = paths
            .lines()
            .find(|l| l.starts_with(&format!("{dir}\tlb\t")))
            .unwrap()
            .split_whitespace()
            .collect();
        writeln!(
            s,
            r##"<rect x="{x}" y="611" width="570" height="305" rx="8" fill="#fff" stroke="#ccd7db"/>
<text x="{}" y="643" font-size="19" font-weight="bold">{title}</text>
<text x="{}" y="643" text-anchor="end" font-size="17">{} mm  /  {} vias</text>
<g transform="translate({} 660) scale(3.8) translate(-8 -50)">"##,
            x + 18,
            x + 550,
            paths[9],
            paths[10],
            x + 33
        )
        .unwrap();
        // Orient the original board front edge to the right for the path inset.
        for pass in 0..3 {
            for row in fs::read_to_string(format!("{dir}/placed")).unwrap().lines() {
                let t: Vec<_> = row.split_whitespace().collect();
                let n = |i: usize| t[i].parse::<f64>().unwrap();
                if pass == 0
                    && t[0] == "B"
                    && matches!(t[1], "J4" | "U2" | "U65" | "R158" | "C175" | "U53" | "U68")
                {
                    let (a, b, w, h) = (n(3) - 42., n(2) + 45., n(5) - n(3), n(4) - n(2));
                    writeln!(s,r##"<rect x="{a}" y="{b}" width="{w}" height="{h}" rx=".5" fill="#dce4e6"/>"##).unwrap();
                    if matches!(t[1], "J4" | "U2" | "U65") {
                        writeln!(s,r##"<text x="{}" y="{}" font-size="3.65" font-weight="bold" text-anchor="middle">{}</text>"##,a+w/2.-if t[1]=="U65" {6.}else{0.},b-1.4,t[1]).unwrap();
                    }
                }
                if t[0] != "T" || !matches!(t[1], "pwm_lb" | "g_lb") {
                    continue;
                }
                let c = if t[1] == "pwm_lb" {
                    "#1166ab"
                } else {
                    "#b86004"
                };
                let (a, b) = (n(4) - 42., n(3) + 45.);
                if pass == 2 && t[2] == "X" {
                    writeln!(s,r##"<circle cx="{a}" cy="{b}" r=".74" fill="white" stroke="{c}" stroke-width=".42"/>"##).unwrap();
                } else if pass == 1 && t[2] != "X" {
                    writeln!(s,r##"<path d="M{a} {b}L{} {}" fill="none" stroke="{c}" stroke-linecap="round" stroke-width=".64"/>"##,n(6)-42.,n(5)+45.).unwrap();
                }
            }
        }
        s.push_str("</g>\n");
    }
    s.push_str(r##"<text x="55" y="956" font-size="17">Numbers follow the pin-to-pin centerlines, excluding branches, barrel lengths and logic delay. The enclosure conflicts remain.</text>
</g></svg>"##);
    print!("{s}");
}
