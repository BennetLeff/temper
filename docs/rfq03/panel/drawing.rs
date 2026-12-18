use std::fmt::Write as _;
fn drawing() -> String {
    String::from(
        r##"<svg xmlns="http://www.w3.org/2000/svg" width="1300" height="1350" viewBox="0 0 1300 1350">
<title>Temper RFQ 03 | Proposed panel separation sites</title>
<desc>Top view of the controller, UI, and two sensor boards with solid attachment sites on their horizontal edges. Coordinate labels measure from each unit's left edge. Review only.</desc>
<style>text{font-family:Arial,Helvetica,sans-serif;fill:#19344a}.h{font-size:36px;font-weight:700}.sub{font-size:19px}.title{font-size:24px;font-weight:700}.label{font-size:16px}.tag{font-weight:700;font-size:15px;letter-spacing:1.4px}.num{text-anchor:middle;font-size:16px;font-weight:700;fill:#006f68}.ref{fill:white;text-anchor:middle;font-weight:700;font-size:2.6px}</style>
<rect width="1300" height="1350" fill="#ffffff"/>
<text x="58" y="56" class="h">Temper  /  Where to separate the panels</text>
<rect x="938" y="25" width="304" height="40" rx="6" fill="#fff1e4"/>
<text x="1090" y="51" text-anchor="middle" class="tag" style="fill:#97450e">RFQ 03 · REVIEW ONLY</text>
<text x="58" y="94" class="sub">Top view with both faces projected. Web centers are in mm from the left edge of each finished unit.</text>
<g class="label">
<rect x="58" y="119" width="20" height="15" fill="#233e57"/><text x="87" y="133">6 mm rail</text>
<rect x="218" y="119" width="20" height="15" fill="#008779"/><text x="247" y="133">5 mm solid web</text>
<rect x="429" y="119" width="20" height="15" fill="#9eb6c7"/><text x="458" y="133">Fitted part</text>
<rect x="610" y="119" width="20" height="15" fill="#d56b29"/><text x="639" y="133">Edge review</text>
<rect x="809" y="119" width="20" height="15" fill="#753996"/><text x="838" y="133">Fit after separation</text>
<rect x="1050" y="119" width="20" height="15" fill="#fff" stroke="#5f7d91"/><text x="1079" y="133">Opening</text>
</g>
<path d="M58 155H1242" stroke="#bdcdd6"/>
"##,
    )
}
fn draw(svg: &mut String, b: &Board, obs: &[Obstacle], p: &Plan) {
    let (x,y,k,units,title,desc)=match b.job {
   "r8"=>(95.,262.,5.,1,"01   Controller   /   R8-VIA","222 × 92 mm     ·     Fit J3 and J15 after separation. Keep the J4 and J13 mating areas clear."),
   "ui"=>(58.,886.,4.2,1,"02   User interface   /   K3","186 × 97 mm     ·     All parts fitted. Preserve the notch and display opening."),
   "tab"=>(905.,886.,4.2,2,"03   Sensor   /   A1-Q1","80 × 82 mm     ·     Two units, no rotation."),
   _=>unreachable!()
 };
    let w = f64::from(b.width);
    let h = b.height;
    let ph = (h + 2.) * units as f64 + 14.;
    writeln!(
        svg,
        r##"<text x="{x}" y="{}" class="title">{title}</text>
<text x="{x}" y="{}" class="label">{desc}</text>"##,
        y - 69.,
        y - 42.
    )
    .unwrap();
    for &i in &p.xs {
        let c = f64::from(i) * 0.5;
        let pos = x + (8. + c) * k;
        writeln!(svg,r##"<text class="num" x="{pos:.2}" y="{}">{c:.1}</text><path d="M{pos:.2} {}v{}" stroke="#008779" stroke-width="1.5"/>"##,y-11.,y-7.,7.).unwrap();
    }
    writeln!(svg,r##"<g transform="translate({x} {y}) scale({k})"><rect width="{}" height="{ph}" fill="#233e57"/>
 <rect x="6" y="6" width="{}" height="{}" fill="#fff"/>"##,w+16.,w+4.,ph-12.).unwrap();
    for u in 0..units {
        writeln!(svg,r##"<g transform="translate(8 {})"><rect width="{w}" height="{h}" fill="#eef4f6" stroke="#5f7d91" stroke-width=".17"/>"##,8.+u as f64*(h+2.)).unwrap();
        for i in &p.xs {
            let l = f64::from(*i) * 0.5 - 2.5;
            for (start, end) in [(-8., 0.), (h, if u == units - 1 { h + 8. } else { h + 2. })] {
                let a = if u == 1 && start < 0. { -2. } else { start };
                writeln!(
                    svg,
                    r##"<rect x="{l}" y="{a}" width="5" height="{}" fill="#008779"/>"##,
                    end - a
                )
                .unwrap();
            }
        }
        for o in obs {
            let s = &o.shape;
            let (sw, sh) = s.s.dim();
            let a = s.x - b.x;
            let c = s.y - b.y;
            let l = a - sw / 2.;
            let t = c - sh / 2.;
            if o.kind == Opening || (o.kind == Bore && o.label.starts_with("NPTH")) {
                writeln!(svg,r##"<rect x="{l:.4}" y="{t:.4}" width="{sw:.4}" height="{sh:.4}" rx="{}" stroke="#5f7d91" stroke-width=".14" fill="#fff"/>"##,s.s.r).unwrap();
            } else if o.kind == Part {
                let id = o.label.split_whitespace().next().unwrap();
                let risk = l.min(t).min(w - l - sw).min(h - t - sh) < 2.5
                    || (b.job == "r8" && matches!(id, "D5" | "C45" | "R75"));
                let color = if bit(b.job, o) & p.late != 0 {
                    "#753996"
                } else if risk {
                    "#d56b29"
                } else {
                    "#9eb6c7"
                };
                writeln!(svg,r##"<rect x="{l:.4}" y="{t:.4}" width="{sw:.4}" height="{sh:.4}" fill="{color}" stroke="#fff" stroke-width=".08"/>"##).unwrap();
                if (b.job == "r8" && matches!(id, "J3" | "J4" | "J13" | "J15"))
                    || (b.job == "ui" && id == "J7")
                    || (b.job == "tab" && id == "J9")
                {
                    writeln!(
                        svg,
                        r##"<text x="{a:.4}" y="{:.4}" class="ref">{id}</text>"##,
                        c + 0.9
                    )
                    .unwrap();
                }
            }
        }
        svg.push_str("</g>\n");
    }
    svg.push_str("</g>\n");
}
fn finish(svg: &mut String) {
    svg.push_str(r##"<path d="M58 758H1242" stroke="#bdcdd6"/>
<text x="905" y="1263" class="label">The middle row of webs is shared.</text>
<text x="905" y="1289" class="label">The routed gaps are 2 mm wide.</text>
<text x="58" y="1330" class="label">Geometric study only. Tool paths, tooling holes, fiducials, clamps and residual edges require the factory drawing. Do not fabricate.</text>
</svg>
"##);
    fs::write("separation.svg", svg).unwrap();
}
