//! U16 open with sustained bias. Sensitivity study, no release criterion.
use std::fmt::Write;
use std::fs;
use std::process::Command;

struct Test {
    span: f64,
    active: bool,
    r: f64,
    threshold: f64,
    other: f64,
    step_us: u32,
}

fn run(c: &Test, id: &str, chart: &mut String, color: Option<&str>) -> (String, f64, f64) {
    let stop = if c.active { 1.5 } else { 8. };
    let pop = i32::from(c.active);
    fs::write(
        "case.inc",
        format!(
            ".param span={} ron={} uv={} step={}u stop={stop} pop={pop} rest={}m\n",
            c.span, c.r, c.threshold, c.step_us, c.other
        ),
    )
    .unwrap();
    if std::path::Path::new("trace.dat").exists() {
        fs::remove_file("trace.dat").unwrap();
    }
    let job = Command::new("ngspice")
        .args(["-n", "-b", "open.cir"])
        .output()
        .unwrap();
    let log = format!(
        "{}{}",
        String::from_utf8_lossy(&job.stdout),
        String::from_utf8_lossy(&job.stderr)
    );
    assert!(
        job.status.success()
            && log.contains("No. of Data Rows")
            && !["error", "warning", "failed", "aborted"]
                .iter()
                .any(|w| log.to_lowercase().contains(w)),
        "{id} {log}"
    );
    let trace = fs::read_to_string("trace.dat").unwrap();
    let mut t_last = -1.;
    let mut v_last = 0.;
    let mut hot_last = 0.;
    let mut max_cap: f64 = 0.;
    let mut hot_drop = None;
    let mut cap_at_drop = 0.;
    let mut over = None;
    let mut min_vin = c.span;
    let mut path = String::new();
    let mut next = 0.;
    let event = 0.00100055;
    for (i, row) in trace.lines().enumerate() {
        let mut f = row.split_whitespace().map(|x| x.parse::<f64>().unwrap());
        let [t, k, a, b, hot] = std::array::from_fn(|_| f.next().unwrap());
        assert!(
            f.next().is_none()
                && [t, k, a, b, hot].iter().all(|x| x.is_finite())
                && t > t_last
                && (a - b).abs() < 1e-6
                && a > 1.99,
            "invalid trace {id}"
        );
        if i == 0 {
            assert!(
                t == 0. && (a - 2.0088).abs() < 0.0001 && (hot - 5. * f64::from(pop)).abs() < 0.005,
                "initial state {id}"
            );
        } else {
            assert!(t - t_last <= c.step_us as f64 * 1.001e-6, "missing samples");
        }
        t_last = t;
        if t < event {
            continue;
        }
        v_last = a;
        hot_last = hot;
        min_vin = min_vin.min(c.span - k);
        let elapsed = t - event;
        if hot < 0.3945 * 11.5 && c.active && hot_drop.is_none() {
            hot_drop = Some(elapsed);
            cap_at_drop = a;
        }
        if a >= 16. {
            over.get_or_insert(elapsed);
        }
        max_cap = max_cap.max(a);
        if color.is_some() && elapsed >= next {
            let x = 84. + 810. * elapsed / 1.5;
            let y = 460. - a * 20.;
            write!(path, "{x:.2},{y:.2} ").unwrap();
            next += 0.0025;
        }
    }
    assert!((t_last - stop).abs() < 1e-8, "incomplete run {id}");
    if !c.active {
        let gu = 2. / 4990.;
        let gd = 1. / 16200. + 1. / 14420. + 1. / 17680. + 2. / 10000.;
        assert!(
            (v_last - c.span * gu / (gu + gd)).abs() < 0.0001,
            "passive control"
        );
    }
    if let Some(stroke) = color {
        writeln!(
            chart,
            r#"<polyline stroke="{stroke}" stroke-width="3.3" fill="none" points="{path}"/>"#
        )
        .unwrap();
        if let Some(at) = hot_drop {
            writeln!(chart,r#"<circle cx="{:.2}" cy="{:.2}" r="5" fill="white" stroke="{stroke}" stroke-width="2.5"/>"#,84.+540.*at,460.-20.*cap_at_drop).unwrap();
        }
    }
    let ms = |v: Option<f64>| v.map_or("-".to_string(), |t| format!("{:.3}", t * 1e3));
    (format!("{id}\t{}\t{pop}\t{}\t{}\t{}\t{}\t{stop}\t{max_cap:.6}\t{v_last:.6}\t{hot_last:.6}\t{min_vin:.6}\t{}\t{}\n", c.span,c.r,c.threshold,c.other,c.step_us,ms(hot_drop),ms(over)),max_cap,over.unwrap_or(-1.))
}
fn main() {
    let mut chart = String::from(
        r##"<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 600" width="960" height="600">
<rect width="960" height="600" fill="#f7fafb"/>
<g font-family="Helvetica,Arial,sans-serif" fill="#163541">
<text x="36" y="39" font-size="25" font-weight="bold">C127 and C129 after U16 opens</text>
<text x="36" y="67" font-size="16">Sustained bias, bridge disabled · Illustrative load model · No hardware measurements</text>
<rect x="84" y="100" width="810" height="360" fill="white"/>
<rect x="84" y="100" width="810" height="40" fill="#fce8e3"/>
<text x="98" y="123" font-size="15" fill="#923721">Above 16 V rating</text>
"##,
    );
    for v in (0..=18).step_by(2) {
        let y = 460 - 20 * v;
        let stroke = if v == 16 { "#bd4d30" } else { "#d6e0e7" };
        writeln!(chart,r#"<path stroke="{stroke}" d="M84 {y}h810"/><text x="68" y="{}" font-size="14" text-anchor="end">{v} V</text>"#,y+5).unwrap();
    }
    for i in 0..=5 {
        writeln!(
            chart,
            r#"<text x="{}" y="485" font-size="14" text-anchor="middle">{} ms</text>"#,
            84 + i * 162,
            i * 300
        )
        .unwrap();
    }
    let mut table=String::from("Case\tSpan_V\tActive\tPass_ohm\tU4_fall_V\tOther_mA_at_5V\tMax_step_us\tStop_s\tPeak_cap_V\tEnd_cap_V\tEnd_HOT5_V\tMin_U3_in_V\tHOT5_below_4.537_ms\tCap_reaches_16_ms\n");
    let mut stress = (0., 0.);
    for (id, span, r, threshold, other, step_us, color) in [
        ("passive", 17., 4.6, 2.6, 0., 100, None),
        ("nominal", 17., 4.6, 2.6, 3., 50, Some("#006c64")),
        ("upper", 17.425, 4.6, 2.6, 3., 50, Some("#5550a2")),
        ("stress", 19., 4.6, 2.6, 3., 50, Some("#c95021")),
        ("refine", 19., 4.6, 2.6, 3., 5, None),
        ("early-off", 19., 8., 2.8, 0., 50, None),
        ("late-off", 19., 1., 2.4, 3., 50, None),
    ] {
        let c = Test {
            span,
            active: id != "passive",
            r,
            threshold,
            other,
            step_us,
        };
        let (row, peak, cross) = run(&c, id, &mut chart, color);
        table += &row;
        if id == "stress" {
            stress = (peak, cross);
            assert!(peak > 16. && cross > 0., "stress result changed");
        }
        if id == "refine" {
            assert!(
                (peak - stress.0).abs() < 0.001 && (cross - stress.1).abs() < 0.0001,
                "step sensitivity"
            );
        }
    }
    for (i, (label, color)) in [
        ("17 V nominal", "#006c64"),
        ("17.425 V sensitivity", "#5550a2"),
        ("19 V stress", "#c95021"),
    ]
    .iter()
    .enumerate()
    {
        let x = 84 + 260 * i;
        writeln!(chart,r#"<path stroke="{color}" stroke-width="4" d="M{x} 522h28"/><text x="{}" y="528" font-size="16">{label}</text>"#,x+38).unwrap();
    }
    chart.push_str(r#"<text x="84" y="566" font-size="15">Circles mark HOT5 crossing the nominal U14 falling threshold. The supply stays on.</text>
</g></svg>
"#);
    fs::write("Fault.tsv", table).unwrap();
    fs::write("Fault.svg", chart).unwrap();
}
