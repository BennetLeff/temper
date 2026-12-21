//! Plan view only. The body and wire widths are sensitivity envelopes, not solids.
use super::{eq, write, Design};
pub fn draw(b: &Design) {
    let line = b.pin("J1", "1", "ac_l_in");
    let neutral = b.pin("J1", "2", "ac_n_in");
    let mov = b.pin("RV1", "1", "l_f");
    eq(line.x, 280.955, "J1 inlet axis");
    eq(line.y, 7.5, "J1 inlet Y");
    eq(mov.x, 276.5, "RV1 X");
    eq(mov.y, 24.251, "RV1 Y");
    // Cavity face inferred from installed KiCad model, rounded to manufacturer dimensions.
    let x = |a: f64| (a - 265.) * 12. + 40.;
    let y = |a: f64| a * 12. + 110.;
    let lx = x(line.x);
    let nx = x(neutral.x);
    let py = y(line.y);
    let jl = x(line.x - 2.54);
    let jt = y(line.y - 5.9);
    let face = y(line.y + 5.3);
    let rv = y(mov.y + 3.75 - 11.5);
    let left = x(mov.x - 4.5);
    let right = x(mov.x + 4.5);
    let mx = x(mov.x);
    let p1 = y(mov.y);
    let p2 = y(mov.y + 7.5);
    let space = (rv - face) / 12.;
    let side = (right - lx) / 12.;
    let wire = lx - 18.;
    let contact = right - wire;
    let height = y(39.) - face;
    let overlap = y(39.) - rv;
    let pitch = line.x - mov.x;
    let edge = 290. - neutral.x - 2.54;
    let doc = format!(
        r##"<svg xmlns="http://www.w3.org/2000/svg" width="1050" height="690" viewBox="0 0 1050 690">
<rect width="1050" height="690" fill="#f7f8f6"/>
<g font-family="Helvetica,Arial,sans-serif" fill="#192f3b">
<text x="40" y="39" font-size="14" font-weight="700" fill="#346b69" letter-spacing="2">TEMPER     /     BENCH 1     •     U858     /     ASSEMBLY REVIEW</text>
<text x="39" y="79" font-size="32" font-weight="700">J1 wire access beside RV1</text>
<rect x="40" y="110" width="300" height="516" fill="#e4eceb"/>
<path d="M40 110H340V626" fill="none" stroke="#34505b" stroke-width="2"/>
<g font-size="13" fill="#48626a"><text x="50" y="133">Top edge</text>
<text x="359" y="218" transform="rotate(90 359 218)">Right edge</text></g>
<rect x="{jl}" y="{jt}" width="121.92" height="134.4" rx="3" stroke="#254e59" fill="#32656d"/>
<g font-size="16" fill="white" text-anchor="middle"><text x="{lx}" y="159">L</text><text x="{nx}" y="159">N</text><text x="122" y="197" fill="#214551" font-size="19" font-weight="700">J1</text></g>
<g fill="#eff5f4" stroke="#173e4e" stroke-width="3"><circle cx="{lx}" cy="{py}" r="8"/><circle cx="{nx}" cy="{py}" r="8"/></g>
<rect x="{left}" y="{rv}" width="108" height="276" rx="2" fill="#ffebc7" stroke="#a9690a" stroke-width="1.5"/>
<g fill="white" stroke="#a9690a" stroke-width="2"><circle cx="{mx}" cy="{p1}" r="7.2"/><circle cx="{mx}" cy="{p2}" r="7.2"/></g>
<g font-size="15" fill="#875408" text-anchor="middle"><text x="{mx}" y="348" font-weight="700">RV1</text><text x="{mx}" y="546">9 × 23 mm</text></g>
<rect x="{wire}" y="{face}" width="36" height="{height}" fill="#5998bd" opacity=".26"/>
<rect x="{wire}" y="{rv}" width="{contact}" height="{overlap}" fill="#c34e32" opacity=".86"/>
<path d="M{lx} {face}V578 M{nx} {face}V578" stroke="#244a60" stroke-width="1.5" stroke-dasharray="5 5"/>
<path d="M122 {face}H270 M122 {rv}H{left} M130 {face}V{rv}" stroke="#43535a" fill="none"/>
<text x="50" y="293" font-size="15">{space:.2} mm</text>
<path d="M50 595h60m-60 -4v8m60 -8v8" stroke="#172d35" stroke-width="2"/>
<text x="51" y="616" font-size="13">5 mm</text>
<g font-size="18">
<text x="401" y="138" font-size="15" font-weight="700" fill="#526872" letter-spacing="1.7">01    /    BOARD GEOMETRY</text>
<text x="401" y="172">J1.1 lies {pitch:.3} mm to the right of the RV1 pin axis.</text>
<text x="401" y="201">The line wire exits toward the board interior in the</text>
<text x="401" y="228">KiCad model. The housing leaves {edge:.3} mm at the right edge.</text>
<line x1="401" x2="1007" y1="252" y2="252" stroke="#cad3d2"/>
<text x="401" y="288" font-size="15" font-weight="700" fill="#a43e28" letter-spacing="1.7">02    /    POSSIBLE INTERFERENCE</text>
<text x="401" y="322">The maximum centered MOV envelope reaches {side:.3} mm</text>
<text x="401" y="350">past the line axis. The red strip shows the overlap with a</text>
<text x="401" y="378">straight 3 mm example wire. Actual wire size is open.</text>
<text x="401" y="418">Only {space:.2} mm separates the entry face and the envelope.</text>
<line x1="401" x2="1007" y1="446" y2="446" stroke="#cad3d2"/>
<text x="401" y="482" font-size="15" font-weight="700" fill="#346b69" letter-spacing="1.7">03    /    CHECK BEFORE ASSEMBLY</text>
<text x="401" y="518">Fit the actual formed MOV, terminal and insulated lead.</text>
<text x="401" y="546">Check insertion, bend radius, strain relief and tool access.</text>
<text x="401" y="574">Resolve the terminal current rating independently.</text>
</g>
<text x="40" y="665" font-size="14" fill="#4b6069">Component side   •   Dimensions in mm   •   Other parts omitted   •   Projection only. Lead forming and height can change the result.</text>
</g></svg>
"##
    );
    write("Entry.svg", doc).unwrap();
}
