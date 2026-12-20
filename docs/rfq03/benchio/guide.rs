// Probe locations come from KiCad exports. Draw both sides in the same board frame.
use std::{collections::BTreeMap, fmt::Write, fs};
type XY = (f64, f64);
type Box2 = (f64, f64, f64, f64);
type Parts<'a> = BTreeMap<&'a str, Box2>;
struct Probe<'a> {
    id: &'a str,
    net: &'a str,
    side: &'a str,
    xy: XY,
}
fn number(s: &str) -> f64 {
    s.parse().unwrap()
}
fn project(o: XY, k: f64, xy: XY) -> XY {
    (o.0 + k * xy.0, o.1 + k * xy.1)
}
fn panel(doc: &mut String, (x, y, w, h): Box2, color: &str) {
    writeln!(
        doc,
        r#"<rect x="{x:.2}" y="{y:.2}" width="{w:.2}" height="{h:.2}" rx="4" fill="{color}"/>"#
    )
    .unwrap();
}
fn text(doc: &mut String, (x, y): XY, label: &str, style: &str) {
    writeln!(
        doc,
        r#"<text x="{x:.2}" y="{y:.2}" class="{style}">{label}</text>"#
    )
    .unwrap();
}
fn mark(doc: &mut String, probe: &Probe, xy: XY, r: f64) {
    let (x, y) = xy;
    let color = if probe.side == "F" {
        "#057667"
    } else {
        "#ba4a10"
    };
    writeln!(doc,r#"<circle cx="{x:.2}" cy="{y:.2}" r="{r:.1}" fill="{color}" stroke="white" stroke-width="1.4"/>"#).unwrap();
}
fn draw_part(doc: &mut String, rect: Box2, name: &str, o: XY, k: f64) {
    let (a, b, c, d) = rect;
    let (x, y) = project(o, k, (a, b));
    let (w, h) = ((c - a) * k, (d - b) * k);
    panel(doc, (x, y, w, h), "#d9e3e9");
    if w > 25. && h > 15. {
        text(doc, (x + w / 2., y + h / 2. + 5.), name, "chip");
    }
}
// A branch-free pad must overlay an existing track on its original layer.
fn inline(p: &Probe, old: &str) -> bool {
    old.lines().filter(|s| s.starts_with("T ")).any(|s| {
        let t: Vec<_> = s.split_whitespace().collect();
        if (t[1], t[2]) != (p.net, p.side) {
            return false;
        }
        let (x, y) = (number(t[3]), number(t[4]));
        let (dx, dy) = (number(t[5]) - x, number(t[6]) - y);
        let (u, v) = (p.xy.0 - x, p.xy.1 - y);
        let a = (u * dx + v * dy) / (dx * dx + dy * dy);
        (0.0..=1.).contains(&a) && (u - a * dx).hypot(v - a * dy) <= number(t[7]) / 2.
    })
}
fn main() {
    let old = fs::read_to_string("Temper-Bench1-Copper-Study/placed").unwrap();
    let actual = fs::read_to_string("trial/placed").unwrap();
    let mut boxes = Parts::new();
    let mut pads = BTreeMap::new();
    for line in actual.lines() {
        let t: Vec<_> = line.split_whitespace().collect();
        match t[0] {
            "B" => {
                boxes.insert(
                    t[1],
                    (number(t[2]), number(t[3]), number(t[4]), number(t[5])),
                );
            }
            "P" => {
                pads.insert(t[2], (t[1], t[3], (number(t[4]), number(t[5]))));
            }
            _ => (),
        }
    }
    let routes = fs::read_to_string("trial/route.tsv").unwrap();
    let mut probes = vec![];
    for line in include_str!("probes.tsv").lines() {
        let t: Vec<_> = line.split_whitespace().collect();
        let id = t[0];
        let (net, side, xy) = pads[format!("{id}.1").as_str()];
        assert_eq!((net, side, xy), (t[1], t[4], (number(t[2]), number(t[3]))));
        let p = Probe { id, net, side, xy };
        if t[5] == "inline" {
            assert!(inline(&p, &old), "{id}");
            assert!(!routes
                .lines()
                .any(|s| s.split_whitespace().next() == Some(net)));
        }
        probes.push(p);
    }
    assert_eq!(probes.len(), 10);
    let mut report = String::from("net\ttree_mm\tvias\n");
    for name in ["window", "hold_a", "fire_a", "hold_b", "fire_b"] {
        for net in [format!("j11_{name}"), name.into()] {
            let (mut total, mut vias) = (0., 0);
            for line in routes.lines() {
                let t: Vec<_> = line.split_whitespace().collect();
                if t[0] != net {
                    continue;
                }
                if t[1] == "V" {
                    vias += 1;
                } else {
                    total += (number(t[4]) - number(t[2])).hypot(number(t[5]) - number(t[3]));
                }
            }
            assert!(total > 0.);
            if net.starts_with("j11_") {
                assert_eq!(vias, 0);
            }
            writeln!(report, "{net}\t{total:.3}\t{vias}").unwrap();
        }
    }
    fs::write("commands.tsv", report).unwrap();
    let mut doc = String::from(
        r##"<svg xmlns="http://www.w3.org/2000/svg" width="1360" height="958" viewBox="0 0 1360 958">
<title>Bench 1 probe locator, front coordinate frame</title>
<style>
text{font-size:17px;font-family:Helvetica,Arial,sans-serif;fill:#1d3547}
.title{font-weight:700;font-size:36px}
.over{font-size:14px;font-weight:700;letter-spacing:1.6px;fill:#536e80}
.label{font-weight:700;font-size:19px}
.hint{font-size:15px;fill:#456376}
.chip{font-size:14px;font-weight:700;text-anchor:middle;fill:#526c7a}
.tp{font-weight:700;font-size:16px}
.num{font-size:16px;font-family:Menlo,monospace;text-anchor:end}
.F,.B{font-weight:700;font-size:16px}
.F{fill:#057667}.B{fill:#ba4a10}
</style>
<rect width="1360" height="958" fill="#f2f5f5"/>
<text x="40" y="34" class="over">TEMPER   /   BENCH 1      •      DESIGN REVIEW ONLY</text>
<text x="38" y="80" class="title">Scope pad locations</text>
<text x="742" y="48" class="F">●   Front</text>
<text x="855" y="48" class="B">●   Back</text>
<text x="742" y="78" class="hint">Front view for both sides. X increases right and Y increases down.</text>
"##,
    );
    panel(&mut doc, (34., 108., 681., 486.), "white");
    panel(&mut doc, (735., 108., 591., 486.), "white");
    text(
        &mut doc,
        (55., 141.),
        "290 × 190 mm    /    board coordinates",
        "label",
    );
    let o = (62., 163.);
    let k = 2.13;
    panel(&mut doc, (o.0, o.1, 290. * k, 190. * k), "#eaf1f4");
    for (&name, &rect) in &boxes {
        if name.starts_with("TP") || name.starts_with("FID") {
            continue;
        }
        let (x, y) = project(o, k, (rect.0, rect.1));
        panel(
            &mut doc,
            (x, y, k * (rect.2 - rect.0), k * (rect.3 - rect.1)),
            "#dce6eb",
        );
    }
    for name in ["J11", "J12", "J4", "PS1", "PS2"] {
        draw_part(&mut doc, boxes[name], name, o, k);
    }
    for (n, x, y, w, h) in [
        ("A", 21., 43., 71., 37.),
        ("B", 77., 141., 22., 18.),
        ("C", 206., 157., 21., 19.),
    ] {
        let (x, y) = project(o, k, (x, y));
        let (w, h) = (w * k, h * k);
        writeln!(doc,r##"<rect x="{x:.2}" y="{y:.2}" width="{w:.2}" height="{h:.2}" fill="none" stroke="#456376" stroke-width="1.4" stroke-dasharray="5 3"/>"##).unwrap();
        text(&mut doc, (x - 20., y + 16.), n, "label");
    }
    for p in &probes {
        mark(&mut doc, p, project(o, k, p.xy), 3.);
    }
    for (x, s) in [
        (758., "PAD"),
        (840., "SIGNAL"),
        (1045., "SIDE"),
        (1132., "X  mm"),
        (1242., "Y  mm"),
    ] {
        text(&mut doc, (x, 145.), s, "over");
    }
    for (i, p) in probes.iter().enumerate() {
        let y = 185. + 41. * i as f64;
        if i % 2 == 0 {
            panel(&mut doc, (747., y - 26., 566., 37.), "#f3f7f8");
        }
        text(&mut doc, (758., y), p.id, "tp");
        let key = match p.net {
            "leg_a-driver_dis" => "DIS_A".into(),
            "leg_b-driver_dis" => "DIS_B".into(),
            n => n.to_uppercase(),
        };
        text(&mut doc, (840., y), &key, "");
        text(
            &mut doc,
            (1045., y),
            if p.side == "B" { "Back" } else { "Front" },
            p.side,
        );
        text(&mut doc, (1195., y), &format!("{:.3}", p.xy.0), "num");
        text(&mut doc, (1297., y), &format!("{:.3}", p.xy.1), "num");
    }
    for (ix, name, refs, scale, left, top) in [
        (0, "A    Gate and driver disable", "U1 U2", 5.65, 22., 43.),
        (1, "B    Current detection", "U84 U88 U95", 15.6, 77., 143.),
        (2, "C    Bus observer", "U71", 12.2, 201., 157.8),
    ] {
        let x = 34. + ix as f64 * 437.;
        panel(&mut doc, (x, 612., 418., 277.), "white");
        text(&mut doc, (x + 20., 646.), name, "label");
        let o = (x + 15. - left * scale, 663. - top * scale);
        for r in refs.split_whitespace() {
            draw_part(&mut doc, boxes[r], r, o, scale);
        }
        for (i, p) in probes.iter().enumerate() {
            let (group, dx, dy) = match i {
                0 => (0, 14., 5.),
                1 => (0, -56., 27.),
                2 => (0, 14., 5.),
                3 => (2, -82., 5.),
                4 => (2, -82., 5.),
                5 => (2, -82., 5.),
                6 => (1, -60., 3.),
                7 => (1, -62., 27.),
                8 => (2, -82., 5.),
                9 => (1, 15., 27.),
                _ => unreachable!(),
            };
            if ix != group {
                continue;
            }
            let (a, b) = project(o, scale, p.xy);
            let (tx, ty) = (a + dx, b + dy);
            let (cx, cy) = (tx + if dx < 0. { 44. } else { -3. }, ty - 5.);
            writeln!(doc,r##"<path d="M{a:.2} {b:.2} L{cx:.2} {cy:.2}" stroke="#708595" stroke-width="1.2"/>"##).unwrap();
            mark(&mut doc, p, (a, b), 6.);
            text(&mut doc, (tx, ty), p.id, p.side);
        }
    }
    text(&mut doc,(40.,929.),"Selected landmarks only. Pads enlarged for visibility. TP55 observes U95 only. TP56 and TP57 are logic returns. No connection or power authorization.","hint");
    fs::write("probes.svg", doc + "</svg>\n").unwrap();
}
